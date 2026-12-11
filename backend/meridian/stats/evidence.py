"""
Statistical Rigor, Anti-Overfitting Audit & Risk Attribution Engine for Meridian.

Implements institutional-grade empirical validation tools from first principles:
  1. Core Risk & Return Metrics (time-varying risk-free rate, VaR/CVaR, Ulcer Index)
  2. Deflated Sharpe Ratio (DSR), Probabilistic Sharpe Ratio (PSR), and Minimum
     Track Record Length (MinTRL) — Bailey & López de Prado (2014)
  3. Stationary Block-Bootstrap Confidence Intervals — Politis & Romano (1994)
  4. Fama-French 5-Factor Regression with Newey-West (1987) HAC Standard Errors
  5. Combinatorial Symmetric Cross-Validation (CSCV) & Probability of Backtest
     Overfitting (PBO) — Bailey, Borwein, López de Prado & Zhu (2015)
  6. Controlled Null-Hypothesis Overfitting Trap Experiment (synthetic 0-alpha proof)
  7. Historical Crisis Scorecard, Regime-Conditional Correlation Matrices,
     Transaction-Cost Sensitivity Sweep, and Interactive Macro Shock Simulator.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.stats import norm, t as student_t

from meridian.data.loader import MarketDataset
from meridian.data.synthetic import generate_zero_alpha_regime_market
from meridian.ml.regime_hmm import REGIME_NAMES, CausalRegimeResult
from meridian.quant.backtester import BacktestConfig, MultiStrategyArenaResult, run_strategy_arena

EULER_MASCHERONI = 0.5772156649015329

HISTORICAL_EPISODES: List[Dict[str, str]] = [
    {
        "id": "gfc_2008",
        "name": "2008 Global Financial Crisis",
        "start": "2007-10-09",
        "end": "2009-03-09",
        "regime_type": "Deflationary Credit Crash",
        "note": "Severe equity crash (-55% SPY); U.S. Treasuries acted as a strong flight-to-safety hedge.",
    },
    {
        "id": "euro_2011",
        "name": "2011 Euro Sovereign Debt & US Downgrade",
        "start": "2011-04-29",
        "end": "2011-10-03",
        "regime_type": "Sovereign Stress",
        "note": "Risk-off shock across global equities; Treasuries and Gold rallied strongly.",
    },
    {
        "id": "fed_2018",
        "name": "2018 Q4 Fed Tightening Selloff",
        "start": "2018-09-20",
        "end": "2018-12-24",
        "regime_type": "Policy Tightening",
        "note": "Sharp Q4 equity correction (-19% SPY) before Federal Reserve pivot.",
    },
    {
        "id": "covid_2020",
        "name": "2020 COVID-19 Liquidity Shock",
        "start": "2020-02-19",
        "end": "2020-03-23",
        "regime_type": "Acute Liquidity Crash",
        "note": "Fastest 34% equity drawdown in modern history; brief dash-for-cash hit even safe havens.",
    },
    {
        "id": "inflation_2022",
        "name": "2022 Inflation & Dual Stock-Bond Shock",
        "start": "2022-01-03",
        "end": "2022-10-12",
        "regime_type": "Inflationary Rate Surge",
        "note": "Classic 60/40 failure: equities and long Treasuries fell simultaneously as stock-bond correlation flipped positive.",
    },
    {
        "id": "ai_expansion_2023_2026",
        "name": "2023–2026 Post-Inflation & AI Expansion",
        "start": "2023-01-03",
        "end": "2026-12-10",
        "regime_type": "Concentration Bull Market",
        "note": "Strong U.S. mega-cap equity rally under elevated T-bill yields; defensive diversified strategies typically lag concentrated equities here.",
    },
]


def _max_drawdown_stats(rets: np.ndarray) -> Tuple[float, int]:
    eq = np.cumprod(1.0 + rets)
    peak = np.maximum.accumulate(eq)
    dd = eq / peak - 1.0
    mdd = float(np.min(dd)) if len(dd) else 0.0
    # Longest peak-to-recovery duration in trading days
    max_dur = 0
    cur_dur = 0
    for val in dd:
        if val < -1e-9:
            cur_dur += 1
            if cur_dur > max_dur:
                max_dur = cur_dur
        else:
            cur_dur = 0
    return mdd, int(max_dur)


def compute_performance_metrics(
    returns: pd.Series,
    rf_daily: pd.Series,
    benchmark_returns: Optional[pd.Series] = None,
    annualized_turnover: float = 0.0,
    cost_drag_ann: float = 0.0,
) -> Dict[str, Any]:
    r = returns.to_numpy(dtype=float)
    rf = rf_daily.reindex(returns.index, method="ffill").bfill().fillna(0.0).to_numpy(dtype=float)
    n = len(r)
    if n < 5:
        return {}

    excess = r - rf
    years = n / 252.0
    total_ret = float(np.prod(1.0 + r) - 1.0)
    cagr = float((1.0 + total_ret) ** (1.0 / max(years, 1e-6)) - 1.0) if total_ret > -0.999 else -1.0
    ann_vol = float(np.std(r, ddof=1) * np.sqrt(252.0))
    ex_std = float(np.std(excess, ddof=1))
    sharpe = float((np.mean(excess) / ex_std) * np.sqrt(252.0)) if ex_std > 1e-12 else 0.0

    downside = np.minimum(excess, 0.0)
    down_std = float(np.sqrt(np.mean(downside ** 2)))
    sortino = float((np.mean(excess) / down_std) * np.sqrt(252.0)) if down_std > 1e-12 else 0.0

    mdd, mdd_days = _max_drawdown_stats(r)
    calmar = float(cagr / abs(mdd)) if abs(mdd) > 1e-8 else 0.0

    # 95% Historical daily VaR and CVaR (Expected Shortfall), expressed as negative loss decimals
    q05 = float(np.quantile(r, 0.05))
    tail = r[r <= q05]
    cvar_95 = float(np.mean(tail)) if len(tail) > 0 else q05

    # Ulcer Index (RMS of percentage drawdowns)
    eq = np.cumprod(1.0 + r)
    dd_series = eq / np.maximum.accumulate(eq) - 1.0
    ulcer_index = float(np.sqrt(np.mean((dd_series * 100.0) ** 2)))

    # Higher moments
    centered = r - np.mean(r)
    sd = np.std(r, ddof=0)
    skew = float(np.mean((centered / sd) ** 3)) if sd > 1e-12 else 0.0
    excess_kurt = float(np.mean((centered / sd) ** 4) - 3.0) if sd > 1e-12 else 0.0

    # Monthly hit rate and calendar-year extremes
    monthly = (1.0 + returns).resample("ME").prod() - 1.0
    monthly_hit_rate = float(np.mean(monthly > 0.0)) if len(monthly) > 0 else 0.5
    yearly = (1.0 + returns).resample("YE").prod() - 1.0
    best_year = float(yearly.max()) if len(yearly) > 0 else 0.0
    worst_year = float(yearly.min()) if len(yearly) > 0 else 0.0

    info_ratio = None
    tracking_error = None
    if benchmark_returns is not None:
        b = benchmark_returns.reindex(returns.index).fillna(0.0).to_numpy(dtype=float)
        active = r - b
        te = float(np.std(active, ddof=1) * np.sqrt(252.0))
        tracking_error = round(te, 5)
        info_ratio = round(float((np.mean(active) * 252.0) / te), 4) if te > 1e-10 else 0.0

    return {
        "total_return": round(total_ret, 5),
        "cagr": round(cagr, 5),
        "ann_volatility": round(ann_vol, 5),
        "sharpe": round(sharpe, 4),
        "sortino": round(sortino, 4),
        "calmar": round(calmar, 4),
        "max_drawdown": round(mdd, 5),
        "max_drawdown_days": mdd_days,
        "var_95_daily": round(q05, 5),
        "cvar_95_daily": round(cvar_95, 5),
        "ulcer_index": round(ulcer_index, 4),
        "skewness": round(skew, 4),
        "excess_kurtosis": round(excess_kurt, 4),
        "monthly_hit_rate": round(monthly_hit_rate, 4),
        "best_year": round(best_year, 5),
        "worst_year": round(worst_year, 5),
        "annualized_turnover": round(float(annualized_turnover), 4),
        "cost_drag_ann": round(float(cost_drag_ann), 5),
        "information_ratio_vs_60_40": info_ratio,
        "tracking_error_vs_60_40": tracking_error,
    }


def compute_deflated_sharpe_ratio(
    returns: pd.Series,
    rf_daily: pd.Series,
    n_trials: int = 6,
) -> Dict[str, Any]:
    """
    Bailey & López de Prado (2014) Probabilistic Sharpe Ratio (PSR), Deflated Sharpe
    Ratio (DSR), and Minimum Track Record Length (MinTRL, years for 95% confidence).
    """
    r = returns.to_numpy(dtype=float)
    rf = rf_daily.reindex(returns.index, method="ffill").bfill().fillna(0.0).to_numpy(dtype=float)
    ex = r - rf
    T = len(ex)
    if T < 30:
        return {"psr": 0.5, "dsr": 0.5, "sr_benchmark_ann": 0.0, "min_trl_years": 99.0, "n_trials": n_trials}

    sd = float(np.std(ex, ddof=1))
    sr_daily = float(np.mean(ex) / sd) if sd > 1e-12 else 0.0
    centered = ex - np.mean(ex)
    sd0 = float(np.std(ex, ddof=0))
    skew = float(np.mean((centered / sd0) ** 3)) if sd0 > 1e-12 else 0.0
    kurt_pearson = float(np.mean((centered / sd0) ** 4)) if sd0 > 1e-12 else 3.0

    # Non-normal standard error of daily Sharpe estimator
    denom_var = max(1e-8, 1.0 - skew * sr_daily + 0.25 * (kurt_pearson - 1.0) * (sr_daily ** 2))
    sr_se = float(np.sqrt(denom_var / max(1, T - 1)))

    # Probabilistic Sharpe Ratio vs SR* = 0
    psr = float(norm.cdf(sr_daily / sr_se))

    # Expected max Sharpe across `n_trials` independent zero-skill trials
    n_eff = max(1, int(n_trials))
    if n_eff == 1:
        sr_star_daily = 0.0
    else:
        z1 = float(norm.ppf(1.0 - 1.0 / n_eff))
        z2 = float(norm.ppf(1.0 - 1.0 / (n_eff * np.e)))
        sr_std_null = 1.0 / np.sqrt(T)
        sr_star_daily = sr_std_null * ((1.0 - EULER_MASCHERONI) * z1 + EULER_MASCHERONI * z2)

    dsr = float(norm.cdf((sr_daily - sr_star_daily) / sr_se))

    # Minimum Track Record Length (in years) to reject SR <= 0 at 95% confidence
    if sr_daily > 1e-5:
        z_95 = float(norm.ppf(0.95))
        min_days = 1.0 + denom_var * ((z_95 / sr_daily) ** 2)
        min_trl_years = float(min(99.0, min_days / 252.0))
    else:
        min_trl_years = 99.0

    return {
        "observed_sharpe_ann": round(sr_daily * np.sqrt(252.0), 4),
        "psr_vs_zero": round(psr, 4),
        "dsr": round(dsr, 4),
        "expected_max_null_sharpe_ann": round(float(sr_star_daily * np.sqrt(252.0)), 4),
        "min_trl_years_95pct": round(min_trl_years, 2),
        "n_trials": n_eff,
        "skewness": round(skew, 4),
        "kurtosis_pearson": round(kurt_pearson, 4),
    }


def stationary_block_bootstrap_ci(
    returns: pd.Series,
    rf_daily: pd.Series,
    benchmark_returns: Optional[pd.Series] = None,
    n_boot: int = 500,
    avg_block_len: int = 21,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Politis & Romano (1994) stationary block bootstrap preserving volatility clustering
    and short-horizon serial dependence. Computes 95% confidence bands for Sharpe,
    CAGR, Max Drawdown, and paired excess Sharpe vs benchmark.
    """
    r = returns.to_numpy(dtype=float)
    rf = rf_daily.reindex(returns.index, method="ffill").bfill().fillna(0.0).to_numpy(dtype=float)
    b = benchmark_returns.reindex(returns.index).fillna(0.0).to_numpy(dtype=float) if benchmark_returns is not None else None
    T = len(r)
    if T < 60:
        return {}

    rng = np.random.default_rng(seed)
    p_restart = 1.0 / max(2.0, float(avg_block_len))

    sharpes = np.empty(n_boot, dtype=float)
    cagrs = np.empty(n_boot, dtype=float)
    mdds = np.empty(n_boot, dtype=float)
    delta_sharpes = np.empty(n_boot, dtype=float) if b is not None else None

    years = T / 252.0
    for k in range(n_boot):
        # Generate stationary bootstrap index path
        idx = np.empty(T, dtype=int)
        idx[0] = int(rng.integers(0, T))
        restarts = rng.random(T) < p_restart
        jumps = rng.integers(0, T, size=T)
        for t in range(1, T):
            if restarts[t]:
                idx[t] = jumps[t]
            else:
                idx[t] = (idx[t - 1] + 1) % T

        rb = r[idx]
        rfb = rf[idx]
        ex = rb - rfb
        sd = float(np.std(ex, ddof=1))
        sr = float((np.mean(ex) / sd) * np.sqrt(252.0)) if sd > 1e-12 else 0.0
        sharpes[k] = sr

        tot = float(np.prod(1.0 + rb) - 1.0)
        cagrs[k] = float((1.0 + tot) ** (1.0 / years) - 1.0) if tot > -0.999 else -1.0
        mdds[k] = _max_drawdown_stats(rb)[0]

        if b is not None and delta_sharpes is not None:
            bb = b[idx]
            ex_b = bb - rfb
            sd_b = float(np.std(ex_b, ddof=1))
            sr_b = float((np.mean(ex_b) / sd_b) * np.sqrt(252.0)) if sd_b > 1e-12 else 0.0
            delta_sharpes[k] = sr - sr_b

    out: Dict[str, Any] = {
        "n_boot": n_boot,
        "avg_block_len": avg_block_len,
        "sharpe_ci95": [round(float(np.quantile(sharpes, 0.025)), 4), round(float(np.quantile(sharpes, 0.975)), 4)],
        "cagr_ci95": [round(float(np.quantile(cagrs, 0.025)), 5), round(float(np.quantile(cagrs, 0.975)), 5)],
        "max_drawdown_ci95": [round(float(np.quantile(mdds, 0.025)), 5), round(float(np.quantile(mdds, 0.975)), 5)],
    }

    if delta_sharpes is not None:
        lo, hi = float(np.quantile(delta_sharpes, 0.025)), float(np.quantile(delta_sharpes, 0.975))
        prob_beats = float(np.mean(delta_sharpes > 0.0))
        # Two-sided bootstrap p-value for H0: delta_sharpe == 0
        p_val = float(2.0 * min(prob_beats, 1.0 - prob_beats))
        out["excess_sharpe_vs_60_40_ci95"] = [round(lo, 4), round(hi, 4)]
        out["prob_beats_60_40_sharpe"] = round(prob_beats, 4)
        out["excess_sharpe_p_value"] = round(min(1.0, p_val), 4)
        out["statistically_significant_at_5pct"] = bool(lo > 0.0 or hi < 0.0)

    return out


