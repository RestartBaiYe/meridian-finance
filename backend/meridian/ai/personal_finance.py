"""
Financial Access & Personal Decision Learning Studio (Strictly Educational).

Models foundational personal finance trade-offs using empirical historical market
return distributions (from Meridian's verified 2006–2026 dataset) and seeded
block-bootstrap Monte Carlo simulation — WITHOUT collecting, storing, or transmitting
any personal financial information (PII) or giving personalized investment advice.

Modules:
  1. Foundations Priority Simulator: Emergency runway + high-APR debt paydown
     (certain return) vs. uncertain market investing (10th / 50th / 90th percentiles).
  2. Compound Fee-Drag Visualizer: Long-horizon dollar impact of expense ratios.
  3. Behavioral Panic-Selling Historical Replay: Quantifies the real historical cost
     of capitulating during drawdowns on verified 2007–2026 market data.
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd


def simulate_foundations_tradeoff(
    monthly_income: float = 4000.0,
    monthly_essentials: float = 2600.0,
    current_emergency_cash: float = 3000.0,
    debt_balance: float = 6000.0,
    debt_apr_pct: float = 21.0,
    monthly_surplus_to_allocate: float = 600.0,
    horizon_years: int = 10,
    historical_portfolio_returns: pd.Series | None = None,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    Compare allocating a monthly surplus toward:
      Path A: Guaranteed debt paydown (APR) first, then diversified market investing.
      Path B: Investing immediately while carrying minimum-only debt payments.
    Uses block-bootstrapped empirical monthly returns from verified 60/40 or SPY data
    to show full uncertainty cones (P10 / P50 / P90) rather than a naive fixed CAGR!
    """
    months = max(12, min(480, int(horizon_years * 12)))
    surplus = max(50.0, float(monthly_surplus_to_allocate))
    runway_months = float(current_emergency_cash / max(1.0, monthly_essentials))

    # Build empirical monthly return pool from verified market data (fallback: calibrated historical stats)
    if historical_portfolio_returns is not None and len(historical_portfolio_returns) > 250:
        monthly_pool = ((1.0 + historical_portfolio_returns).resample("ME").prod() - 1.0).dropna().to_numpy(dtype=float)
    else:
        rng_fb = np.random.default_rng(seed)
        monthly_pool = rng_fb.normal(0.006, 0.032, size=240)

    n_sim = 400
    rng = np.random.default_rng(seed)
    n_pool = len(monthly_pool)
    r_debt_m = (debt_apr_pct / 100.0) / 12.0
    # Minimum debt payment covers interest + 1.5% principal (or $25 min)
    min_debt_pmt = max(25.0, debt_balance * (r_debt_m + 0.015)) if debt_balance > 0 else 0.0

    # Block-bootstrap monthly returns (average block length 6 months)
    sim_rets = np.empty((n_sim, months), dtype=float)
    for s in range(n_sim):
        idx = np.empty(months, dtype=int)
        idx[0] = int(rng.integers(0, n_pool))
        for m in range(1, months):
            if rng.random() < (1.0 / 6.0):
                idx[m] = int(rng.integers(0, n_pool))
            else:
                idx[m] = (idx[m - 1] + 1) % n_pool
        sim_rets[s] = monthly_pool[idx]

    # Path A: Pay high-APR debt aggressively first with full surplus, then invest surplus
    net_a = np.zeros((n_sim, months + 1), dtype=float)
    # Path B: Pay only minimum debt payment (capped at surplus), invest remainder immediately
    net_b = np.zeros((n_sim, months + 1), dtype=float)

    debt_a = np.full(n_sim, float(debt_balance))
    inv_a = np.zeros(n_sim, dtype=float)
    debt_b = np.full(n_sim, float(debt_balance))
    inv_b = np.zeros(n_sim, dtype=float)

    net_a[:, 0] = current_emergency_cash - debt_a
    net_b[:, 0] = current_emergency_cash - debt_b

    debt_free_month_a = 0 if debt_balance <= 0 else months
    debt_free_month_b = 0 if debt_balance <= 0 else months
    interest_paid_a = 0.0
    interest_paid_b = 0.0

    for m in range(months):
        rm = sim_rets[:, m]
        # Path A
        int_a = debt_a * r_debt_m
        interest_paid_a += float(int_a[0])
        debt_a_due = debt_a + int_a
        pay_a = np.minimum(debt_a_due, surplus)
        debt_a = np.maximum(0.0, debt_a_due - pay_a)
        leftover_a = surplus - pay_a
        inv_a = inv_a * (1.0 + rm) + leftover_a
        net_a[:, m + 1] = current_emergency_cash + inv_a - debt_a
        if debt_balance > 0 and debt_free_month_a == months and debt_a[0] <= 1e-2:
            debt_free_month_a = m + 1

        # Path B
        int_b = debt_b * r_debt_m
        interest_paid_b += float(int_b[0])
        debt_b_due = debt_b + int_b
        pay_b = np.minimum(debt_b_due, min(surplus, min_debt_pmt))
        debt_b = np.maximum(0.0, debt_b_due - pay_b)
        leftover_b = np.maximum(0.0, surplus - pay_b)
        inv_b = inv_b * (1.0 + rm) + leftover_b
        net_b[:, m + 1] = current_emergency_cash + inv_b - debt_b
        if debt_balance > 0 and debt_free_month_b == months and debt_b[0] <= 1e-2:
            debt_free_month_b = m + 1

    # Yearly trajectory summary for charts
    years_points = []
    for y in range(0, horizon_years + 1):
        mi = min(months, y * 12)
        years_points.append(
            {
                "year": y,
                "debt_first_p10": round(float(np.quantile(net_a[:, mi], 0.10)), 2),
                "debt_first_p50": round(float(np.quantile(net_a[:, mi], 0.50)), 2),
                "debt_first_p90": round(float(np.quantile(net_a[:, mi], 0.90)), 2),
                "invest_first_p10": round(float(np.quantile(net_b[:, mi], 0.10)), 2),
                "invest_first_p50": round(float(np.quantile(net_b[:, mi], 0.50)), 2),
                "invest_first_p90": round(float(np.quantile(net_b[:, mi], 0.90)), 2),
            }
        )

    prob_debt_first_wins = float(np.mean(net_a[:, -1] > net_b[:, -1]))
    median_advantage = float(np.median(net_a[:, -1] - net_b[:, -1]))

    # Foundations readiness checklist (educational diagnostics, not personalized advice)
    checklist = [
        {
            "pillar": "Emergency Cash Buffer",
            "status": "Strong (6+ mo)" if runway_months >= 6 else ("Building (3–6 mo)" if runway_months >= 3 else "Fragile (<3 mo)"),
            "metric": f"{runway_months:.1f} months of essentials",
            "why_it_matters": "Without 3–6 months of liquid reserves, an unexpected expense during a -25% market crash forces selling risky assets at depressed prices.",
        },
        {
            "pillar": "High-Interest Debt Drag",
            "status": "None" if debt_balance <= 0 else ("High Risk (>10% APR)" if debt_apr_pct >= 10 else "Moderate (<10% APR)"),
            "metric": f"${debt_balance:,.0f} @ {debt_apr_pct:.1f}% APR",
            "why_it_matters": f"Paying down {debt_apr_pct:.1f}% APR debt yields a mathematically risk-free {debt_apr_pct:.1f}% return — beating uncertain diversified markets in {prob_debt_first_wins*100:.0f}% of simulated paths.",
        },
        {
            "pillar": "Monthly Savings Rate",
            "status": "Healthy (15%+)" if (surplus / max(1.0, monthly_income)) >= 0.15 else "Modest (<15%)",
            "metric": f"{(surplus / max(1.0, monthly_income))*100:.1f}% of income (${surplus:,.0f}/mo)",
            "why_it_matters": "For early-career learners and students, savings consistency and cost control typically outweigh small strategy optimization differences.",
        },
    ]

    return {
        "educational_notice": "Educational mathematical simulation using historical index volatility; not personalized financial or debt advice.",
        "runway_months": round(runway_months, 2),
        "debt_free_months_debt_first": debt_free_month_a,
        "debt_free_months_invest_first": debt_free_month_b,
        "total_interest_debt_first": round(interest_paid_a, 2),
        "total_interest_invest_first": round(interest_paid_b, 2),
        "prob_debt_first_beats_invest_first": round(prob_debt_first_wins, 4),
        "median_net_worth_advantage_debt_first": round(median_advantage, 2),
        "trajectory": years_points,
        "foundations_checklist": checklist,
    }


