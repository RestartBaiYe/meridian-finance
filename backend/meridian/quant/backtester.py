"""
Strictly Causal Walk-Forward Multi-Strategy Backtest Engine.

Core anti-leakage & realism guarantees:
  1. Point-in-time decisions: Portfolio target weights at rebalance index `t`
     are computed using ONLY returns, risk-free rates, and ML models fit on
     data up to and including `t`.
  2. Execution lag (`execution_lag_days >= 1`, default T+1): Target weights
     decided after close on day `t` take effect starting on return day `t + lag`.
  3. Realistic daily weight drift: Between rebalances, asset weights drift
     proportionally with daily returns rather than assuming free daily rebalancing.
  4. Explicit friction modeling: On every execution day, two-way turnover
     sum(|w_target - w_pre|) pays `(cost_bps + slippage_bps) / 10000` directly
     from portfolio NAV.
  5. Time-varying risk-free rate: Excess returns and Sharpe ratios subtract
     actual historical daily U.S. Treasury Bill yields (`rf_daily`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from meridian.data.loader import MarketDataset
from meridian.ml.conformal import ConformalCalibrationAudit, WalkForwardConformalEngine
from meridian.ml.regime_hmm import CausalRegimeResult, run_causal_regime_filter
from meridian.quant.allocators import (
    STRATEGY_CATALOG,
    benchmark_60_40_allocator,
    equal_weight_allocator,
    hrp_allocator,
    meridian_conformal_bl_allocator,
    meridian_hmm_hrp_allocator,
    min_variance_lw_allocator,
)

REBALANCE_PERIODS: Dict[str, int] = {
    "weekly": 5,
    "biweekly": 10,
    "monthly": 21,
    "quarterly": 63,
}


@dataclass
class BacktestConfig:
    universe_id: str = "etf_multi_asset"
    start_date: Optional[str] = "2007-06-01"
    end_date: Optional[str] = None
    rebalance_freq: str = "monthly"
    cost_bps: float = 10.0
    slippage_bps: float = 5.0
    execution_lag_days: int = 1
    lookback_days: int = 126
    initial_capital: float = 10000.0
    strategies: List[str] = field(
        default_factory=lambda: [
            "equal_weight",
            "benchmark_60_40",
            "min_variance_lw",
            "hrp",
            "meridian_hmm_hrp",
            "meridian_conformal_bl",
        ]
    )


@dataclass
class StrategyBacktestResult:
    strategy_id: str
    name: str
    category: str
    color: str
    dates: pd.DatetimeIndex
    net_returns: pd.Series
    gross_returns: pd.Series
    equity_curve: pd.Series
    drawdown_series: pd.Series
    weights: pd.DataFrame
    daily_turnover: pd.Series
    total_cost_drag_pct: float
    annualized_turnover: float
    rebalance_count: int


@dataclass
class MultiStrategyArenaResult:
    config: BacktestConfig
    dataset: MarketDataset
    eval_start_date: str
    eval_end_date: str
    eval_days: int
    regime_result: CausalRegimeResult
    conformal_audit: Optional[ConformalCalibrationAudit]
    strategies: Dict[str, StrategyBacktestResult]
    rf_eval: pd.Series


def _simulate_single_strategy(
    strategy_id: str,
    returns: pd.DataFrame,
    regime_result: CausalRegimeResult,
    conformal_forecasts: Dict[int, Any],
    eval_start_idx: int,
    config: BacktestConfig,
) -> StrategyBacktestResult:
    meta = next((s for s in STRATEGY_CATALOG if s["id"] == strategy_id), None)
    if meta is None:
        raise ValueError(f"Unknown strategy_id: {strategy_id}")

    tickers = list(returns.columns)
    ret_mat = returns.to_numpy(dtype=float)
    n_total, n_assets = ret_mat.shape
    rebal_step = REBALANCE_PERIODS.get(config.rebalance_freq, 21)
    lag = max(1, int(config.execution_lag_days))
    total_friction = (config.cost_bps + config.slippage_bps) / 10000.0

    prob_mat = regime_result.probabilities.to_numpy(dtype=float)
    eq_bond_corr_vec = regime_result.features["eq_bond_corr_63d"].to_numpy(dtype=float)

    # Pre-compute target weights strictly at decision dates `dec_t` -> executed on `exec_t = dec_t + lag`
    scheduled_targets: Dict[int, np.ndarray] = {}
    last_target: Optional[np.ndarray] = None

    first_decision = max(config.lookback_days, eval_start_idx - lag)
    for dec_t in range(first_decision, n_total - lag, rebal_step):
        win_start = max(0, dec_t - config.lookback_days + 1)
        win = ret_mat[win_start : dec_t + 1]
        if strategy_id == "equal_weight":
            w_t = equal_weight_allocator(n_assets)
        elif strategy_id == "benchmark_60_40":
            w_t = benchmark_60_40_allocator(tickers)
        elif strategy_id == "min_variance_lw":
            w_t = min_variance_lw_allocator(win)
        elif strategy_id == "hrp":
            w_t = hrp_allocator(win)
        elif strategy_id == "meridian_hmm_hrp":
            w_t = meridian_hmm_hrp_allocator(
                win,
                tickers=tickers,
                regime_probs_t=prob_mat[dec_t],
                eq_bond_corr_t=float(eq_bond_corr_vec[dec_t]),
                prev_weights=last_target,
            )
        elif strategy_id == "meridian_conformal_bl":
            fc = conformal_forecasts[dec_t]
            w_t = meridian_conformal_bl_allocator(
                win,
                tickers=tickers,
                forecast=fc,
                regime_probs_t=prob_mat[dec_t],
                prev_weights=last_target,
            )
        else:
            raise ValueError(f"Unsupported strategy: {strategy_id}")

        scheduled_targets[dec_t + lag] = w_t
        last_target = w_t

    # Run daily NAV simulation starting at eval_start_idx
    eval_len = n_total - eval_start_idx
    eval_dates = returns.index[eval_start_idx:]

    net_rets = np.zeros(eval_len, dtype=float)
    gross_rets = np.zeros(eval_len, dtype=float)
    turnovers = np.zeros(eval_len, dtype=float)
    weight_hist = np.zeros((eval_len, n_assets), dtype=float)

    # Initial allocation at first available scheduled target (or fallback)
    if eval_start_idx in scheduled_targets:
        w_cur = scheduled_targets[eval_start_idx].copy()
        rebal_count = 1
    else:
        # Fallback: compute initial decision from data strictly before eval_start_idx
        dec_init = max(config.lookback_days, eval_start_idx - lag)
        win = ret_mat[max(0, dec_init - config.lookback_days + 1) : dec_init + 1]
        if strategy_id == "benchmark_60_40":
            w_cur = benchmark_60_40_allocator(tickers)
        elif strategy_id == "equal_weight":
            w_cur = equal_weight_allocator(n_assets)
        else:
            w_cur = hrp_allocator(win)
        rebal_count = 1

    # Initial entry cost (one-way entering initial portfolio)
    init_cost = total_friction

    for idx_rel in range(eval_len):
        t = eval_start_idx + idx_rel
        day_cost = 0.0
        if idx_rel == 0:
            day_cost = init_cost
            turnovers[idx_rel] = 1.0
        elif t in scheduled_targets:
            w_new = scheduled_targets[t]
            to = float(np.sum(np.abs(w_new - w_cur)))
            turnovers[idx_rel] = to
            day_cost = to * total_friction
            w_cur = w_new.copy()
            rebal_count += 1

        weight_hist[idx_rel] = w_cur
        r_vec = ret_mat[t]
        g_ret = float(w_cur @ r_vec)
        n_ret = (1.0 - day_cost) * (1.0 + g_ret) - 1.0

        gross_rets[idx_rel] = g_ret
        net_rets[idx_rel] = n_ret

        # Drift weights by today's realized returns
        grown = w_cur * (1.0 + r_vec)
        denom = float(np.sum(grown))
        if denom > 1e-12:
            w_cur = grown / denom

    equity = config.initial_capital * np.cumprod(1.0 + net_rets)
    gross_equity = config.initial_capital * np.cumprod(1.0 + gross_rets)
    running_peak = np.maximum.accumulate(equity)
    drawdown = equity / running_peak - 1.0

    # Cumulative cost drag in percentage points of annualized return
    n_years = max(eval_len / 252.0, 1e-6)
    cagr_net = (equity[-1] / config.initial_capital) ** (1.0 / n_years) - 1.0
    cagr_gross = (gross_equity[-1] / config.initial_capital) ** (1.0 / n_years) - 1.0
    cost_drag_ann = float(max(0.0, cagr_gross - cagr_net))
    ann_turnover = float(np.sum(turnovers[1:]) / n_years) if eval_len > 1 else 0.0

    return StrategyBacktestResult(
        strategy_id=strategy_id,
        name=meta["name"],
        category=meta["category"],
        color=meta["color"],
        dates=eval_dates,
        net_returns=pd.Series(net_rets, index=eval_dates, name=strategy_id),
        gross_returns=pd.Series(gross_rets, index=eval_dates, name=f"{strategy_id}_gross"),
        equity_curve=pd.Series(equity, index=eval_dates, name=strategy_id),
        drawdown_series=pd.Series(drawdown, index=eval_dates, name=strategy_id),
        weights=pd.DataFrame(weight_hist, index=eval_dates, columns=tickers),
        daily_turnover=pd.Series(turnovers, index=eval_dates, name="turnover"),
        total_cost_drag_pct=cost_drag_ann,
        annualized_turnover=ann_turnover,
        rebalance_count=rebal_count,
    )


def run_strategy_arena(
    dataset: MarketDataset,
    config: Optional[BacktestConfig] = None,
    precomputed_regimes: Optional[CausalRegimeResult] = None,
) -> MultiStrategyArenaResult:
    """
    Execute a synchronized walk-forward multi-strategy comparison across the dataset.
    Warmup history before `config.start_date` is preserved strictly for causal lookback
    windows and HMM estimation, while evaluation begins cleanly at `eval_start_idx`.
    """
    cfg = config or BacktestConfig(universe_id=dataset.universe_id)
    returns = dataset.returns
    rf_daily = dataset.rf_daily

    # Slice end_date strictly BEFORE running HMM or any calculation so no future data even enters memory!
    if cfg.end_date:
        te = pd.Timestamp(cfg.end_date)
        returns = returns.loc[returns.index <= te]
        rf_daily = rf_daily.loc[rf_daily.index <= te]

    n_total = len(returns)
    if n_total < 260:
        raise ValueError(f"Insufficient trading days ({n_total}) for walk-forward backtest; need at least 260.")

    # Run strictly causal HMM on the data up to end_date ONLY
    regime_result = precomputed_regimes or run_causal_regime_filter(returns, min_train_days=210, refit_interval=126)

    # Determine evaluation start index (ensuring at least warmup + lookback_days history exists)
    min_eval_idx = max(210, cfg.lookback_days + max(1, cfg.execution_lag_days))
    if cfg.start_date:
        ts = pd.Timestamp(cfg.start_date)
        pos = int(returns.index.searchsorted(ts))
        eval_start_idx = max(min_eval_idx, pos)
    else:
        eval_start_idx = min_eval_idx

    if eval_start_idx >= n_total - 25:
        eval_start_idx = max(min_eval_idx, n_total - 126)

    # Precompute causal conformal forecasts strictly at decision dates if needed
    conformal_forecasts: Dict[int, Any] = {}
    conformal_audit: Optional[ConformalCalibrationAudit] = None
    if "meridian_conformal_bl" in cfg.strategies:
        rebal_step = REBALANCE_PERIODS.get(cfg.rebalance_freq, 21)
        lag = max(1, int(cfg.execution_lag_days))
        first_decision = max(cfg.lookback_days, eval_start_idx - lag)
        ret_mat = returns.to_numpy(dtype=float)
        rf_vec = rf_daily.to_numpy(dtype=float)
        prob_mat = regime_result.probabilities.to_numpy(dtype=float)
        conf_engine = WalkForwardConformalEngine(horizon=21, alpha=0.20, ridge_alpha=25.0)
        for dec_t in range(first_decision, n_total - lag, rebal_step):
            conformal_forecasts[dec_t] = conf_engine.forecast_at(ret_mat, rf_vec, prob_mat, dec_t)
        conformal_audit = conf_engine.get_calibration_audit()

    strat_results: Dict[str, StrategyBacktestResult] = {}
    for sid in cfg.strategies:
        strat_results[sid] = _simulate_single_strategy(
            strategy_id=sid,
            returns=returns,
            regime_result=regime_result,
            conformal_forecasts=conformal_forecasts,
            eval_start_idx=eval_start_idx,
            config=cfg,
        )

    eval_dates = returns.index[eval_start_idx:]
    return MultiStrategyArenaResult(
        config=cfg,
        dataset=dataset,
        eval_start_date=eval_dates[0].strftime("%Y-%m-%d"),
        eval_end_date=eval_dates[-1].strftime("%Y-%m-%d"),
        eval_days=int(len(eval_dates)),
        regime_result=regime_result,
        conformal_audit=conformal_audit,
        strategies=strat_results,
        rf_eval=rf_daily.iloc[eval_start_idx:],
    )
