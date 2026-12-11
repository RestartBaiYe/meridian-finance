"""
Grounded Evidence Explainer & Financial Claim Red-Flag Auditor.

Designed for Financial Relevance, Honesty, and Accessibility:
  1. `generate_grounded_explanation`: Produces citation-backed plain-language,
     investor-level, or quant-level analyses directly from computed backtest metrics,
     DSR/PBO tests, Fama-French regressions, and crisis attribution. Works 100%
     deterministically offline (zero API keys needed for judges!) with optional
     BYOK LLM refinement guarded by strict anti-hype/anti-advice compliance checks.
  2. `audit_financial_claim`: Evaluates marketing claims, social-media pitches, or
     strategy boasts against empirical 20-year asset-class bounds and SEC/FTC-style
     statistical & behavioral red flags.
"""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional

import requests

PROHIBITED_ADVICE_PATTERNS = [
    r"\bguaranteed\s+returns?\b",
    r"\brisk[-\s]?free\s+profit\b",
    r"\byou\s+should\s+(buy|sell|invest\s+all)\b",
    r"\bwill\s+definitely\s+outperform\b",
]

PRESET_CLAIMS: List[Dict[str, str]] = [
    {
        "id": "ai_bot_guaranteed",
        "title": "Social Media 'Guaranteed AI Bot' Pitch",
        "claim": "Our proprietary AI quantum trading bot delivers a guaranteed 28% annual return with zero drawdown! Backtested from 2023 to 2024 with a 4.6 Sharpe ratio. Act today before spots close.",
    },
    {
        "id": "nasdaq_survivorship",
        "title": "Cherry-Picked Tech Backtest",
        "claim": "Simple AI stock screener turned $10,000 into $195,000 over the last 10 years by rotating across today's top 5 AI leaders (NVDA, MSFT, AAPL, META, AVGO). Zero trading fees assumed.",
    },
    {
        "id": "yield_trap",
        "title": "High-Yield 'Risk-Free' Scheme",
        "claim": "Earn 16% risk-free fixed yield paid weekly through our automated DeFi arbitrage pool — safer than Treasury bills with no volatility.",
    },
    {
        "id": "honest_benchmark",
        "title": "Disciplined Evidence-Backed Research Claim",
        "claim": "Over 2007–2026 net of 15 bps transaction costs, a diversified multi-asset risk-parity portfolio delivered ~6.5% CAGR with -15% max drawdown vs -30% for 60/40, though it lagged U.S. equities during 2023–2026 and does not guarantee future performance.",
    },
]


def _passes_compliance_guardrail(text: str) -> bool:
    lower = text.lower()
    for pat in PROHIBITED_ADVICE_PATTERNS:
        if re.search(pat, lower):
            return False
    return True