def simulate_fee_drag(
    initial_amount: float = 10000.0,
    monthly_contribution: float = 300.0,
    gross_annual_return_pct: float = 7.5,
    horizon_years: int = 25,
    fee_tiers_pct: List[float] | None = None,
) -> Dict[str, Any]:
    """Quantify cumulative compounding drag of annual expense ratios / advisory fees."""
    tiers = fee_tiers_pct or [0.03, 0.50, 1.25, 2.00]
    years = max(5, min(45, int(horizon_years)))
    gross_r = gross_annual_return_pct / 100.0

    series_by_year = []
    final_vals: Dict[str, float] = {}
    total_contributed = initial_amount + monthly_contribution * 12 * years

    balances = {f"{fee:.2f}%": float(initial_amount) for fee in tiers}
    series_by_year.append({"year": 0, "contributed": round(initial_amount, 2), **{k: round(v, 2) for k, v in balances.items()}})

    for y in range(1, years + 1):
        for fee in tiers:
            key = f"{fee:.2f}%"
            net_m = ((1.0 + gross_r - fee / 100.0) ** (1.0 / 12.0)) - 1.0
            bal = balances[key]
            for _ in range(12):
                bal = bal * (1.0 + net_m) + monthly_contribution
            balances[key] = bal
        series_by_year.append(
            {
                "year": y,
                "contributed": round(initial_amount + monthly_contribution * 12 * y, 2),
                **{k: round(v, 2) for k, v in balances.items()},
            }
        )

    low_key = f"{tiers[0]:.2f}%"
    low_final = balances[low_key]
    summary = []
    for fee in tiers:
        key = f"{fee:.2f}%"
        val = balances[key]
        lost = max(0.0, low_final - val)
        pct_of_gain_lost = lost / max(1.0, low_final - total_contributed)
        final_vals[key] = round(val, 2)
        summary.append(
            {
                "fee_pct": fee,
                "label": key,
                "final_value": round(val, 2),
                "total_contributed": round(total_contributed, 2),
                "dollars_lost_vs_low_fee": round(lost, 2),
                "pct_of_net_gain_eroded": round(pct_of_gain_lost, 4),
            }
        )

    return {
        "gross_annual_return_pct": gross_annual_return_pct,
        "horizon_years": years,
        "total_contributed": round(total_contributed, 2),
        "summary": summary,
        "trajectory": series_by_year,
        "caveat": "Uses a constant illustrative gross return to isolate pure fee mathematics; real market returns fluctuate significantly year to year.",
    }


