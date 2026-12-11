# Limitations, Failure Modes, Uncertainty & Responsible Financial AI

Meridian is engineered around a simple conviction: **showing where a financial AI model fails is at least as important as showing where it works.** This document details concrete failure cases, statistical boundaries, potential harms, and what every user should independently verify.

---

## 1. Documented Empirical Failure Modes

### 1.1 Bull-Market & Concentration Lag (`2023–2026`)
Diversified, risk-budgeted strategies (`Meridian HMM-HRP`, `Conformal BL`, `Static HRP`) systematically allocate capital across international equities, fixed income, gold, commodities, and short-term Treasuries. During concentrated, single-region equity bull markets — such as the `2023–2026` U.S. mega-cap AI rally — classic `60/40` returned **`+55.2%`** while `Meridian HMM-HRP` returned **`+37.6%`** (`-17.6` percentage points lag). Investors expecting a crisis-protective model to also beat concentrated stock indices during euphoric expansions will experience behavioral frustration and risk abandoning the strategy at the wrong time.

### 1.2 Causal Detection Lag on Sudden Exogenous Shocks
Because Meridian's `CausalRegimeHMM` strictly avoids look-ahead smoothing and uses only historical observations $X_{1:t}$, it **cannot predict sudden exogenous shocks** (pandemics, flash crashes, unexpected central-bank emergency hikes, geopolitical wars) before volatility or correlation begins moving. During the ultra-fast February–March 2020 COVID crash, `HMM-HRP` still experienced a `-13.0%` drawdown before defensive rotation took full effect.

### 1.3 Sensitivity to Trading Friction & Unmodeled Taxes
Our transaction-cost sensitivity sweep proves a sharp boundary:
- At `0–10 bps` friction, `Meridian HMM-HRP` slightly outperforms `60/40` on Sharpe.
- Above **`25 bps`**, `60/40` clearly outperforms (`0.586` vs `0.561`) because `HMM-HRP` turns over **`143%/yr`** compared to `24%/yr` for `60/40`.
- **Tax Omission:** In taxable accounts, frequent monthly rebalancing generates realized short-term capital gains that are **not deducted** in our pre-tax adjusted-close simulation. High-turnover strategies can look dramatically worse after taxes than low-turnover buy-and-hold index funds.

### 1.4 Dependence on Cross-Asset Safe Havens (Equity-Only Failure Case)
On our survivorship-bias-free `Kenneth French CRSP 10-Industry` equity-only benchmark (which contains no Treasury bills, bonds, or gold), `Meridian HMM-HRP` did **not** beat `1/N` Equal Weight (`Sharpe 0.52` vs `0.54`, `MaxDD -48.5%` vs `-52.8%`). When all assets share high equity market beta, regime detection alone cannot create safety out of thin air.

### 1.5 Statistical Uncertainty Even Over ~20 Years
Financial return series have low signal-to-noise ratios and fat tails:
- The 95% stationary block-bootstrap confidence interval for paired excess Sharpe of `Meridian HMM-HRP` vs. `60/40` is **`[-0.31, +0.33]`** (includes zero).
- Fama-French 5-Factor Newey-West HAC alpha (`+1.91%/yr`, `t = 1.54`, `p = 0.12`) is **not statistically significant at the 5% threshold**.
- The real-universe hyperparameter grid exhibits a **35.6% CSCV Probability of Backtest Overfitting (PBO)**, reminding users that tweaking lookbacks or rebalance frequencies to chase past charts increases overfitting risk.

---

## 2. Data & Simulation Limitations

1. **ETF Universe-Selection / Ex-Post Liquidity Caveat:** Selecting 9 well-known liquid ETFs (`SPY`, `QQQ`, `EFA`, `IEF`, `TLT`, `GLD`, `VNQ`, `DBC`, `SHY`) that all survived from 2006 to 2026 introduces mild ex-post selection bias (mitigated — but not eliminated — by our secondary CRSP 10-Industry validation).
2. **Adjusted-Close Simplifications:** Dividend-adjusted closes assume immediate, fractional, pre-tax dividend reinvestment at exact close prices with zero withholding tax.
3. **Linear Factor Stress Approximation:** The interactive Macro Shock Simulator models first-order linear equity beta, modified duration, inflation beta, and correlation contagion. Real financial crises exhibit non-linear convexity, credit spreads freezing, and bid-ask spreads widening 10×–50× during panic.
4. **Claim Red-Flag Auditor Heuristic Bounds:** The Claim Auditor is an educational rule + empirical-anchor screener. Sophisticated scams can use conservative-sounding language to evade keyword heuristics, while legitimate institutional research memos may omit certain phrases and trigger cautionary flags. It must never be treated as a definitive fraud-clearance certificate.

---

## 3. Potential Harms & Ethical Safeguards Built Into Meridian

| Potential Harm | Concrete Safeguard Implemented in Meridian |
| :--- | :--- |
| **Misinterpreting backtests as personalized financial advice** | Persistent top compliance banner, explicit disclaimer in every UI view and exported Markdown dossier, and automated post-generation compliance guardrails blocking guaranteed-return or buy/sell phrasing. |
| **Overconfidence from smooth backtest curves** | Mandatory baseline comparisons (`60/40`, `1/N`), visible 95% bootstrap confidence bands, Deflated Sharpe Ratio, PBO overfitting probabilities, and a dedicated "Where Simple Baselines Win" panel on the landing screen. |
| **Privacy / sensitive financial data exposure** | Zero user accounts, zero database storage of personal budgets, zero brokerage OAuth/API integrations. Personal Financial Studio inputs exist strictly ephemerally during the browser session. |
| **Misled beginners investing before securing essentials** | Foundations-First Financial Studio explicitly models emergency-fund runway and proves mathematically why high-APR debt paydown dominates uncertain market exposure. |

---

## 4. What Every User Must Independently Verify Before Acting

1. **Personal Financial Foundations:** Verify your own emergency cash buffer (typically 3–6 months of essentials), high-interest debt obligations, insurance, and cash-flow horizon before exposing capital to market volatility.
2. **Account & Tax Realities:** Check actual ETF expense ratios, brokerage commissions, bid-ask spreads, currency conversion costs, and local short-term vs. long-term tax rules.
3. **Primary Source Data:** Verify any market statistic, fund prospectus, or historical performance figure directly from official fund providers, SEC EDGAR filings, or academic databases.
4. **Regulatory Registration:** Before trusting any human advisor, fund, or platform with real money, verify registration independently via **FINRA BrokerCheck**, **SEC IAPD**, or your country's securities regulator.
5. **Professional Fiduciary Guidance:** Consult a qualified, licensed, fiduciary financial advisor or tax professional for personalized decisions tailored to your circumstances.