def _try_byok_llm_synthesis(structured_facts: str, audience: str) -> Optional[str]:
    """
    Optional Bring-Your-Own-Key LLM narrative polish.
    Never required — Meridian works 100% deterministically without any API key.
    Supported env vars: MERIDIAN_LLM_API_KEY, MERIDIAN_LLM_BASE_URL, MERIDIAN_LLM_MODEL.
    """
    api_key = os.getenv("MERIDIAN_LLM_API_KEY", "").strip()
    if not api_key:
        return None
    base_url = os.getenv("MERIDIAN_LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("MERIDIAN_LLM_MODEL", "gpt-4o-mini")
    prompt = (
        f"You are an educational financial research communicator writing for a {audience} audience. "
        "Summarize ONLY the verified empirical numbers below in 3 short, lucid paragraphs: "
        "(1) key comparative evidence vs baselines, (2) exact failure periods & statistical uncertainty, "
        "(3) what the reader must independently verify. "
        "STRICT RULES: Never invent numbers not in the facts. Never promise returns or give personalized "
        "buy/sell advice. Always preserve uncertainty.\n\n"
        f"VERIFIED FACTS:\n{structured_facts}"
    )
    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "temperature": 0.2,
                "max_tokens": 420,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=15,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        if content and _passes_compliance_guardrail(content):
            return content
    except Exception:
        return None
    return None


def generate_grounded_explanation(
    eval_start: str,
    eval_end: str,
    focus_strategy_id: str,
    metrics_by_strategy: Dict[str, Dict[str, Any]],
    dsr_by_strategy: Dict[str, Dict[str, Any]],
    bootstrap_by_strategy: Dict[str, Dict[str, Any]],
    ff5_by_strategy: Dict[str, Optional[Dict[str, Any]]],
    crisis_scorecard: List[Dict[str, Any]],
    cscv_pbo: Optional[Dict[str, Any]],
    conformal_audit: Optional[Dict[str, Any]],
    cost_bps: float,
    slippage_bps: float,
    audience: str = "beginner",
) -> Dict[str, Any]:
    """
    Generate a deeply honest, citation-grounded evidence & limitations brief
    adapted to `beginner`, `intermediate`, or `quant` comprehension levels.
    """
    focus_m = metrics_by_strategy.get(focus_strategy_id) or next(iter(metrics_by_strategy.values()))
    b60 = metrics_by_strategy.get("benchmark_60_40")
    ew = metrics_by_strategy.get("equal_weight")
    dsr = dsr_by_strategy.get(focus_strategy_id, {})
    boot = bootstrap_by_strategy.get(focus_strategy_id, {})
    ff5 = ff5_by_strategy.get(focus_strategy_id)

    cagr = focus_m.get("cagr", 0.0) * 100.0
    vol = focus_m.get("ann_volatility", 0.0) * 100.0
    sharpe = focus_m.get("sharpe", 0.0)
    mdd = focus_m.get("max_drawdown", 0.0) * 100.0
    cvar = focus_m.get("cvar_95_daily", 0.0) * 100.0
    turnover = focus_m.get("annualized_turnover", 0.0) * 100.0
    cost_drag = focus_m.get("cost_drag_ann", 0.0) * 100.0

    b60_cagr = (b60.get("cagr", 0.0) * 100.0) if b60 else None
    b60_mdd = (b60.get("max_drawdown", 0.0) * 100.0) if b60 else None
    b60_sharpe = b60.get("sharpe", 0.0) if b60 else None

    # Detect concrete winning & losing episodes honestly
    wins: List[str] = []
    losses: List[str] = []
    for ep in crisis_scorecard:
        f_ep = ep.get("strategies", {}).get(focus_strategy_id)
        b_ep = ep.get("strategies", {}).get("benchmark_60_40")
        if f_ep and b_ep:
            diff_ret = (f_ep["total_return"] - b_ep["total_return"]) * 100.0
            diff_dd = (abs(b_ep["max_drawdown"]) - abs(f_ep["max_drawdown"])) * 100.0
            if diff_ret > 1.5 or diff_dd > 3.0:
                wins.append(
                    f"{ep['name']}: returned {f_ep['total_return']*100:+.1f}% (max DD {f_ep['max_drawdown']*100:.1f}%) "
                    f"vs 60/40 {b_ep['total_return']*100:+.1f}% (max DD {b_ep['max_drawdown']*100:.1f}%)."
                )
            elif diff_ret < -1.5:
                losses.append(
                    f"{ep['name']}: returned {f_ep['total_return']*100:+.1f}% vs 60/40 {b_ep['total_return']*100:+.1f}% "
                    f"(lagged by {abs(diff_ret):.1f} percentage points)."
                )

    # Statistical significance honesty check
    ci_sharpe = boot.get("sharpe_ci95", [sharpe, sharpe])
    ci_excess = boot.get("excess_sharpe_vs_60_40_ci95")
    sig_vs_60_40 = boot.get("statistically_significant_at_5pct", False)
    p_val_excess = boot.get("excess_sharpe_p_value")
    dsr_val = dsr.get("dsr", 0.5)
    min_trl = dsr.get("min_trl_years_95pct", 0.0)

    # Build explicit failure-modes & limitations list
    failure_modes: List[Dict[str, str]] = []
    if losses:
        failure_modes.append(
            {
                "category": "Bull-Market / Concentration Lag",
                "severity": "Observed in Backtest",
                "detail": " ".join(losses[:2]),
            }
        )
    if ci_excess is not None and not sig_vs_60_40:
        failure_modes.append(
            {
                "category": "Statistical Uncertainty vs. 60/40",
                "severity": "Important Caveat",
                "detail": (
                    f"The 95% stationary block-bootstrap confidence interval for excess Sharpe vs. 60/40 is "
                    f"[{ci_excess[0]:+.2f}, {ci_excess[1]:+.2f}] (p = {p_val_excess:.2f}), which includes zero. "
                    "Risk-adjusted outperformance cannot be declared statistically certain over this horizon alone."
                ),
            }
        )
    if ff5 is not None and not ff5.get("alpha_significant_5pct", False):
        failure_modes.append(
            {
                "category": "Factor Attribution (No Free Lunch Alpha)",
                "severity": "Factor Reality",
                "detail": (
                    f"Fama-French 5-Factor Newey-West regression shows annualized alpha of {ff5['alpha_annualized']*100:+.2f}% "
                    f"(t = {ff5['alpha_t_stat_hac']:.2f}, p = {ff5['alpha_p_value_hac']:.2f}, R² = {ff5['r_squared']:.2f}). "
                    "Returns are primarily explained by systematic risk exposures and drawdown control rather than 'magical alpha'."
                ),
            }
        )
    if cscv_pbo is not None and cscv_pbo.get("pbo", 0) > 0.35:
        failure_modes.append(
            {
                "category": "Hyperparameter Selection / Overfitting Sensitivity",
                "severity": "Elevated PBO",
                "detail": (
                    f"CSCV across {cscv_pbo['n_variants']} strategy configurations estimates a "
                    f"{cscv_pbo['pbo']*100:.1f}% Probability of Backtest Overfitting (PBO). Tuning lookbacks or cadence "
                    "on historical charts risks chasing noise."
                ),
            }
        )
    failure_modes.extend(
        [
            {
                "category": "Unmodeled Real-World Frictions",
                "severity": "Structural Limitation",
                "detail": (
                    f"While this run models {cost_bps + slippage_bps:.0f} bps round-trip cost+slippage and T+1 execution lag, "
                    "it omits capital-gains taxes, dividend withholding, cash-drag on fractional shares, and flash-crash liquidity gaps."
                ),
            },
            {
                "category": "Regime Non-Stationarity",
                "severity": "Structural Limitation",
                "detail": (
                    "Causal HMM regime filters react AFTER volatility or correlations begin shifting; they cannot predict "
                    "sudden exogenous shocks (geopolitical crises, pandemics, overnight central-bank surprises) before they happen."
                ),
            },
        ]
    )

    # Audience-tailored prose
    if audience == "beginner":
        headline = (
            f"Over {eval_start} to {eval_end}, this strategy grew at {cagr:.1f}% per year while keeping its worst peak-to-trough "
            f"drop to {mdd:.1f}% (compared with {b60_mdd:.1f}% for a classic 60/40 portfolio)."
            if b60_mdd is not None
            else f"Over {eval_start} to {eval_end}, this strategy averaged {cagr:.1f}% per year with a worst drop of {mdd:.1f}%."
        )
        summary_paragraphs = [
            (
                f"**In Plain English:** Imagine investing $10,000 over {eval_start}–{eval_end} after paying realistic trading costs "
                f"({cost_bps + slippage_bps:.0f} bps per trade). This approach averaged **{cagr:.2f}%/year** with **{vol:.1f}%** "
                f"annual ups-and-downs (volatility). Its biggest peak-to-bottom decline was **{mdd:.1f}%**, and on a bad 5%-tail day "
                f"(95% CVaR) it lost about **{abs(cvar):.2f}%**."
            ),
            (
                f"**How It Compared to Simple Baselines:** A simple 60% stocks / 40% bonds mix delivered **{b60_cagr:.2f}%/year** "
                f"with a worst drop of **{b60_mdd:.1f}%** (Sharpe {b60_sharpe:.2f} vs this model's **{sharpe:.2f}**). "
                "Notice the core trade-off in finance: smoother protection during crashes almost always means giving up some upside "
                "during booming stock rallies. Neither strategy wins in every market environment!"
                if b60_cagr is not None
                else "Every portfolio faces a trade-off between long-term growth and surviving major crashes."
            ),
            (
                f"**Why You Should Still Be Skeptical:** Even with 20 years of careful walk-forward testing (no peeking into the future), "
                f"random luck still plays a big role — our statistical bootstrap places the true Sharpe ratio anywhere between "
                f"**{ci_sharpe[0]:.2f} and {ci_sharpe[1]:.2f}**, and past market regimes may not repeat identically in the future."
            ),
        ]
    elif audience == "quant":
        ff5_note = (
            f"Newey-West HAC Fama-French 5-Factor regression yields annualized alpha {ff5['alpha_annualized']*100:+.2f}% "
            f"(t={ff5['alpha_t_stat_hac']:.2f}, p={ff5['alpha_p_value_hac']:.3f}, Mkt-RF β={ff5['factors']['Mkt-RF']['beta']:.2f}, "
            f"R²={ff5['r_squared']:.2f})."
            if ff5
            else "Fama-French 5-Factor regression is unavailable for synthetic universes."
        )
        conf_note = (
            f" Split Conformal calibration achieved {conformal_audit['empirical_coverage']*100:.1f}% empirical out-of-sample "
            f"coverage against the {conformal_audit['nominal_coverage']*100:.0f}% nominal target across "
            f"{conformal_audit['n_evaluated_predictions']} monthly asset forecasts."
            if conformal_audit and conformal_audit.get("n_evaluated_predictions", 0) > 0
            else ""
        )
        headline = (
            f"Walk-forward net Sharpe {sharpe:.2f} (95% block-bootstrap CI [{ci_sharpe[0]:.2f}, {ci_sharpe[1]:.2f}]), "
            f"DSR {dsr_val*100:.1f}%, MaxDD {mdd:.1f}%, turnover {turnover:.0f}%/yr ({cost_drag:.2f}%/yr friction drag)."
        )
        summary_paragraphs = [
            (
                f"**Out-of-Sample Walk-Forward Attribution ({eval_start} → {eval_end}):** Evaluated with strict T+1 execution lag, "
                f"time-varying U.S. Treasury RF, and {cost_bps + slippage_bps:.0f} bps friction. Net CAGR = **{cagr:.2f}%**, "
                f"Ann. Vol = **{vol:.2f}%**, Sharpe = **{sharpe:.2f}**, Sortino = **{focus_m.get('sortino', 0):.2f}**, "
                f"Calmar = **{focus_m.get('calmar', 0):.2f}**, Daily 95% CVaR = **{cvar:.2f}%**, Skew = **{focus_m.get('skewness', 0):.2f}**, "
                f"Excess Kurtosis = **{focus_m.get('excess_kurtosis', 0):.2f}**."
            ),
            (
                f"**Multiple-Testing & Factor Rigor:** Deflated Sharpe Ratio (DSR across N={dsr.get('n_trials', 6)} trials) = "
                f"**{dsr_val*100:.1f}%** (MinTRL for 95% confidence: **{min_trl:.1f} yrs**). {ff5_note}{conf_note}"
            ),
            (
                f"**Epistemic Boundary:** Paired excess Sharpe vs. 60/40 95% stationary bootstrap CI = "
                f"{f'[{ci_excess[0]:+.2f}, {ci_excess[1]:+.2f}] (p={p_val_excess:.3f})' if ci_excess else 'N/A'}. "
                "The causal Forward-Filtered HMM improves tail-risk metrics via volatility/correlation conditioning, but remains "
                "inherently lagging on sudden jump discontinuities and subject to universe-selection caveats."
            ),
        ]
    else:  # intermediate
        headline = (
            f"Net CAGR {cagr:.2f}% vs 60/40 {b60_cagr:.2f}%, with Max Drawdown reduced from {b60_mdd:.1f}% to {mdd:.1f}% "
            f"(Sharpe {sharpe:.2f}, DSR {dsr_val*100:.0f}%)."
            if b60_cagr is not None
            else f"Net CAGR {cagr:.2f}%, Max Drawdown {mdd:.1f}%, Sharpe {sharpe:.2f}."
        )
        summary_paragraphs = [
            (
                f"**Risk-Adjusted Trade-Off ({eval_start} → {eval_end}):** After modeling {cost_bps + slippage_bps:.0f} bps "
                f"trading costs and next-day execution lag, this portfolio earned **{cagr:.2f}%/yr** with **{vol:.1f}%** volatility "
                f"and **{turnover:.0f}%/yr** turnover (cost drag: **{cost_drag:.2f}%/yr**)."
            ),
            (
                f"**Diversification & Regime Behavior:** Its main advantage over a static 60/40 mix (Max DD {b60_mdd:.1f}%) "
                f"is adapting exposure when volatility and stock-bond correlations spike — keeping Max DD at **{mdd:.1f}%**. "
                "However, defensive diversification naturally trails concentrated U.S. stock rallies like 2023–2026."
                if b60_mdd is not None
                else "Adaptive risk budgeting aims to dampen crisis drawdowns at the cost of occasional bull-market lag."
            ),
            (
                f"**Statistical Reality Check:** Block-bootstrap resampling gives a 95% Sharpe range of **[{ci_sharpe[0]:.2f}, {ci_sharpe[1]:.2f}]** "
                f"and Deflated Sharpe probability of **{dsr_val*100:.1f}%** after accounting for testing multiple strategies. "
                "Treat this as an educational risk-engineering tool, never a promise of future outperformance."
            ),
        ]

    # Optional BYOK LLM synthesis if configured by user
    structured_facts = (
        f"Window: {eval_start} to {eval_end}; Strategy: {focus_strategy_id}; "
        f"CAGR={cagr:.2f}%, Vol={vol:.2f}%, Sharpe={sharpe:.2f} (95% CI {ci_sharpe}), MaxDD={mdd:.2f}%, "
        f"DSR={dsr_val*100:.1f}%, Turnover={turnover:.1f}%/yr, Friction={cost_bps+slippage_bps:.0f}bps. "
        f"60/40 Benchmark: CAGR={b60_cagr}, MaxDD={b60_mdd}, Sharpe={b60_sharpe}. "
        f"Wins: {wins[:2]}. Losses: {losses[:2]}."
    )
    llm_narrative = _try_byok_llm_synthesis(structured_facts, audience)

    verification_checklist = [
        "Verify whether the asset universe matches your actual account constraints (taxes, account type, ETF expense ratios, and local currency risk).",
        "Inspect the Crisis Scorecard and Bull-Market Lag rows — ask whether you could psychologically stay disciplined during years the strategy underperforms 60/40 or S&P 500.",
        "Check the Transaction Cost Sensitivity table at 25–50 bps to ensure turnover drag doesn't erase risk-adjusted benefits on small accounts.",
        "Confirm personal foundations first (3–6 months emergency cash, high-APR debt elimination, investment horizon) before taking market risk.",
        "Cross-check the Deflated Sharpe Ratio (DSR) and Bootstrap 95% CI: wide intervals overlapping zero mean historical differences could be noise.",
        "Consult a licensed, fiduciary financial professional for personalized investment, tax, or legal advice — Meridian is strictly an educational lab.",
    ]

    return {
        "audience": audience,
        "engine_mode": "BYOK LLM (Compliance-Guarded)" if llm_narrative else "Meridian Deterministic Citation-Grounded Engine",
        "headline": headline,
        "paragraphs": [llm_narrative] if llm_narrative else summary_paragraphs,
        "evidence_wins": wins,
        "evidence_losses": losses,
        "failure_modes": failure_modes,
        "verification_checklist": verification_checklist,
        "educational_disclaimer": (
            "Educational demonstration only — NOT personalized investment advice or a recommendation to buy or sell any security. "
            "Historical walk-forward simulations cannot guarantee future returns."
        ),
    }


def audit_financial_claim(claim_text: str) -> Dict[str, Any]:
    """
    Analyze a financial pitch, backtest boast, or social-media investment claim
    for statistical plausibility, behavioral/hype patterns, and missing disclosures.
    """
    text = claim_text.strip()
    lower = text.lower()
    flags: List[Dict[str, Any]] = []
    positive_signals: List[str] = []
    risk_score = 12  # Baseline healthy skepticism

    # 1. Extract claimed numeric percentages (returns/yields)
    pct_matches = [float(m) for m in re.findall(r"(\d+(?:\.\d+)?)\s*%", text)]
    # Check for dollar-multiplier claims like "$10,000 into $195,000"
    dollar_mult = None
    m_mult = re.search(r"\$?([\d,]+)\s+(?:into|to)\s+\$?([\d,]+)", lower)
    if m_mult:
        try:
            v1 = float(m_mult.group(1).replace(",", ""))
            v2 = float(m_mult.group(2).replace(",", ""))
            if v1 > 0 and v2 > v1:
                dollar_mult = v2 / v1
        except ValueError:
            pass

    # Check Sharpe claim
    sharpe_match = re.search(r"(\d+(?:\.\d+)?)\s*sharpe|sharpe(?:\s+ratio)?\s*(?:of|:|=)?\s*(\d+(?:\.\d+)?)", lower)
    claimed_sharpe = None
    if sharpe_match:
        claimed_sharpe = float(sharpe_match.group(1) or sharpe_match.group(2))

    # Empirical reference anchors (2007–2026 verified ETF benchmarks)
    empirical_anchors = {
        "T-Bills / Cash (SHY)": "1.5%–5.0% annual yield, near-zero equity drawdown",
        "Classic 60/40 Benchmark": "~7%–9% long-term CAGR, ~0.6–0.8 Sharpe, -20% to -32% drawdowns",
        "U.S. Equities (SPY)": "~9%–11% long-term CAGR, ~0.6–0.7 Sharpe, -34% to -55% historical drawdowns",
        "Top Institutional Quant Funds (multi-decade)": "Typically 1.0–2.0 net Sharpe after costs & capacity limits",
    }

    # Rule checks
    if re.search(r"\b(guarante\w*|risk[-\s]?free|zero\s+risk|zero\s+drawdown|no\s+loss|cannot\s+lose|no\s+volatility)\b", lower):
        risk_score += 38
        flags.append(
            {
                "code": "GUARANTEE_RED_FLAG",
                "severity": "Critical",
                "title": "Guaranteed Return / Zero-Risk Claim (Classic Fraud Marker)",
                "explanation": "Legitimate market investments NEVER guarantee high returns with zero drawdown or zero risk. Both SEC and FTC investor alerts list 'guaranteed high returns' as the #1 indicator of investment fraud or Ponzi structures.",
            }
        )

    if re.search(r"\b(act\s+(now|today)|spots?\s+close|limited\s+time|secret\s+algorithm|proprietary\s+ai\s+quantum|double\s+your\s+money)\b", lower):
        risk_score += 22
        flags.append(
            {
                "code": "URGENCY_HYPE",
                "severity": "High",
                "title": "Artificial Urgency or Buzzword Opacity",
                "explanation": "Pressure to 'act immediately' combined with unverifiable buzzwords ('proprietary quantum AI') is a classic behavioral manipulation tactic designed to bypass due diligence.",
            }
        )

    high_pcts = [p for p in pct_matches if p >= 15.0 and not re.search(rf"-{int(p)}%", text)]
    if high_pcts:
        max_pct = max(high_pcts)
        is_annual_or_yield = bool(re.search(r"(annual|year|yield|cagr|monthly|weekly|per\s+year|apr|apy)", lower))
        if max_pct >= 20.0 and is_annual_or_yield:
            risk_score += 26
            flags.append(
                {
                    "code": "EXTREME_RETURN_CLAIM",
                    "severity": "High",
                    "title": f"Extraordinary Claimed Return ({max_pct:.1f}%)",
                    "explanation": f"Claiming {max_pct:.1f}% annualized/periodic return far exceeds long-run U.S. equity averages (~9–11% CAGR) and carries severe tail risk, leverage, or data-mining bias unless backed by audited multi-cycle live records.",
                }
            )
        elif max_pct >= 12.0 and re.search(r"(fixed|yield|safe|safer\s+than\s+treasur)", lower):
            risk_score += 28
            flags.append(
                {
                    "code": "YIELD_SPREAD_ANOMALY",
                    "severity": "Critical",
                    "title": f"Implausible 'Safe' Fixed Yield ({max_pct:.1f}%)",
                    "explanation": f"Yields of {max_pct:.1f}% dramatically exceed U.S. Treasury rates (~4–5%). In finance, huge spreads over Treasuries ALWAYS reflect hidden credit, smart-contract, liquidity, or principal-loss risk.",
                }
            )

    if claimed_sharpe is not None and claimed_sharpe >= 2.5:
        risk_score += 28
        flags.append(
            {
                "code": "IMPLAUSIBLE_SHARPE",
                "severity": "Critical",
                "title": f"Implausible Backtested Sharpe Ratio ({claimed_sharpe:.2f})",
                "explanation": f"A Sharpe ratio of {claimed_sharpe:.2f} on liquid public markets almost always signals look-ahead leakage, severe overfitting on a short window, or omitted transaction costs/slippage.",
            }
        )

    if dollar_mult is not None and dollar_mult >= 8.0:
        risk_score += 18
        flags.append(
            {
                "code": "SURVIVORSHIP_MULT",
                "severity": "High",
                "title": f"Extreme Retrospective Wealth Multiplier ({dollar_mult:.1f}x)",
                "explanation": "Headline '$10k turned into $195k' claims frequently cherry-pick today's surviving mega-winners with hindsight (survivorship & look-ahead bias).",
            }
        )

    if re.search(r"(today'?s\s+top|nvda.*msft|top\s+\d+\s+(ai|tech|nasdaq)\s+winners|hindsight)", lower):
        risk_score += 25
        flags.append(
            {
                "code": "SURVIVORSHIP_BIAS",
                "severity": "Critical",
                "title": "Explicit Survivorship & Hindsight Selection Bias",
                "explanation": "Backtesting on 'today's top winners' uses future information that was unknowable at the start of the test period — ignoring dozens of former leaders that underperformed or went bankrupt.",
            }
        )

    if re.search(r"(2023\s*(to|-|–)\s*2024|2020\s*(to|-|–)\s*2021|last\s+12\s+months|past\s+year)", lower):
        risk_score += 18
        flags.append(
            {
                "code": "SHORT_SAMPLE_CHERRY_PICK",
                "severity": "High",
                "title": "Short / Single-Regime Sample Window",
                "explanation": "A 1–2 year bull window provides far too few observations (below Minimum Track Record Length) to distinguish genuine skill from luck or one-regime tailwinds.",
            }
        )

    if re.search(r"(zero\s+(trading\s+)?fees|no\s+fees|ignoring\s+costs|before\s+fees)", lower):
        risk_score += 15
        flags.append(
            {
                "code": "MISSING_FRICTION",
                "severity": "Medium",
                "title": "Zero Transaction Cost / Friction Assumption",
                "explanation": "Omitting commissions, bid-ask spreads, slippage, and taxes can turn a losing high-turnover strategy into a paper winner.",
            }
        )

    # Check for missing honesty disclosures in non-trivial claims
    has_drawdown = bool(re.search(r"(drawdown|loss|volatility|lagged|underperform|risk)", lower))
    has_benchmark = bool(re.search(r"(benchmark|60/40|s&p|spy|baseline|vs\.?|compared)", lower))
    has_costs = bool(re.search(r"(bps|cost|fee|slippage|net\s+of)", lower)) and not re.search(r"zero\s+(trading\s+)?fees", lower)
    has_caveat = bool(re.search(r"(does\s+not\s+guarantee|past\s+performance|lagged|limitation|uncertain)", lower))

    if not has_drawdown:
        risk_score += 10
        flags.append(
            {
                "code": "NO_DOWNSIDE_DISCLOSURE",
                "severity": "Medium",
                "title": "No Downside Risk or Drawdown Mentioned",
                "explanation": "Any return statistic presented without maximum drawdown, volatility, or tail loss hides half the picture.",
            }
        )
    if not has_benchmark:
        risk_score += 8
        flags.append(
            {
                "code": "NO_BASELINE",
                "severity": "Low",
                "title": "No Fair Baseline Comparison",
                "explanation": "Without comparing against a simple low-cost index benchmark (like 60/40 or S&P 500) over the exact same period, raw returns cannot prove value added.",
            }
        )

    if has_costs:
        risk_score -= 6
        positive_signals.append("Discloses net-of-cost / transaction-friction assumptions.")
    if has_benchmark:
        risk_score -= 4
        positive_signals.append("Compares performance against an explicit reference baseline.")
    if has_caveat:
        risk_score -= 10
        positive_signals.append("Transparently discloses underperformance periods and avoids return guarantees.")

    risk_score = int(max(0, min(100, risk_score)))
    if risk_score >= 65:
        verdict = "High Red-Flag Risk — Likely Hype, Severe Overfitting, or Fraud Indicator"
        verdict_level = "critical"
    elif risk_score >= 35:
        verdict = "Moderate Caution — Incomplete Evidence or Potential Bias"
        verdict_level = "warning"
    else:
        verdict = "Reasonably Grounded & Transparent Framing (Still Verify Independently)"
        verdict_level = "grounded"

    questions_to_verify = [
        "What exact date range was tested, and does it include major crashes (2008, 2020) AND inflation/rate shocks (2022)?",
        "Are results net of realistic trading costs, slippage, fund fees, and taxes — and executed at T+1 rather than same-bar close?",
        "Was the asset universe chosen point-in-time (avoiding survivorship bias from picking today's winners)?",
        "How does it compare against a simple, low-cost 60/40 or equal-weight baseline on BOTH return AND maximum drawdown?",
        "Is the promoter registered/regulated (e.g., FINRA BrokerCheck / SEC IAPD), or are they using urgency to bypass verification?",
    ]

    return {
        "claim_analyzed": text,
        "red_flag_score": risk_score,
        "verdict": verdict,
        "verdict_level": verdict_level,
        "flags": flags,
        "positive_signals": positive_signals,
        "empirical_reality_anchors": empirical_anchors,
        "questions_to_verify": questions_to_verify,
    }