def simulate_panic_selling(
    risky_returns: pd.Series,
    cash_returns: pd.Series,
    initial_amount: float = 10000.0,
    monthly_contribution: float = 250.0,
    panic_drawdown_pct: float = 20.0,
    reentry_wait_months: int = 6,
) -> Dict[str, Any]:
    """
    Replay verified historical daily market returns (2007–2026) comparing:
      1. Disciplined Stay-Invested + Monthly Contribution (DCA)
      2. Panic-Selling Behavior: sells risky asset into cash (SHY) whenever
         drawdown breaches -`panic_drawdown_pct`%, sits in cash for `reentry_wait_months`
         (~21 trading days/month), then re-enters the market.
    """
    df = pd.concat([risky_returns.rename("risky"), cash_returns.rename("cash")], axis=1).dropna()
    r_risk = df["risky"].to_numpy(dtype=float)
    r_cash = df["cash"].to_numpy(dtype=float)
    dates = df.index
    n = len(dates)

    threshold = -abs(panic_drawdown_pct) / 100.0
    wait_days = max(21, int(reentry_wait_months * 21))

    # Track market peak for triggering panic
    mkt_index = np.cumprod(1.0 + r_risk)
    mkt_dd = mkt_index / np.maximum.accumulate(mkt_index) - 1.0

    val_stay = float(initial_amount)
    val_panic = float(initial_amount)
    in_cash_countdown = 0
    panic_exits = 0
    exit_dates: List[str] = []

    stay_curve = np.zeros(n, dtype=float)
    panic_curve = np.zeros(n, dtype=float)
    total_contrib = float(initial_amount)

    for t in range(n):
        contrib = monthly_contribution if (t > 0 and t % 21 == 0) else 0.0
        total_contrib += contrib

        # Stay invested
        val_stay = val_stay * (1.0 + r_risk[t]) + contrib

        # Panic seller logic (strictly causal: uses yesterday's observed drawdown to trade today)
        if t > 0 and in_cash_countdown == 0 and mkt_dd[t - 1] <= threshold:
            in_cash_countdown = wait_days
            panic_exits += 1
            exit_dates.append(dates[t].strftime("%Y-%m-%d"))

        if in_cash_countdown > 0:
            val_panic = val_panic * (1.0 + r_cash[t]) + contrib
            in_cash_countdown -= 1
        else:
            val_panic = val_panic * (1.0 + r_risk[t]) + contrib

        stay_curve[t] = val_stay
        panic_curve[t] = val_panic

    stride = max(1, n // 180)
    trajectory = [
        {
            "date": dates[i].strftime("%Y-%m-%d"),
            "stay_invested": round(float(stay_curve[i]), 2),
            "panic_seller": round(float(panic_curve[i]), 2),
            "market_drawdown_pct": round(float(mkt_dd[i] * 100.0), 2),
        }
        for i in range(0, n, stride)
    ]

    wealth_gap = float(stay_curve[-1] - panic_curve[-1])
    return {
        "start_date": dates[0].strftime("%Y-%m-%d"),
        "end_date": dates[-1].strftime("%Y-%m-%d"),
        "total_contributed": round(total_contrib, 2),
        "stay_invested_final": round(float(stay_curve[-1]), 2),
        "panic_seller_final": round(float(panic_curve[-1]), 2),
        "behavioral_cost_dollars": round(wealth_gap, 2),
        "behavioral_cost_pct": round(wealth_gap / max(1.0, float(stay_curve[-1])), 4),
        "panic_exit_count": panic_exits,
        "panic_exit_dates": exit_dates[:10],
        "trajectory": trajectory,
        "honest_nuance": (
            "Panic-exiting can occasionally reduce short-term pain during prolonged bear markets (like late 2008), "
            "but waiting months to 'feel safe' historically misses the sharpest recovery rallies — creating a severe "
            "long-term compounding penalty in this historical replay. Past recoveries do not guarantee future rebounds."
        ),
    }