def compute_fama_french_5f_attribution(
    strategy_returns: pd.Series,
    ff5: Optional[pd.DataFrame],
) -> Optional[Dict[str, Any]]:
    """
    OLS regression of daily excess returns (R_p - RF) on Fama-French 5 Factors
    with Newey-West (1987) HAC standard errors (Bartlett kernel, max_lag=5).
    """
    if ff5 is None or ff5.empty:
        return None
    aligned = pd.concat([strategy_returns.rename("rp"), ff5], axis=1).dropna(how="any")
    if len(aligned) < 60:
        return None

    y = (aligned["rp"] - aligned["RF"]).to_numpy(dtype=float)
    factor_names = ["Mkt-RF", "SMB", "HML", "RMW", "CMA"]
    X_fac = aligned[factor_names].to_numpy(dtype=float)
    n = len(y)
    X = np.column_stack([np.ones(n), X_fac])
    k = X.shape[1]

    # OLS coefficients
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta

    # Newey-West (1987) HAC covariance estimator (lag = 5 trading days)
    max_lag = 5
    xe = X * resid[:, None]
    S = xe.T @ xe
    for lag in range(1, max_lag + 1):
        weight = 1.0 - lag / (max_lag + 1.0)
        gamma_l = xe[lag:].T @ xe[:-lag]
        S += weight * (gamma_l + gamma_l.T)

    cov_hac = (n / max(1, n - k)) * (XtX_inv @ S @ XtX_inv)
    se = np.sqrt(np.maximum(np.diag(cov_hac), 1e-18))
    t_stats = beta / se
    p_vals = 2.0 * (1.0 - student_t.cdf(np.abs(t_stats), df=max(1, n - k)))

    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / max(ss_tot, 1e-12)
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / max(1, n - k)

    alpha_ann = float(beta[0] * 252.0)
    factors_out = {}
    for idx, fname in enumerate(factor_names, start=1):
        factors_out[fname] = {
            "beta": round(float(beta[idx]), 4),
            "t_stat": round(float(t_stats[idx]), 3),
            "p_value": round(float(p_vals[idx]), 4),
        }

    return {
        "n_obs": int(n),
        "sample_start": aligned.index[0].strftime("%Y-%m-%d"),
        "sample_end": aligned.index[-1].strftime("%Y-%m-%d"),
        "alpha_annualized": round(alpha_ann, 5),
        "alpha_t_stat_hac": round(float(t_stats[0]), 3),
        "alpha_p_value_hac": round(float(p_vals[0]), 4),
        "alpha_significant_5pct": bool(p_vals[0] < 0.05 and alpha_ann > 0.0),
        "r_squared": round(float(r2), 4),
        "adj_r_squared": round(float(adj_r2), 4),
        "factors": factors_out,
    }


