"""
Meridian FastAPI Server — Quantitative Engine, Statistical Evidence & Financial Access API.

Serves both the `/api/*` quantitative endpoints and (when built) the compiled
React/TypeScript SPA from `frontend/dist`, allowing judges to launch the entire
application with a single command (`python run.py`) and zero API keys.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from meridian import __version__
from meridian.ai.explainer import PRESET_CLAIMS, audit_financial_claim, generate_grounded_explanation
from meridian.ai.personal_finance import (
    simulate_fee_drag,
    simulate_foundations_tradeoff,
    simulate_panic_selling,
)
from meridian.data.loader import load_manifest, load_universe, verify_dataset_integrity
from meridian.ml.regime_hmm import CausalRegimeResult, run_causal_regime_filter
from meridian.quant.allocators import STRATEGY_CATALOG
from meridian.quant.backtester import BacktestConfig, MultiStrategyArenaResult, run_strategy_arena
from meridian.stats.evidence import (
    build_real_strategy_cscv_matrix,
    compute_cost_sensitivity_sweep,
    compute_crisis_scorecard,
    compute_deflated_sharpe_ratio,
    compute_fama_french_5f_attribution,
    compute_performance_metrics,
    compute_regime_conditional_correlations,
    run_overfitting_trap_demo,
    simulate_macro_stress_shock,
    stationary_block_bootstrap_ci,
)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
BENCHMARK_JSON = PROJECT_ROOT / "research" / "outputs" / "benchmark_results.json"

app = FastAPI(
    title="Meridian — Evidence-First AI Finance Workbench",
    version=__version__,
    description="Educational quantitative research, statistical validation, and financial literacy workbench.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Deterministic in-memory caches (strictly keyed by end_date so prefix-invariance is preserved!)
_REGIME_CACHE: Dict[Tuple[str, str], CausalRegimeResult] = {}
_ARENA_PAYLOAD_CACHE: Dict[str, Dict[str, Any]] = {}


def _get_cached_regime(universe_id: str, end_date: Optional[str]) -> CausalRegimeResult:
    key = (universe_id, end_date or "FULL")
    if key not in _REGIME_CACHE:
        ds = load_universe(universe_id)
        rets = ds.returns.loc[: pd.Timestamp(end_date)] if end_date else ds.returns
        _REGIME_CACHE[key] = run_causal_regime_filter(rets, min_train_days=210, refit_interval=126)
    return _REGIME_CACHE[key]


# ---------------------------- Request Schemas ----------------------------


class ArenaRequest(BaseModel):
    universe_id: str = Field(default="etf_multi_asset")
    start_date: Optional[str] = Field(default="2007-06-01")
    end_date: Optional[str] = Field(default=None)
    rebalance_freq: str = Field(default="monthly")
    cost_bps: float = Field(default=10.0, ge=0.0, le=200.0)
    slippage_bps: float = Field(default=5.0, ge=0.0, le=100.0)
    execution_lag_days: int = Field(default=1, ge=1, le=5)
    lookback_days: int = Field(default=126, ge=42, le=504)
    initial_capital: float = Field(default=10000.0, ge=100.0, le=10_000_000.0)
    strategies: List[str] = Field(
        default_factory=lambda: [
            "equal_weight",
            "benchmark_60_40",
            "min_variance_lw",
            "hrp",
            "meridian_hmm_hrp",
            "meridian_conformal_bl",
        ]
    )
    focus_strategy: str = Field(default="meridian_hmm_hrp")
    audience: str = Field(default="beginner")


class EvidenceAuditRequest(BaseModel):
    universe_id: str = Field(default="etf_multi_asset")
    start_date: Optional[str] = Field(default="2007-06-01")
    end_date: Optional[str] = Field(default=None)
    rebalance_freq: str = Field(default="monthly")
    cost_bps: float = Field(default=10.0, ge=0.0, le=200.0)


class OverfitTrapRequest(BaseModel):
    seed: int = Field(default=42, ge=1, le=99999)
    cost_bps: float = Field(default=10.0, ge=0.0, le=100.0)


class StressTestRequest(BaseModel):
    strategy_weights: Dict[str, Dict[str, float]]
    equity_shock_pct: float = Field(default=-25.0, ge=-70.0, le=40.0)
    rate_shock_bps: float = Field(default=150.0, ge=-300.0, le=500.0)
    inflation_shock_pct: float = Field(default=4.0, ge=-5.0, le=15.0)
    correlation_stress: float = Field(default=0.55, ge=0.0, le=1.0)


class FoundationsRequest(BaseModel):
    monthly_income: float = Field(default=4200.0, ge=200.0, le=100000.0)
    monthly_essentials: float = Field(default=2600.0, ge=100.0, le=80000.0)
    current_emergency_cash: float = Field(default=3500.0, ge=0.0, le=1000000.0)
    debt_balance: float = Field(default=6500.0, ge=0.0, le=500000.0)
    debt_apr_pct: float = Field(default=21.5, ge=0.0, le=45.0)
    monthly_surplus_to_allocate: float = Field(default=650.0, ge=50.0, le=50000.0)
    horizon_years: int = Field(default=10, ge=2, le=35)
    seed: int = Field(default=42, ge=1, le=99999)


class FeeDragRequest(BaseModel):
    initial_amount: float = Field(default=10000.0, ge=0.0, le=5000000.0)
    monthly_contribution: float = Field(default=300.0, ge=0.0, le=50000.0)
    gross_annual_return_pct: float = Field(default=7.5, ge=1.0, le=15.0)
    horizon_years: int = Field(default=25, ge=5, le=45)


class PanicSellingRequest(BaseModel):
    initial_amount: float = Field(default=10000.0, ge=100.0, le=5000000.0)
    monthly_contribution: float = Field(default=250.0, ge=0.0, le=50000.0)
    panic_drawdown_pct: float = Field(default=20.0, ge=5.0, le=50.0)
    reentry_wait_months: int = Field(default=6, ge=1, le=24)
    benchmark_asset: str = Field(default="SPY")


class ClaimAuditRequest(BaseModel):
    claim_text: str = Field(..., min_length=5, max_length=4000)


# ---------------------------- Helper Serializers ----------------------------


def _serialize_arena(arena: MultiStrategyArenaResult, req: ArenaRequest) -> Dict[str, Any]:
    ref_strat = next(iter(arena.strategies.values()))
    dates = ref_strat.dates
    n_days = len(dates)
    stride = max(1, n_days // 260)
    sample_idx = list(range(0, n_days, stride))
    if sample_idx[-1] != n_days - 1:
        sample_idx.append(n_days - 1)

    b60_ret = arena.strategies["benchmark_60_40"].net_returns if "benchmark_60_40" in arena.strategies else None
    n_trials = len(arena.strategies)

    metrics: Dict[str, Any] = {}
    dsr_map: Dict[str, Any] = {}
    boot_map: Dict[str, Any] = {}
    ff5_map: Dict[str, Any] = {}
    latest_weights: Dict[str, Dict[str, float]] = {}
    avg_weights: Dict[str, Dict[str, float]] = {}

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
            benchmark_returns=b60_ret if (b60_ret is not None and sid != "benchmark_60_40") else None,
            n_boot=400,
            seed=42,
        )
        ff5_map[sid] = compute_fama_french_5f_attribution(sres.net_returns, arena.dataset.ff5)
        latest_weights[sid] = {col: round(float(sres.weights[col].iloc[-1]), 4) for col in sres.weights.columns}
        avg_weights[sid] = {col: round(float(sres.weights[col].mean()), 4) for col in sres.weights.columns}

    # Build synchronized time-series payload (equity, drawdowns, regimes, rolling Sharpe)
    reg_probs = arena.regime_result.probabilities.reindex(dates).ffill().fillna(0.0)
    reg_dom = arena.regime_result.dominant_regime.reindex(dates).ffill().fillna(0).astype(int)
    reg_feats = arena.regime_result.features.reindex(dates).ffill().fillna(0.0)

    # Precompute rolling 252d Sharpe per strategy
    rolling_sharpe: Dict[str, pd.Series] = {}
    for sid, sres in arena.strategies.items():
        ex = sres.net_returns - arena.rf_eval.reindex(dates).fillna(0.0)
        rm = ex.rolling(252, min_periods=126).mean()
        rs = ex.rolling(252, min_periods=126).std(ddof=1).replace(0.0, np.nan)
        rolling_sharpe[sid] = ((rm / rs) * np.sqrt(252.0)).clip(-4.0, 5.0)

    timeseries = []
    for i in sample_idx:
        dt = dates[i]
        point: Dict[str, Any] = {
            "date": dt.strftime("%Y-%m-%d"),
            "regime": int(reg_dom.iloc[i]),
            "p_calm": round(float(reg_probs["p_calm"].iloc[i]), 3),
            "p_transitional": round(float(reg_probs["p_transitional"].iloc[i]), 3),
            "p_crisis": round(float(reg_probs["p_crisis"].iloc[i]), 3),
            "vol_21d": round(float(reg_feats["vol_21d"].iloc[i] * 100.0), 2),
            "avg_corr_63d": round(float(reg_feats["avg_corr_63d"].iloc[i]), 3),
            "eq_bond_corr_63d": round(float(reg_feats["eq_bond_corr_63d"].iloc[i]), 3),
            "equity": {},
            "drawdown_pct": {},
            "rolling_sharpe": {},
        }
        for sid, sres in arena.strategies.items():
            point["equity"][sid] = round(float(sres.equity_curve.iloc[i]), 2)
            point["drawdown_pct"][sid] = round(float(sres.drawdown_series.iloc[i] * 100.0), 2)
            rsh = rolling_sharpe[sid].iloc[i]
            point["rolling_sharpe"][sid] = round(float(rsh), 3) if pd.notna(rsh) else None
        timeseries.append(point)

    # Focus strategy monthly weight evolution (~90 points)
    focus_id = req.focus_strategy if req.focus_strategy in arena.strategies else ref_strat.strategy_id
    focus_w = arena.strategies[focus_id].weights
    w_stride = max(1, len(focus_w) // 90)
    w_idx = list(range(0, len(focus_w), w_stride))
    if w_idx[-1] != len(focus_w) - 1:
        w_idx.append(len(focus_w) - 1)
    weight_timeline = [
        {
            "date": focus_w.index[i].strftime("%Y-%m-%d"),
            **{col: round(float(focus_w[col].iloc[i] * 100.0), 2) for col in focus_w.columns},
        }
        for i in w_idx
    ]

    # Calendar year returns comparison
    cal_years: Dict[str, Dict[str, float]] = {}
    for sid, sres in arena.strategies.items():
        yr = (1.0 + sres.net_returns).resample("YE").prod() - 1.0
        for dt, val in yr.items():
            y_str = str(dt.year)
            cal_years.setdefault(y_str, {})[sid] = round(float(val * 100.0), 2)
    annual_returns = [{"year": y, **vals} for y, vals in sorted(cal_years.items())]

    crisis_scorecard = compute_crisis_scorecard(arena)
    reg_corrs = compute_regime_conditional_correlations(
        arena.dataset.returns.loc[arena.eval_start_date : arena.eval_end_date],
        arena.regime_result.dominant_regime,
    )
    conformal_dict = arena.conformal_audit.__dict__ if arena.conformal_audit else None

    # Load precomputed real CSCV PBO if default full ETF window, else None (computed on-demand in Evidence Lab)
    cscv_hint = None
    if BENCHMARK_JSON.exists() and req.universe_id == "etf_multi_asset":
        try:
            bm = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
            cscv_hint = bm.get("etf_multi_asset", {}).get("cscv_pbo")
        except Exception:
            cscv_hint = None

    explanation = generate_grounded_explanation(
        eval_start=arena.eval_start_date,
        eval_end=arena.eval_end_date,
        focus_strategy_id=focus_id,
        metrics_by_strategy=metrics,
        dsr_by_strategy=dsr_map,
        bootstrap_by_strategy=boot_map,
        ff5_by_strategy=ff5_map,
        crisis_scorecard=crisis_scorecard,
        cscv_pbo=cscv_hint,
        conformal_audit=conformal_dict,
        cost_bps=req.cost_bps,
        slippage_bps=req.slippage_bps,
        audience=req.audience,
    )

    return {
        "meta": {
            "universe_id": arena.dataset.universe_id,
            "universe_title": arena.dataset.title,
            "source": arena.dataset.source,
            "is_synthetic": arena.dataset.is_synthetic,
            "eval_start": arena.eval_start_date,
            "eval_end": arena.eval_end_date,
            "eval_days": arena.eval_days,
            "cost_bps": req.cost_bps,
            "slippage_bps": req.slippage_bps,
            "execution_lag_days": req.execution_lag_days,
            "rebalance_freq": req.rebalance_freq,
            "initial_capital": req.initial_capital,
            "focus_strategy": focus_id,
            "tickers": list(ref_strat.weights.columns),
            "assets": arena.dataset.assets,
            "caveats": arena.dataset.caveats,
            "hmm_refit_count": len(arena.regime_result.refit_dates),
            "hmm_transition_matrix": arena.regime_result.latest_transition_matrix,
        },
        "strategies_meta": [s for s in STRATEGY_CATALOG if s["id"] in arena.strategies],
        "metrics": metrics,
        "dsr": dsr_map,
        "bootstrap": boot_map,
        "ff5": ff5_map,
        "conformal_audit": conformal_dict,
        "latest_weights": latest_weights,
        "avg_weights": avg_weights,
        "weight_timeline": weight_timeline,
        "timeseries": timeseries,
        "annual_returns": annual_returns,
        "crisis_scorecard": crisis_scorecard,
        "regime_correlations": reg_corrs,
        "explanation": explanation,
    }


# ---------------------------- Routes ----------------------------


@app.get("/api/health")
def api_health() -> Dict[str, Any]:
    integrity = verify_dataset_integrity()
    return {
        "status": "ok",
        "version": __version__,
        "dataset_integrity_valid": integrity["all_valid"],
        "educational_only": True,
    }


@app.get("/api/meta")
def api_meta() -> Dict[str, Any]:
    manifest = load_manifest()
    integrity = verify_dataset_integrity()
    benchmark_snapshot = None
    if BENCHMARK_JSON.exists():
        try:
            benchmark_snapshot = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
        except Exception:
            benchmark_snapshot = None

    return {
        "version": __version__,
        "strategies": STRATEGY_CATALOG,
        "universes": [
            {
                "id": "etf_multi_asset",
                "title": manifest["universes"]["etf_multi_asset"]["title"],
                "description": manifest["universes"]["etf_multi_asset"]["description"],
                "start": manifest["universes"]["etf_multi_asset"]["start"],
                "end": manifest["universes"]["etf_multi_asset"]["end"],
                "trading_days": manifest["universes"]["etf_multi_asset"]["trading_days"],
                "assets": manifest["universes"]["etf_multi_asset"]["assets"],
            },
            {
                "id": "kf_10_industry",
                "title": manifest["universes"]["kf_10_industry"]["title"],
                "description": manifest["universes"]["kf_10_industry"]["description"],
                "start": manifest["universes"]["kf_10_industry"]["start"],
                "end": manifest["universes"]["kf_10_industry"]["end"],
                "trading_days": manifest["universes"]["kf_10_industry"]["trading_days"],
                "assets": manifest["universes"]["kf_10_industry"]["assets"],
            },
            {
                "id": "synthetic_null",
                "title": "Synthetic Zero-Alpha Regime Market (8 Assets, Seeded)",
                "description": "Controlled 3-regime Student-t benchmark with mathematically zero return-forecasting alpha to audit overfitting detectors.",
                "start": "2011-01-03",
                "end": "2025-07-04",
                "trading_days": 3779,
                "assets": [],
            },
        ],
        "integrity": integrity,
        "manifest_sources": manifest.get("factor_and_rate_sources", {}),
        "caveats": manifest.get("methodology_and_caveats", []),
        "preset_claims": PRESET_CLAIMS,
        "benchmark_snapshot": benchmark_snapshot,
    }


@app.post("/api/arena/run")
def api_run_arena(req: ArenaRequest) -> Dict[str, Any]:
    cache_key = req.model_dump_json()
    if cache_key in _ARENA_PAYLOAD_CACHE:
        return _ARENA_PAYLOAD_CACHE[cache_key]

    try:
        ds = load_universe(req.universe_id)
        reg = _get_cached_regime(req.universe_id, req.end_date)
        cfg = BacktestConfig(
            universe_id=req.universe_id,
            start_date=req.start_date,
            end_date=req.end_date,
            rebalance_freq=req.rebalance_freq,
            cost_bps=req.cost_bps,
            slippage_bps=req.slippage_bps,
            execution_lag_days=req.execution_lag_days,
            lookback_days=req.lookback_days,
            initial_capital=req.initial_capital,
            strategies=req.strategies,
        )
        arena = run_strategy_arena(ds, cfg, precomputed_regimes=reg)
        payload = _serialize_arena(arena, req)
        if len(_ARENA_PAYLOAD_CACHE) > 24:
            _ARENA_PAYLOAD_CACHE.clear()
        _ARENA_PAYLOAD_CACHE[cache_key] = payload
        return payload
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Arena computation failed: {exc}") from exc


@app.post("/api/evidence/cscv")
def api_evidence_cscv(req: EvidenceAuditRequest) -> Dict[str, Any]:
    # Return cached benchmark CSCV + cost sweep instantly when matching canonical full window
    if (
        BENCHMARK_JSON.exists()
        and req.universe_id == "etf_multi_asset"
        and req.start_date == "2007-06-01"
        and req.end_date is None
        and req.rebalance_freq == "monthly"
        and abs(req.cost_bps - 10.0) < 1e-6
    ):
        bm = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
        etf = bm.get("etf_multi_asset", {})
        if etf.get("cscv_pbo") and etf.get("cost_sensitivity"):
            return {
                "cscv_pbo": etf["cscv_pbo"],
                "cost_sensitivity": etf["cost_sensitivity"],
                "from_verified_benchmark_cache": True,
            }

    ds = load_universe(req.universe_id)
    reg = _get_cached_regime(req.universe_id, req.end_date)
    cscv = build_real_strategy_cscv_matrix(ds, req.start_date, req.end_date, precomputed_regimes=reg, cost_bps=req.cost_bps)
    sweep = compute_cost_sensitivity_sweep(ds, req.start_date, req.end_date, req.rebalance_freq, precomputed_regimes=reg)
    return {
        "cscv_pbo": cscv,
        "cost_sensitivity": sweep,
        "from_verified_benchmark_cache": False,
    }


@app.post("/api/evidence/overfitting-trap")
def api_overfit_trap(req: OverfitTrapRequest) -> Dict[str, Any]:
    return run_overfitting_trap_demo(seed=req.seed, cost_bps=req.cost_bps)


@app.post("/api/risk/stress-test")
def api_stress_test(req: StressTestRequest) -> Dict[str, Any]:
    return simulate_macro_stress_shock(
        strategy_weights=req.strategy_weights,
        equity_shock_pct=req.equity_shock_pct,
        rate_shock_bps=req.rate_shock_bps,
        inflation_shock_pct=req.inflation_shock_pct,
        correlation_stress=req.correlation_stress,
    )


@app.post("/api/access/foundations")
def api_access_foundations(req: FoundationsRequest) -> Dict[str, Any]:
    ds = load_universe("etf_multi_asset")
    # Build historical 60/40 proxy monthly distribution from verified SPY & IEF returns
    r_6040 = 0.60 * ds.returns["SPY"] + 0.40 * ds.returns["IEF"]
    return simulate_foundations_tradeoff(
        monthly_income=req.monthly_income,
        monthly_essentials=req.monthly_essentials,
        current_emergency_cash=req.current_emergency_cash,
        debt_balance=req.debt_balance,
        debt_apr_pct=req.debt_apr_pct,
        monthly_surplus_to_allocate=req.monthly_surplus_to_allocate,
        horizon_years=req.horizon_years,
        historical_portfolio_returns=r_6040,
        seed=req.seed,
    )


@app.post("/api/access/fee-drag")
def api_access_fee_drag(req: FeeDragRequest) -> Dict[str, Any]:
    return simulate_fee_drag(
        initial_amount=req.initial_amount,
        monthly_contribution=req.monthly_contribution,
        gross_annual_return_pct=req.gross_annual_return_pct,
        horizon_years=req.horizon_years,
    )


@app.post("/api/access/panic-selling")
def api_access_panic_selling(req: PanicSellingRequest) -> Dict[str, Any]:
    ds = load_universe("etf_multi_asset")
    if req.benchmark_asset == "60_40":
        risky = (0.60 * ds.returns["SPY"] + 0.40 * ds.returns["IEF"]).loc["2007-06-01":]
    elif req.benchmark_asset in ds.returns.columns:
        risky = ds.returns[req.benchmark_asset].loc["2007-06-01":]
    else:
        risky = ds.returns["SPY"].loc["2007-06-01":]
    cash = ds.returns["SHY"].loc["2007-06-01":]
    return simulate_panic_selling(
        risky_returns=risky,
        cash_returns=cash,
        initial_amount=req.initial_amount,
        monthly_contribution=req.monthly_contribution,
        panic_drawdown_pct=req.panic_drawdown_pct,
        reentry_wait_months=req.reentry_wait_months,
    )


@app.post("/api/audit/claim")
def api_audit_claim(req: ClaimAuditRequest) -> Dict[str, Any]:
    return audit_financial_claim(req.claim_text)


@app.post("/api/evidence/export-dossier")
def api_export_dossier(req: ArenaRequest) -> PlainTextResponse:
    """Export a standalone reproducible Markdown Evidence & Limitations Dossier."""
    payload = api_run_arena(req)
    integrity = verify_dataset_integrity()
    m = payload["meta"]
    exp = payload["explanation"]

    lines = [
        "# Meridian — Reproducible Evidence & Limitations Research Dossier",
        "",
        f"> **Generated (UTC):** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%SZ')}  ",
        f"> **Educational Disclaimer:** {exp['educational_disclaimer']}",
        "",
        "## 1. Experiment Configuration & Provenance",
        f"- **Universe:** {m['universe_title']} (`{m['universe_id']}`)",
        f"- **Evaluation Period:** `{m['eval_start']}` to `{m['eval_end']}` ({m['eval_days']} trading days)",
        f"- **Execution Realism:** T+{m['execution_lag_days']} execution lag, `{m['rebalance_freq']}` rebalancing, `{m['cost_bps']:.1f}` bps transaction cost + `{m['slippage_bps']:.1f}` bps slippage",
        f"- **Dataset SHA-256 Integrity Verified:** `{integrity['all_valid']}`",
        f"- **Primary Data Source:** {m['source']}",
        "",
        "## 2. Walk-Forward Performance vs. Baselines",
        "| Strategy | CAGR | Ann. Vol | Sharpe | 95% Bootstrap Sharpe CI | Max DD | 95% CVaR | DSR | Turnover/yr |",
        "| :--- | ---: | ---: | ---: | :---: | ---: | ---: | ---: | ---: |",
    ]
    for s in payload["strategies_meta"]:
        sid = s["id"]
        sm = payload["metrics"][sid]
        sb = payload["bootstrap"][sid]
        sd = payload["dsr"][sid]
        ci = sb.get("sharpe_ci95", [0, 0])
        lines.append(
            f"| {s['name']} | {sm['cagr']*100:.2f}% | {sm['ann_volatility']*100:.2f}% | "
            f"{sm['sharpe']:.2f} | [{ci[0]:.2f}, {ci[1]:.2f}] | {sm['max_drawdown']*100:.2f}% | "
            f"{sm['cvar_95_daily']*100:.2f}% | {sd['dsr']*100:.1f}% | {sm['annualized_turnover']*100:.1f}% |"
        )

    lines.extend(["", f"## 3. Grounded Synthesis ({exp['audience'].title()} Mode)", f"**Headline:** {exp['headline']}", ""])
    for p in exp["paragraphs"]:
        lines.extend([p, ""])

    lines.extend(["## 4. Documented Failure Modes & Structural Limitations"])
    for fm in exp["failure_modes"]:
        lines.append(f"- **[{fm['severity']}] {fm['category']}:** {fm['detail']}")

    lines.extend(["", "## 5. Independent Verification Checklist"])
    for idx, item in enumerate(exp["verification_checklist"], start=1):
        lines.append(f"{idx}. {item}")

    lines.extend(["", "## 6. Dataset File Checksums (SHA-256)"])
    for chk in integrity["checks"]:
        lines.append(f"- `{chk['file']}` ({chk['rows']} rows): `{chk['actual_sha256']}`")

    return PlainTextResponse(
        content="\n".join(lines),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="meridian-evidence-dossier.md"'},
    )


# ---------------------------- Static Frontend Serving ----------------------------

if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
