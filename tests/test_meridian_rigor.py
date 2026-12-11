"""
Meridian Automated Scientific Rigor & Anti-Look-Ahead Verification Test Suite.

Run via:
    python -m unittest discover -s tests -v

Verifies:
  1. Dataset SHA-256 checksum integrity against manifest.
  2. STRICT PREFIX-INVARIANCE (Zero Look-Ahead Leakage Proof) for CausalRegimeHMM.
  3. STRICT PREFIX-INVARIANCE for the Full 6-Strategy Walk-Forward Backtest Engine
     (including Meridian HMM-HRP and Conformal Black-Litterman).
  4. Portfolio simplex constraints (long-only, sum=1) and realistic friction monotonicity.
  5. Statistical estimator mathematical validity (DSR monotonicity, Fama-French beta
     calibration on SPY, CSCV/PBO overfitting detection on zero-alpha synthetic data).
  6. Compliance & Financial Literacy engine sanity checks.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from meridian.ai.explainer import PRESET_CLAIMS, audit_financial_claim
from meridian.ai.personal_finance import simulate_fee_drag, simulate_foundations_tradeoff, simulate_panic_selling
from meridian.data.loader import load_universe, verify_dataset_integrity
from meridian.ml.regime_hmm import run_causal_regime_filter
from meridian.quant.backtester import BacktestConfig, run_strategy_arena
from meridian.stats.evidence import (
    compute_deflated_sharpe_ratio,
    compute_fama_french_5f_attribution,
    compute_performance_metrics,
    run_overfitting_trap_demo,
    stationary_block_bootstrap_ci,
)


class TestMeridianScientificRigor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.etf_ds = load_universe("etf_multi_asset")

    def test_01_dataset_sha256_integrity(self) -> None:
        report = verify_dataset_integrity()
        self.assertTrue(report["all_valid"], f"Integrity check failed: {report}")
        self.assertGreater(len(self.etf_ds.returns), 4500)
        self.assertFalse(self.etf_ds.returns.isna().any().any())

    def test_02_strict_prefix_invariance_causal_hmm(self) -> None:
        """Prove mathematically that CausalRegimeHMM uses ZERO future information."""
        cutoff = "2018-12-31"
        sub_rets = self.etf_ds.returns.loc[:cutoff]
        full_rets = self.etf_ds.returns

        res_trunc = run_causal_regime_filter(sub_rets, min_train_days=210, refit_interval=126)
        res_full = run_causal_regime_filter(full_rets, min_train_days=210, refit_interval=126)

        p_trunc = res_trunc.probabilities.to_numpy()
        p_full_prefix = res_full.probabilities.loc[:cutoff].to_numpy()

        max_diff = float(np.max(np.abs(p_trunc - p_full_prefix)))
        self.assertLess(
            max_diff,
            1e-10,
            f"LOOK-AHEAD BIAS DETECTED in CausalRegimeHMM! Max diff={max_diff}",
        )

    def test_03_strict_prefix_invariance_full_arena(self) -> None:
        """
        Prove mathematically that ALL 6 walk-forward strategies (including HMM-HRP
        and Conformal Black-Litterman) produce bit-for-bit identical weights and
        returns up to cutoff date T_0 whether or not future years (2020–2026) exist.
        """
        cutoff = "2019-12-31"
        cfg_trunc = BacktestConfig(
            universe_id="etf_multi_asset",
            start_date="2015-01-02",
            end_date=cutoff,
            rebalance_freq="monthly",
            cost_bps=10.0,
            slippage_bps=5.0,
        )
        cfg_full = BacktestConfig(
            universe_id="etf_multi_asset",
            start_date="2015-01-02",
            end_date="2024-12-31",
            rebalance_freq="monthly",
            cost_bps=10.0,
            slippage_bps=5.0,
        )
        arena_trunc = run_strategy_arena(self.etf_ds, cfg_trunc)
        arena_full = run_strategy_arena(self.etf_ds, cfg_full)

        for sid in cfg_trunc.strategies:
            w_t = arena_trunc.strategies[sid].weights.to_numpy()
            w_f = arena_full.strategies[sid].weights.loc[:cutoff].to_numpy()
            r_t = arena_trunc.strategies[sid].net_returns.to_numpy()
            r_f = arena_full.strategies[sid].net_returns.loc[:cutoff].to_numpy()

            w_diff = float(np.max(np.abs(w_t - w_f)))
            r_diff = float(np.max(np.abs(r_t - r_f)))
            self.assertLess(w_diff, 1e-10, f"Weight look-ahead leak in {sid}: max_diff={w_diff}")
            self.assertLess(r_diff, 1e-10, f"Return look-ahead leak in {sid}: max_diff={r_diff}")

    def test_04_simplex_constraints_and_cost_monotonicity(self) -> None:
        cfg_0 = BacktestConfig(
            start_date="2018-01-02",
            end_date="2025-12-31",
            cost_bps=0.0,
            slippage_bps=0.0,
            strategies=["hrp", "meridian_hmm_hrp"],
        )
        cfg_50 = BacktestConfig(
            start_date="2018-01-02",
            end_date="2025-12-31",
            cost_bps=50.0,
            slippage_bps=0.0,
            strategies=["hrp", "meridian_hmm_hrp"],
        )
        res_0 = run_strategy_arena(self.etf_ds, cfg_0)
        res_50 = run_strategy_arena(self.etf_ds, cfg_50, precomputed_regimes=res_0.regime_result)

        for sid in ["hrp", "meridian_hmm_hrp"]:
            w = res_0.strategies[sid].weights.to_numpy()
            self.assertGreaterEqual(float(np.min(w)), -1e-9)
            self.assertLess(float(np.max(np.abs(np.sum(w, axis=1) - 1.0))), 1e-8)

            eq0 = float(res_0.strategies[sid].equity_curve.iloc[-1])
            eq50 = float(res_50.strategies[sid].equity_curve.iloc[-1])
            self.assertGreater(eq0, eq50, f"Higher transaction costs must reduce net terminal wealth for {sid}")

    def test_05_statistical_estimators_validity(self) -> None:
        spy_r = self.etf_ds.returns["SPY"].loc["2010-01-01":"2025-12-31"]
        rf = self.etf_ds.rf_daily.loc["2010-01-01":"2025-12-31"]

        # DSR must strictly decrease as multiple-testing trials N increases
        dsr_1 = compute_deflated_sharpe_ratio(spy_r, rf, n_trials=1)["dsr"]
        dsr_50 = compute_deflated_sharpe_ratio(spy_r, rf, n_trials=50)["dsr"]
        self.assertGreater(dsr_1, dsr_50)

        # Fama-French 5-Factor regression on SPY must recover Mkt-RF beta ~ 1.0 and R^2 > 0.95
        ff5_spy = compute_fama_french_5f_attribution(spy_r, self.etf_ds.ff5)
        self.assertIsNotNone(ff5_spy)
        assert ff5_spy is not None
        self.assertAlmostEqual(ff5_spy["factors"]["Mkt-RF"]["beta"], 1.0, delta=0.08)
        self.assertGreater(ff5_spy["r_squared"], 0.95)

        # Stationary bootstrap CI sanity
        boot = stationary_block_bootstrap_ci(spy_r, rf, n_boot=200, seed=42)
        m = compute_performance_metrics(spy_r, rf)
        self.assertLessEqual(boot["sharpe_ci95"][0], m["sharpe"])
        self.assertGreaterEqual(boot["sharpe_ci95"][1], m["sharpe"])

        # Synthetic Null-Hypothesis Overfitting Trap must expose high PBO or sharp IS->OOS collapse
        trap = run_overfitting_trap_demo(seed=42)
        self.assertGreater(trap["cscv_pbo"]["n_combinations"], 100)
        self.assertGreater(trap["cscv_pbo"]["pbo"], 0.25)

    def test_06_financial_literacy_and_claim_auditor(self) -> None:
        # High-APR debt (22%) paydown must dominate risky investing on median outcome
        spy_r = self.etf_ds.returns["SPY"]
        sim = simulate_foundations_tradeoff(
            debt_balance=8000.0,
            debt_apr_pct=22.0,
            monthly_surplus_to_allocate=700.0,
            horizon_years=8,
            historical_portfolio_returns=spy_r,
        )
        self.assertGreater(sim["prob_debt_first_beats_invest_first"], 0.70)
        self.assertGreater(sim["median_net_worth_advantage_debt_first"], 0.0)

        # Fee drag monotonicity
        fee = simulate_fee_drag(initial_amount=10000, monthly_contribution=300, horizon_years=25)
        self.assertGreater(fee["summary"][0]["final_value"], fee["summary"][-1]["final_value"])

        # Historical panic selling replay
        panic = simulate_panic_selling(self.etf_ds.returns["SPY"].loc["2007-06-01":], self.etf_ds.returns["SHY"].loc["2007-06-01":])
        self.assertGreater(panic["panic_exit_count"], 0)

        # Claim red-flag auditor
        scam = audit_financial_claim(PRESET_CLAIMS[0]["claim"])
        honest = audit_financial_claim(PRESET_CLAIMS[-1]["claim"])
        self.assertGreaterEqual(scam["red_flag_score"], 65)
        self.assertLess(honest["red_flag_score"], 35)


if __name__ == "__main__":
    unittest.main()