def compute_cscv_pbo(
    variant_returns: np.ndarray,
    n_blocks: int = 12,
) -> Dict[str, Any]:
    """
    Bailey, Borwein, López de Prado & Zhu (2015) Combinatorial Symmetric
    Cross-Validation (CSCV) to estimate the Probability of Backtest Overfitting (PBO).

    `variant_returns`: shape (T, M) matrix of daily excess returns across M strategy
    configurations / hyperparameter trials.
    """
    T, M = variant_returns.shape
    S = n_blocks if n_blocks % 2 == 0 else n_blocks - 1
    S = max(6, min(S, 12))
    block_len = T // S
    if block_len < 15 or M < 3:
        return {"pbo": 0.5, "n_combinations": 0, "n_variants": M}

    trimmed = variant_returns[: block_len * S]
    blocks = trimmed.reshape(S, block_len, M)

    # Precompute block sums and sums of squares for O(1) Sharpe computation per combination!
    block_sum = np.sum(blocks, axis=1)        # (S, M)
    block_sq = np.sum(blocks ** 2, axis=1)    # (S, M)
    total_sum = np.sum(block_sum, axis=0)     # (M,)
    total_sq = np.sum(block_sq, axis=0)       # (M,)
    half_n = (S // 2) * block_len

    all_combos = list(combinations(range(S), S // 2))
    logits: List[float] = []
    is_winners_sr: List[float] = []
    oos_winners_sr: List[float] = []
    oos_negative_count = 0

    for train_idx in all_combos:
        tr_idx = list(train_idx)
        s_tr = np.sum(block_sum[tr_idx], axis=0)
        sq_tr = np.sum(block_sq[tr_idx], axis=0)
        mean_tr = s_tr / half_n
        var_tr = np.maximum(sq_tr / half_n - mean_tr ** 2, 1e-12)
        sr_tr = (mean_tr / np.sqrt(var_tr)) * np.sqrt(252.0)

        s_te = total_sum - s_tr
        sq_te = total_sq - sq_tr
        mean_te = s_te / half_n
        var_te = np.maximum(sq_te / half_n - mean_te ** 2, 1e-12)
        sr_te = (mean_te / np.sqrt(var_te)) * np.sqrt(252.0)

        best_m = int(np.argmax(sr_tr))
        best_is = float(sr_tr[best_m])
        best_oos = float(sr_te[best_m])
        is_winners_sr.append(best_is)
        oos_winners_sr.append(best_oos)
        if best_oos < 0.0:
            oos_negative_count += 1

        # Relative rank of IS winner in OOS (open interval (0, 1))
        rank = float(np.sum(sr_te < best_oos)) + 0.5 * float(np.sum(sr_te == best_oos))
        w_bar = float(np.clip((rank + 0.5) / (M + 1.0), 1e-4, 1.0 - 1e-4))
        logits.append(float(np.log(w_bar / (1.0 - w_bar))))

    logits_arr = np.array(logits, dtype=float)
    is_arr = np.array(is_winners_sr, dtype=float)
    oos_arr = np.array(oos_winners_sr, dtype=float)

    pbo = float(np.mean(logits_arr <= 0.0))
    prob_oos_loss = float(oos_negative_count / len(all_combos))

    # Build histogram for visualization
    counts, edges = np.histogram(logits_arr, bins=16, range=(-3.2, 3.2))
    histogram = [
        {"bin_center": round(float(0.5 * (edges[i] + edges[i + 1])), 3), "count": int(counts[i])}
        for i in range(len(counts))
    ]

    # Sample up to 120 scatter points deterministically for IS vs OOS degradation chart
    step = max(1, len(is_arr) // 120)
    scatter = [
        {"is_sharpe": round(float(is_arr[i]), 3), "oos_sharpe": round(float(oos_arr[i]), 3)}
        for i in range(0, len(is_arr), step)
    ]

    return {
        "pbo": round(pbo, 4),
        "prob_oos_loss": round(prob_oos_loss, 4),
        "n_combinations": len(all_combos),
        "n_blocks": S,
        "n_variants": int(M),
        "median_is_sharpe": round(float(np.median(is_arr)), 4),
        "median_oos_sharpe": round(float(np.median(oos_arr)), 4),
        "median_degradation": round(float(np.median(is_arr - oos_arr)), 4),
        "logit_histogram": histogram,
        "is_vs_oos_scatter": scatter,
    }


def run_overfitting_trap_demo(seed: int = 42, cost_bps: float = 10.0) -> Dict[str, Any]:
    """
    Live Scientific Proof of Backtest Overfitting:
    Generates a synthetic 15-year 8-asset market where cross-sectional asset returns
    have ZERO true forecastable momentum alpha, then sweeps 36 naive momentum/lookback
    rules (lookback x top_k x rebal_step).

    Demonstrates:
      - Naive in-sample selection picks a 'mirage winner' with inflated Sharpe on the
        first half of the sample.
      - Out-of-sample (second half), that winner collapses toward zero/negative excess.
      - Meridian's CSCV PBO & Deflated Sharpe Ratio (DSR) detect the overfitting directly.
    """
    prices, rf_daily, _ = generate_zero_alpha_regime_market(n_days=3024, seed=seed)
    rets = prices.pct_change().dropna()
    ret_mat = rets.to_numpy(dtype=float)
    rf_vec = rf_daily.loc[rets.index].to_numpy(dtype=float)
    T, N = ret_mat.shape

    lookbacks = [10, 21, 42, 63, 126, 252]
    top_ks = [1, 2, 3]
    rebal_steps = [5, 21]
    friction = cost_bps / 10000.0

    start_idx = 252
    eval_len = T - start_idx
    variant_excess_list = []
    variant_meta = []

    for lb in lookbacks:
        for k in top_ks:
            for step in rebal_steps:
                w = np.ones(N) / N
                strat_r = np.zeros(eval_len, dtype=float)
                for rel in range(eval_len):
                    t = start_idx + rel
                    cost = 0.0
                    if rel % step == 0:
                        trailing = np.prod(1.0 + ret_mat[t - lb : t], axis=0) - 1.0
                        top_idx = np.argsort(trailing)[-k:]
                        w_new = np.zeros(N)
                        w_new[top_idx] = 1.0 / k
                        cost = float(np.sum(np.abs(w_new - w))) * friction
                        w = w_new
                    g = float(w @ ret_mat[t])
                    strat_r[rel] = (1.0 - cost) * (1.0 + g) - 1.0
                    grown = w * (1.0 + ret_mat[t])
                    w = grown / max(1e-12, float(np.sum(grown)))

                ex = strat_r - rf_vec[start_idx:]
                variant_excess_list.append(ex)
                variant_meta.append({"label": f"Mom-{lb}d Top-{k} Reb-{step}d", "lookback": lb, "top_k": k, "rebal": step})

    M_mat = np.column_stack(variant_excess_list)  # (eval_len, 36)
    split = eval_len // 2
    is_part = M_mat[:split]
    oos_part = M_mat[split:]

    is_sharpes = (np.mean(is_part, axis=0) / np.maximum(np.std(is_part, axis=0, ddof=1), 1e-12)) * np.sqrt(252.0)
    oos_sharpes = (np.mean(oos_part, axis=0) / np.maximum(np.std(oos_part, axis=0, ddof=1), 1e-12)) * np.sqrt(252.0)

    best_idx = int(np.argmax(is_sharpes))
    best_series = pd.Series(M_mat[:split, best_idx] + rf_vec[start_idx : start_idx + split], index=rets.index[start_idx : start_idx + split])
    rf_is = pd.Series(rf_vec[start_idx : start_idx + split], index=best_series.index)
    dsr_audit = compute_deflated_sharpe_ratio(best_series, rf_is, n_trials=M_mat.shape[1])
    cscv = compute_cscv_pbo(M_mat, n_blocks=12)

    # Equity curve of naive winner (normalized to 100 at split start) vs equal-weight baseline
    ew_r = np.mean(ret_mat[start_idx:], axis=1)
    best_full_r = M_mat[:, best_idx] + rf_vec[start_idx:]
    dates_eval = rets.index[start_idx:]
    eq_best = 100.0 * np.cumprod(1.0 + best_full_r)
    eq_ew = 100.0 * np.cumprod(1.0 + ew_r)

    # Downsample to ~160 points for clean UI chart
    stride = max(1, len(dates_eval) // 160)
    curve = [
        {
            "date": dates_eval[i].strftime("%Y-%m-%d"),
            "naive_winner": round(float(eq_best[i]), 2),
            "equal_weight": round(float(eq_ew[i]), 2),
            "phase": "In-Sample" if i < split else "Out-of-Sample",
        }
        for i in range(0, len(dates_eval), stride)
    ]

    return {
        "seed": seed,
        "n_variants_searched": int(M_mat.shape[1]),
        "split_date": dates_eval[split].strftime("%Y-%m-%d"),
        "naive_winner": {
            **variant_meta[best_idx],
            "in_sample_sharpe": round(float(is_sharpes[best_idx]), 4),
            "out_of_sample_sharpe": round(float(oos_sharpes[best_idx]), 4),
            "sharpe_collapse": round(float(is_sharpes[best_idx] - oos_sharpes[best_idx]), 4),
            "dsr_after_36_trials": dsr_audit["dsr"],
            "expected_max_null_sharpe": dsr_audit["expected_max_null_sharpe_ann"],
        },
        "cscv_pbo": cscv,
        "curve": curve,
        "takeaway": (
            f"On a synthetic market with ZERO true alpha, sweeping {M_mat.shape[1]} rules found a naive winner "
            f"({variant_meta[best_idx]['label']}) with an apparent in-sample Sharpe of {is_sharpes[best_idx]:.2f}, "
            f"which shifted to {oos_sharpes[best_idx]:.2f} out-of-sample. Meridian's CSCV flags a {cscv['pbo']*100:.1f}% "
            f"Probability of Backtest Overfitting (PBO) and Deflated Sharpe Ratio of {dsr_audit['dsr']*100:.1f}%."
        ),
    }


def build_real_strategy_cscv_matrix(
    dataset: MarketDataset,
    start_date: Optional[str],
    end_date: Optional[str],
    precomputed_regimes: CausalRegimeResult,
    cost_bps: float = 10.0,
) -> Dict[str, Any]:
    """
    Run CSCV / PBO across a real hyperparameter family of Meridian allocation rules
    (varying covariance lookback, rebalance cadence, and strategy family) on the actual
    selected market dataset to quantify overfitting risk honestly.
    """
    lookbacks = [63, 126, 252]
    rebal_freqs = ["monthly", "quarterly"]
    strat_ids = ["min_variance_lw", "hrp", "meridian_hmm_hrp"]

    excess_cols = []
    labels = []
    for lb in lookbacks:
        for rfq in rebal_freqs:
            cfg = BacktestConfig(
                universe_id=dataset.universe_id,
                start_date=start_date,
                end_date=end_date,
                rebalance_freq=rfq,
                cost_bps=cost_bps,
                slippage_bps=5.0,
                lookback_days=lb,
                strategies=strat_ids,
            )
            res = run_strategy_arena(dataset, cfg, precomputed_regimes=precomputed_regimes)
            rf_vec = res.rf_eval.to_numpy(dtype=float)
            for sid in strat_ids:
                ex = res.strategies[sid].net_returns.to_numpy(dtype=float) - rf_vec
                excess_cols.append(ex)
                labels.append(f"{sid}|lb={lb}|{rfq}")

    # Align length to shortest common tail (since lb=252 starts slightly later if start_date is very early)
    min_len = min(len(c) for c in excess_cols)
    mat = np.column_stack([c[-min_len:] for c in excess_cols])
    cscv = compute_cscv_pbo(mat, n_blocks=12)
    cscv["variant_labels"] = labels
    return cscv


def compute_crisis_scorecard(arena: MultiStrategyArenaResult) -> List[Dict[str, Any]]:
    """Evaluate every strategy across major historical crisis & expansion regimes."""
    if arena.dataset.is_synthetic:
        return []

    scorecard = []
    eval_start = pd.Timestamp(arena.eval_start_date)
    eval_end = pd.Timestamp(arena.eval_end_date)

    for ep in HISTORICAL_EPISODES:
        s_ts = pd.Timestamp(ep["start"])
        e_ts = pd.Timestamp(ep["end"])
        if e_ts < eval_start or s_ts > eval_end:
            continue

        strat_stats: Dict[str, Any] = {}
        for sid, sres in arena.strategies.items():
            sub_r = sres.net_returns.loc[(sres.net_returns.index >= s_ts) & (sres.net_returns.index <= e_ts)]
            if len(sub_r) < 10:
                continue
            r_arr = sub_r.to_numpy(dtype=float)
            tot = float(np.prod(1.0 + r_arr) - 1.0)
            mdd, _ = _max_drawdown_stats(r_arr)
            vol = float(np.std(r_arr, ddof=1) * np.sqrt(252.0))
            strat_stats[sid] = {
                "name": sres.name,
                "total_return": round(tot, 5),
                "max_drawdown": round(mdd, 5),
                "ann_volatility": round(vol, 5),
            }

        if strat_stats:
            scorecard.append(
                {
                    **ep,
                    "strategies": strat_stats,
                }
            )
    return scorecard


def compute_regime_conditional_correlations(
    returns: pd.DataFrame,
    dominant_regime: pd.Series,
) -> Dict[str, Any]:
    """
    Compute cross-asset correlation matrices separately inside each causally detected
    market regime to reveal diversification breakdown / correlation spikes in crises.
    """
    tickers = list(returns.columns)
    aligned_reg = dominant_regime.reindex(returns.index).fillna(0).astype(int)
    out: Dict[str, Any] = {"tickers": tickers, "regimes": {}}

    for r_id, r_name in REGIME_NAMES.items():
        sub = returns.loc[aligned_reg == r_id]
        if len(sub) < 15:
            out["regimes"][str(r_id)] = {
                "name": r_name,
                "days": int(len(sub)),
                "share_pct": round(float(len(sub) / max(1, len(returns))), 4),
                "avg_pairwise_corr": None,
                "matrix": None,
            }
            continue
        cmat = sub.corr().fillna(0.0).to_numpy(dtype=float)
        k = cmat.shape[0]
        avg_off = float((np.sum(cmat) - k) / max(1, k * (k - 1)))
        out["regimes"][str(r_id)] = {
            "name": r_name,
            "days": int(len(sub)),
            "share_pct": round(float(len(sub) / max(1, len(returns))), 4),
            "avg_pairwise_corr": round(avg_off, 4),
            "matrix": np.round(cmat, 3).tolist(),
        }
    return out


def compute_cost_sensitivity_sweep(
    dataset: MarketDataset,
    start_date: Optional[str],
    end_date: Optional[str],
    rebalance_freq: str,
    precomputed_regimes: CausalRegimeResult,
) -> Dict[str, Any]:
    """Sweep transaction cost bps (0 to 100 bps) + execution lag (T+1 vs T+2)."""
    bps_grid = [0.0, 5.0, 10.0, 25.0, 50.0, 100.0]
    sweep_strats = ["equal_weight", "benchmark_60_40", "hrp", "meridian_hmm_hrp", "meridian_conformal_bl"]
    rows = []

    for bps in bps_grid:
        cfg = BacktestConfig(
            universe_id=dataset.universe_id,
            start_date=start_date,
            end_date=end_date,
            rebalance_freq=rebalance_freq,
            cost_bps=bps,
            slippage_bps=0.0,
            execution_lag_days=1,
            strategies=sweep_strats,
        )
        res = run_strategy_arena(dataset, cfg, precomputed_regimes=precomputed_regimes)
        entry: Dict[str, Any] = {"total_friction_bps": bps, "strategies": {}}
        for sid in sweep_strats:
            m = compute_performance_metrics(res.strategies[sid].net_returns, res.rf_eval)
            entry["strategies"][sid] = {
                "cagr": m["cagr"],
                "sharpe": m["sharpe"],
                "max_drawdown": m["max_drawdown"],
            }
        rows.append(entry)

    # Also test T+2 execution lag at default 15 bps total friction
    cfg_lag2 = BacktestConfig(
        universe_id=dataset.universe_id,
        start_date=start_date,
        end_date=end_date,
        rebalance_freq=rebalance_freq,
        cost_bps=10.0,
        slippage_bps=5.0,
        execution_lag_days=2,
        strategies=sweep_strats,
    )
    res_lag2 = run_strategy_arena(dataset, cfg_lag2, precomputed_regimes=precomputed_regimes)
    lag2_summary = {}
    for sid in sweep_strats:
        m = compute_performance_metrics(res_lag2.strategies[sid].net_returns, res_lag2.rf_eval)
        lag2_summary[sid] = {"cagr": m["cagr"], "sharpe": m["sharpe"], "max_drawdown": m["max_drawdown"]}

    return {
        "bps_sweep": rows,
        "execution_lag_t2_at_15bps": lag2_summary,
    }


def simulate_macro_stress_shock(
    strategy_weights: Dict[str, Dict[str, float]],
    equity_shock_pct: float = -25.0,
    rate_shock_bps: float = 150.0,
    inflation_shock_pct: float = 4.0,
    correlation_stress: float = 0.5,
) -> Dict[str, Any]:
    """
    Transparent, factor-sensitivity macro shock simulator (educational stress test).
    Explicitly discloses asset duration, equity beta, and inflation sensitivities so
    users can inspect how each portfolio's current weights respond to custom shocks.
    """
    # Factor sensitivities: (equity_beta, modified_duration_yrs, inflation_beta, crisis_corr_drag)
    sensitivities: Dict[str, Tuple[float, float, float, float]] = {
        "SPY": (1.00, 0.0, -0.35, 1.00),
        "QQQ": (1.22, 2.0, -0.75, 1.15),
        "EFA": (0.95, 0.0, -0.30, 1.05),
        "IEF": (-0.12, 7.5, -0.80, 0.25),
        "TLT": (-0.25, 16.5, -1.60, 0.35),
        "GLD": (0.05, 1.0, 1.40, 0.20),
        "VNQ": (0.85, 3.5, -0.40, 1.10),
        "DBC": (0.35, 0.0, 2.30, 0.65),
        "SHY": (0.00, 1.8, -0.10, 0.02),
        # Synthetic & CRSP fallbacks
        "EQ_US": (1.00, 0.0, -0.35, 1.00),
        "EQ_INTL": (0.95, 0.0, -0.30, 1.05),
        "EQ_GROW": (1.25, 2.0, -0.75, 1.15),
        "BOND_MID": (-0.12, 7.5, -0.80, 0.25),
        "BOND_LNG": (-0.25, 16.5, -1.60, 0.35),
        "GOLD_SYN": (0.05, 1.0, 1.40, 0.20),
        "REAL_EST": (0.85, 3.5, -0.40, 1.10),
        "CASH_SYN": (0.00, 0.5, 0.00, 0.00),
        "HiTec": (1.22, 1.8, -0.65, 1.15),
        "Enrgy": (0.85, 0.0, 1.85, 0.85),
        "Utils": (0.55, 4.0, -0.45, 0.65),
        "NoDur": (0.65, 0.5, -0.10, 0.70),
        "Hlth": (0.72, 0.5, -0.20, 0.75),
    }

    eq_dec = equity_shock_pct / 100.0
    rate_dec = rate_shock_bps / 10000.0
    inf_dec = inflation_shock_pct / 100.0
    corr_mult = float(np.clip(correlation_stress, 0.0, 1.0))

    asset_shocks: Dict[str, float] = {}
    all_tickers = set()
    for wmap in strategy_weights.values():
        all_tickers.update(wmap.keys())

    for ticker in sorted(all_tickers):
        eq_b, dur, inf_b, drag = sensitivities.get(ticker, (0.85, 0.5, -0.20, 0.85))
        # When correlation stress rises toward 1 during negative equity shocks, safe-haven hedges degrade
        eff_eq_b = eq_b + (0.28 * corr_mult * drag if eq_dec < 0 and eq_b < 0.3 else 0.0)
        shock = eff_eq_b * eq_dec - dur * rate_dec + inf_b * inf_dec
        asset_shocks[ticker] = round(float(np.clip(shock, -0.75, 0.75)), 5)

    portfolio_impacts = {}
    for sid, wmap in strategy_weights.items():
        contrib = {t: round(float(w * asset_shocks.get(t, 0.0)), 5) for t, w in wmap.items()}
        total_impact = float(sum(contrib.values()))
        portfolio_impacts[sid] = {
            "estimated_return": round(total_impact, 5),
            "dollar_impact_per_10k": round(10000.0 * total_impact, 2),
            "asset_contributions": contrib,
        }

    return {
        "inputs": {
            "equity_shock_pct": equity_shock_pct,
            "rate_shock_bps": rate_shock_bps,
            "inflation_shock_pct": inflation_shock_pct,
            "correlation_stress": correlation_stress,
        },
        "asset_shocks": asset_shocks,
        "portfolio_impacts": portfolio_impacts,
        "model_caveat": (
            "First-order linear factor stress approximation (modified duration + equity beta + inflation beta + "
            "correlation contagion). Real crises involve convexity, gap liquidity risk, and non-linear volatility cascades."
        ),
    }
