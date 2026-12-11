"""
Meridian Reproducible Benchmark & Research Artifact Generator.

Single-command experiment reproduction:
    python -m research.run_benchmarks

Runs:
  1. Multi-Asset Public ETF Benchmark (2007-06-01 -> 2026-12-10, 15 bps friction, T+1 lag)
  2. Survivorship-Bias-Free Kenneth French CRSP 10-Industry Benchmark (2007-06-01 -> 2026-10-30)
  3. Deflated Sharpe Ratio (DSR), Stationary Block-Bootstrap 95% CIs, Newey-West HAC
     Fama-French 5-Factor Regression, CSCV / PBO Overfitting Test, Cost Sensitivity Sweep,
     and Null-Hypothesis Synthetic Overfitting Trap.
  4. Saves deterministic results JSON to `research/outputs/benchmark_results.json` and
     generates 4 publication-grade figures (PNG) for docs & Devpost presentation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from meridian.data.loader import load_universe, verify_dataset_integrity
from meridian.quant.backtester import BacktestConfig, run_strategy_arena
from meridian.stats.evidence import (
    build_real_strategy_cscv_matrix,
    compute_cost_sensitivity_sweep,
    compute_crisis_scorecard,
    compute_deflated_sharpe_ratio,
    compute_fama_french_5f_attribution,
    compute_performance_metrics,
    compute_regime_conditional_correlations,
    run_overfitting_trap_demo,
    stationary_block_bootstrap_ci,
)

OUT_DIR = PROJECT_ROOT / "research" / "outputs"


def _evaluate_universe(universe_id: str, start_date: str, end_date: str | None = None, run_heavy: bool = True) -> Dict[str, Any]:
    ds = load_universe(universe_id)
    cfg = BacktestConfig(
        universe_id=universe_id,
        start_date=start_date,
        end_date=end_date,
        rebalance_freq="monthly",
        cost_bps=10.0,
        slippage_bps=5.0,
        execution_lag_days=1,
        lookback_days=126,
        initial_capital=10000.0,
    )
    arena = run_strategy_arena(ds, cfg)
    b60_ret = arena.strategies["benchmark_60_40"].net_returns

    metrics = {}
    dsr_map = {}
    boot_map = {}
    ff5_map = {}
    n_trials = len(cfg.strategies)

    for sid, sres in arena.strategies.items():
        metrics[sid] = compute_performance_metrics(
            sres.net_returns,
            arena.rf_eval,
            benchmark_returns=b60_ret,
            annualized_turnover=sres.annualized_turnover,
            cost_drag_ann=sres.total_cost_drag_pct,
        )
        dsr_map[sid] = compute_deflated_sharpe_ratio(sres.net_returns, arena.rf_eval, n_trials=n_trials)
        boot_map[sid] = stationary_block_bootstrap_ci(
            sres.net_returns,
            arena.rf_eval,
            benchmark_returns=b60_ret if sid != "benchmark_60_40" else None,
            n_boot=500,
            seed=42,
        )
        ff5_map[sid] = compute_fama_french_5f_attribution(sres.net_returns, ds.ff5)

    crisis = compute_crisis_scorecard(arena)
    reg_corr = compute_regime_conditional_correlations(ds.returns.loc[arena.eval_start_date : arena.eval_end_date], arena.regime_result.dominant_regime)

    cscv = None
    cost_sweep = None
    if run_heavy:
        cscv = build_real_strategy_cscv_matrix(ds, start_date, end_date, precomputed_regimes=arena.regime_result, cost_bps=10.0)
        cost_sweep = compute_cost_sensitivity_sweep(ds, start_date, end_date, "monthly", precomputed_regimes=arena.regime_result)

    return {
        "arena": arena,
        "summary": {
            "universe_id": universe_id,
            "title": ds.title,
            "eval_start": arena.eval_start_date,
            "eval_end": arena.eval_end_date,
            "eval_days": arena.eval_days,
            "cost_bps": cfg.cost_bps,
            "slippage_bps": cfg.slippage_bps,
            "execution_lag_days": cfg.execution_lag_days,
            "rebalance_freq": cfg.rebalance_freq,
            "metrics": metrics,
            "dsr": dsr_map,
            "bootstrap": boot_map,
            "ff5": ff5_map,
            "conformal_audit": arena.conformal_audit.__dict__ if arena.conformal_audit else None,
            "crisis_scorecard": crisis,
            "regime_correlations": reg_corr,
            "cscv_pbo": cscv,
            "cost_sensitivity": cost_sweep,
        },
    }


def _generate_figures(etf_bundle: Dict[str, Any], trap: Dict[str, Any]) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.facecolor": "#FFFFFF",
            "figure.facecolor": "#F7F6F2",
            "axes.edgecolor": "#CBD5E1",
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
        }
    )

    arena = etf_bundle["arena"]
    summary = etf_bundle["summary"]

    # Figure 1: Walk-Forward Equity Curves + Causal HMM Crisis Regime Shading + Underwater Drawdowns
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.5, 7.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.0]})
    dates = arena.strategies["benchmark_60_40"].dates
    reg_dom = arena.regime_result.dominant_regime.reindex(dates).fillna(0)

    # Shade causal Crisis periods
    in_crisis = reg_dom == 2
    ax1.fill_between(dates, 0, 1, where=in_crisis, color="#FEE2E2", alpha=0.55, transform=ax1.get_xaxis_transform(), label="Causal HMM Crisis Regime")
    ax2.fill_between(dates, -0.6, 0.02, where=in_crisis, color="#FEE2E2", alpha=0.45)

    order = ["meridian_hmm_hrp", "meridian_conformal_bl", "hrp", "benchmark_60_40", "equal_weight", "min_variance_lw"]
    for sid in order:
        sres = arena.strategies[sid]
        lw = 2.4 if sid.startswith("meridian_") else 1.5
        ls = "-" if sid in {"meridian_hmm_hrp", "benchmark_60_40", "hrp"} else "--"
        ax1.plot(sres.dates, sres.equity_curve, label=f"{sres.name} (Sharpe {summary['metrics'][sid]['sharpe']:.2f})", color=sres.color, linewidth=lw, linestyle=ls)
        ax2.plot(sres.dates, sres.drawdown_series * 100.0, color=sres.color, linewidth=lw * 0.85, linestyle=ls)

    ax1.set_yscale("log")
    ax1.set_title("Meridian Walk-Forward Multi-Asset Arena (2007–2026, Net of 15 bps Friction, T+1 Execution)", fontsize=12.5, fontweight="bold", pad=12, color="#0F172A")
    ax1.set_ylabel("Portfolio Value ($10k Start, Log)", fontsize=10, color="#334155")
    ax1.legend(loc="upper left", fontsize=8.3, frameon=True, facecolor="#FFFFFF", framealpha=0.92, ncol=2)
    ax2.set_ylabel("Drawdown (%)", fontsize=10, color="#334155")
    ax2.set_ylim(-55, 2)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig1_equity_and_drawdowns.png", dpi=180)
    plt.close(fig)

    # Figure 2: Crisis & Expansion Scorecard (Max Drawdown vs Return Across Major Regimes)
    episodes = summary["crisis_scorecard"]
    if episodes:
        fig, ax = plt.subplots(figsize=(11.2, 5.2))
        ep_names = [e["name"].replace("Global Financial Crisis", "GFC").replace("Inflation & Dual Stock-Bond Shock", "Inflation/Rates").replace("Post-Inflation & AI Expansion", "AI Expansion").replace("Euro Sovereign Debt & US Downgrade", "Euro Debt").replace("Fed Tightening Selloff", "Fed Selloff").replace("COVID-19 Liquidity Shock", "COVID Crash") for e in episodes]
        x = np.arange(len(ep_names))
        width = 0.24
        picks = [("benchmark_60_40", "60/40 Benchmark", "#2563EB"), ("hrp", "HRP", "#0891B2"), ("meridian_hmm_hrp", "Meridian HMM-HRP", "#0D7A5F")]
        for idx, (sid, lbl, col) in enumerate(picks):
            vals = [e["strategies"][sid]["total_return"] * 100.0 for e in episodes]
            ax.bar(x + (idx - 1) * width, vals, width=width, label=lbl, color=col, alpha=0.92)
        ax.axhline(0.0, color="#0F172A", linewidth=0.9)
        ax.set_xticks(x)
        ax.set_xticklabels(ep_names, fontsize=9, rotation=12, ha="right")
        ax.set_ylabel("Episode Cumulative Return (%)", fontsize=10)
        ax.set_title("Regime Honesty Map: Crisis Protection vs. Bull-Market Concentration Lag", fontsize=12, fontweight="bold", color="#0F172A", pad=10)
        ax.legend(frameon=True, facecolor="#FFFFFF")
        fig.tight_layout()
        fig.savefig(OUT_DIR / "fig2_regime_scorecard.png", dpi=180)
        plt.close(fig)

    # Figure 3: Transaction Cost Sensitivity Sweep
    sweep = summary["cost_sensitivity"]["bps_sweep"]
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    bps_vals = [row["total_friction_bps"] for row in sweep]
    for sid, lbl, col in [
        ("meridian_hmm_hrp", "Meridian HMM-HRP", "#0D7A5F"),
        ("meridian_conformal_bl", "Meridian Conformal BL", "#D97706"),
        ("hrp", "HRP", "#0891B2"),
        ("benchmark_60_40", "Classic 60/40", "#2563EB"),
        ("equal_weight", "Equal Weight (1/N)", "#64748B"),
    ]:
        y_vals = [row["strategies"][sid]["sharpe"] for row in sweep]
        ax.plot(bps_vals, y_vals, marker="o", linewidth=2.0, label=lbl, color=col)
    ax.set_xlabel("One-Way Equivalent Friction per Traded Dollar (bps)", fontsize=10)
    ax.set_ylabel("Net Walk-Forward Sharpe Ratio", fontsize=10)
    ax.set_title("Friction Sensitivity Audit (0 bps -> 100 bps, T+1 Execution Lag)", fontsize=12, fontweight="bold", color="#0F172A")
    ax.legend(frameon=True, facecolor="#FFFFFF")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_cost_sensitivity.png", dpi=180)
    plt.close(fig)

    # Figure 4: CSCV Overfitting Audit (Real Portfolio Grid vs Synthetic Zero-Alpha Overfitting Trap)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.6))
    real_hist = summary["cscv_pbo"]["logit_histogram"]
    trap_hist = trap["cscv_pbo"]["logit_histogram"]

    ax1.bar([b["bin_center"] for b in real_hist], [b["count"] for b in real_hist], width=0.36, color=["#DC2626" if b["bin_center"] <= 0 else "#0D7A5F" for b in real_hist], alpha=0.85)
    ax1.axvline(0.0, color="#0F172A", linestyle="--", linewidth=1.2)
    ax1.set_title(f"Real Multi-Asset Grid CSCV Logits\nPBO = {summary['cscv_pbo']['pbo']*100:.1f}% ({summary['cscv_pbo']['n_combinations']} splits)", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("OOS Relative Rank Logit (<= 0 indicates overfitting)")
    ax1.set_ylabel("Split Count")

    ax2.bar([b["bin_center"] for b in trap_hist], [b["count"] for b in trap_hist], width=0.36, color=["#DC2626" if b["bin_center"] <= 0 else "#0D7A5F" for b in trap_hist], alpha=0.85)
    ax2.axvline(0.0, color="#0F172A", linestyle="--", linewidth=1.2)
    ax2.set_title(f"Synthetic Zero-Alpha Overfitting Trap\nPBO = {trap['cscv_pbo']['pbo']*100:.1f}% (36 Naive Momentum Rules)", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("OOS Relative Rank Logit (<= 0 indicates overfitting)")
    fig.suptitle("Combinatorial Symmetric Cross-Validation (CSCV) Overfitting Audit", fontsize=12.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig4_cscv_overfitting_audit.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("1/4 Verifying SHA-256 dataset integrity...")
    integrity = verify_dataset_integrity()
    if not integrity["all_valid"]:
        raise RuntimeError(f"Dataset integrity check failed: {integrity}")

    print("2/4 Running primary Multi-Asset ETF 20-year walk-forward benchmark (2007-06-01 -> present)...")
    etf_bundle = _evaluate_universe("etf_multi_asset", start_date="2007-06-01", run_heavy=True)

    print("3/4 Running survivorship-bias-free Kenneth French CRSP 10-Industry validation benchmark...")
    kf_bundle = _evaluate_universe("kf_10_industry", start_date="2007-06-01", run_heavy=False)

    print("4/4 Running synthetic zero-alpha overfitting trap & generating publication figures...")
    trap = run_overfitting_trap_demo(seed=7, cost_bps=10.0)
    _generate_figures(etf_bundle, trap)

    payload = {
        "integrity": integrity,
        "etf_multi_asset": etf_bundle["summary"],
        "kf_10_industry": kf_bundle["summary"],
        "synthetic_overfitting_trap": trap,
    }
    out_json = OUT_DIR / "benchmark_results.json"
    out_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Print crisp console comparison table
    print("\n=== MERIDIAN MULTI-ASSET ETF WALK-FORWARD RESULTS (2007-06-01 -> 2026-12-10, 15 bps friction, T+1) ===")
    header = f"{'Strategy':32s} {'CAGR':>7s} {'Vol':>7s} {'Sharpe':>7s} {'MaxDD':>8s} {'CVaR95':>8s} {'DSR':>7s} {'Turn/yr':>8s}"
    print(header)
    print("-" * len(header))
    for sid, m in etf_bundle["summary"]["metrics"].items():
        dsr = etf_bundle["summary"]["dsr"][sid]["dsr"]
        print(
            f"{sid:32s} {m['cagr']*100:6.2f}% {m['ann_volatility']*100:6.2f}% "
            f"{m['sharpe']:7.2f} {m['max_drawdown']*100:7.2f}% {m['cvar_95_daily']*100:7.2f}% "
            f"{dsr*100:6.1f}% {m['annualized_turnover']*100:7.1f}%"
        )
    print(f"\nConformal Audit: {etf_bundle['summary']['conformal_audit']}")
    print(f"Real Grid CSCV PBO: {etf_bundle['summary']['cscv_pbo']['pbo']*100:.1f}%")
    print(f"Synthetic Zero-Alpha Overfitting Trap PBO: {trap['cscv_pbo']['pbo']*100:.1f}%")
    print(f"Saved full results to {out_json} and 4 figures to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
