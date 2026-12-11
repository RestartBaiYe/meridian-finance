> **Educational Demonstration Notice:** Meridian is an educational and research workbench built for *AI in Finance: Investing & Financial Decisions*. It does **not** promise or imply guaranteed returns, does **not** connect to brokerage accounts, does **not** store personal financial information (PII), and does **not** provide personalized investment, tax, or legal advice.

---

## Inspiration

Online finance is saturated with "AI trading bots" and smooth backtest charts promising effortless wealth while hiding **look-ahead bias, survivorship bias, trading costs, and statistical noise**. Meanwhile, the institutional tools actually designed to separate genuine risk control from data-mining illusions — **Deflated Sharpe Ratios (DSR)**, **Combinatorial Symmetric Cross-Validation (PBO)**, **Split Conformal Prediction**, and **Fama-French HAC factor regressions** — remain inaccessible to students and everyday people trying to make smarter financial decisions.

We built **Meridian** to close that gap: an open-source, zero-API-key, fully reproducible AI finance workbench that tests ideas across **portfolios, market regimes, risk shocks, and personal financial access** — and treats **empirical evidence and exact failure modes as first-class outputs**.

---

## Intended Users & Problem Statement

- **Students & First-Time Investors (`Beginner` mode):** Need jargon-free explanations of why emergency cash buffers, high-APR debt paydown, low fund fees, and drawdown discipline matter more than chasing hot stock picks — plus a practical tool to spot fraudulent or overfitted "AI finance" pitches.
- **Self-Directed Learners (`Investor` mode):** Need fair, net-of-cost comparisons between adaptive strategies and simple low-cost baselines (`Classic 60/40`, `1/N Equal Weight`) across crashes *and* bull markets.
- **Quantitative Researchers & Educators (`Quant` mode):** Need auditable, zero-look-ahead walk-forward engines with cryptographic dataset checksums, multiple-testing corrections, and factor attribution.

---

## What It Does

Meridian unites **six interactive workspaces** in a single, responsive Light/Dark web application launched with one command (`python run.py`):

1. **Executive Brief (`Overview`):** Displays SHA-256 dataset verification, automated Zero-Look-Ahead prefix-invariance proof status, live 20-year KPIs, and an unavoidable side-by-side **"Where Evidence Supports AI vs. Where Simple Baselines Win"** panel.
2. **Walk-Forward Strategy Arena (`Portfolios`):** Compares **6 transparent long-only strategies** across **3 selectable datasets** with configurable date range, rebalance cadence (`weekly/monthly/quarterly`), transaction cost + slippage (`bps`), and execution lag (`T+1 / T+2`), plus **1-click export of a reproducible Markdown Research Dossier**.
3. **Causal Regime Intelligence & Macro Stress Lab (`Markets & Risk`):** Visualizes expanding-window HMM regime probabilities, 63-day stock-bond correlation flips (exposing the 2022 inflation shock), **Regime-Conditional 9×9 Correlation Heatmaps**, a **6-Episode Historical Crisis Scorecard**, and an interactive **Macro Shock Stress Simulator**.
4. **Statistical Rigor & Anti-Overfitting Audit Lab (`Evidence & Limits`):** Computes **DSR**, **Stationary Block-Bootstrap 95% CIs**, **Fama-French 5-Factor Newey-West HAC regressions**, **0–100 bps Cost-Sensitivity Sweeps**, **CSCV Probability of Backtest Overfitting (924 splits)**, and a live **Zero-Alpha Synthetic Overfitting Trap** where judges generate pure-noise markets and watch naive optimization collapse out-of-sample.
5. **Financial Access Studio (`Personal Decisions` — Zero PII):** Ephemeral educational simulators for **High-APR Debt Paydown vs. Uncertain Investing** (P10/P50/P90 block-bootstrap fan charts), **30-Year Compound Fee-Drag**, and a real **2007–2026 Behavioral Panic-Selling Replay**.
6. **Financial Claim & Hype Auditor (`Risk Literacy`):** Screens marketing pitches and backtest headlines against 20-year empirical asset-class bounds and SEC/FTC red-flag markers, outputting a 0–100 Risk Score and 5 verification questions.

---

## Data Sources & Verification

All datasets are public or synthetic, bundled offline in `data/processed/`, and verified cryptographically via `data/processed/dataset_manifest.json` (SHA-256):

| Universe | Source | Exact Date Range | Size & Role |
| :--- | :--- | :--- | :--- |
| **Multi-Asset Public ETFs** | Yahoo Finance v8 historical dividend- & split-adjusted close (`SPY, QQQ, EFA, IEF, TLT, GLD, VNQ, DBC, SHY`) | `2006-03-01` → `2026-12-10` | 5,229 trading days (primary benchmark) |
| **Time-Varying Risk-Free Rate** | Kenneth R. French Data Library (`RF`) bridged on trailing months with Yahoo `^IRX` (13-Week U.S. T-Bill) | `2006-03-01` → `2026-12-10` | Exact daily excess-return benchmark |
| **CRSP 10-Industry & FF5 Factors** | Kenneth R. French Data Library, Tuck School of Business at Dartmouth | `2006-03-01` → `2026-10-30` | 5,201 days (**survivorship-bias-free** equity check + factor attribution) |
| **Synthetic Zero-Alpha Market** | Deterministic 3-regime Student-t Markov generator (`backend/meridian/data/synthetic.py`) | 3,024–3,780 synthetic days | Known ground-truth null for overfitting audits |

---

## How We Built It (AI, ML & Quantitative Architecture)

### 1. Strictly Causal Expanding-Window Gaussian HMM (Zero Look-Ahead)
Standard HMM libraries expose `predict_proba(X)`, which runs **Forward-Backward smoothing** \\(P(S_t \mid X_{1:T})\\) and silently leaks future data into past portfolio weights. Meridian implements a custom vectorized log-space Baum-Welch EM diagonal-Gaussian HMM refitted strictly on expanding past windows (`min_train_days=210`, `refit_interval=126`) over 6 causal market features (21d vol, vol ratio, 63d drawdown, exact \\(O(TN^2)\\) cumulative-sum average pairwise correlation, cross-sectional dispersion, and 63d stock-bond correlation), inferring daily posteriors strictly via the **causal Forward Filter**:

$$\alpha_t(j) = P(S_t = j \mid X_{1:t}) \propto p(x_t \mid S_t = j) \sum_{i=0}^{2} \alpha_{t-1}(i) A_{ij}$$

States are canonically ordered by composite stress into `Calm Expansion`, `Transitional / Inflationary`, and `Crisis / Stress`. In **Meridian HMM-HRP**, productive risk sleeves are separated from cash (`SHY`) during Calm Expansion, long-duration bonds are trimmed when stock-bond correlation turns positive (> 0.10), and exposure smoothly rotates into defensive reserves under Crisis probability with turnover damping (\\(\lambda = 0.45\\)).

### 2. Purged & Embargoed Ridge + Split Conformal Black-Litterman
To encode **epistemic humility**, our walk-forward Ridge forecaster enforces a strict **21-trading-day embargo** so target return labels never overlap decision date \\(t\\). Held-out chronological calibration residuals yield finite-sample **Split Conformal prediction intervals** (80% nominal coverage) whose annualized half-widths \\(h_i\\) directly parameterize the Black-Litterman view uncertainty matrix \\(\Omega_{ii} = 1.5\,(h_i / 1.28)^2\\):

$$\mu_{\text{BL}} = \left[(\tau\Sigma)^{-1} + \Omega^{-1}\right]^{-1}\left[(\tau\Sigma)^{-1}\mathbf{\Pi} + \Omega^{-1}\mathbf{Q}\right]$$

When AI forecasts are highly uncertain, \\(\Omega_{ii}\\) grows large and automatically shrinks views back toward the HRP-implied equilibrium prior \\(\mathbf{\Pi} = \delta \Sigma w_{\text{prior}}\\).

### 3. Anti-Overfitting & Statistical Validation Engine
- **Deflated Sharpe Ratio (DSR)** (Bailey & López de Prado, 2014): Adjusts observed Sharpe for skewness \\(\gamma_3\\), kurtosis \\(\gamma_4\\), sample size \\(T\\), and multiple trials \\(N\\):
  $$\text{DSR} = \Phi\!\left(\frac{\widehat{SR} - SR^*(N, T)}{\sqrt{\frac{1 - \gamma_3\widehat{SR} + \frac{\gamma_4 - 1}{4}\widehat{SR}^2}{T - 1}}}\right)$$
- **Combinatorial Symmetric Cross-Validation (CSCV / PBO)** (Bailey et al., 2015): Evaluates all \\(\binom{12}{6} = 924\\) symmetric train/test splits across strategy configurations to estimate \\(\text{PBO} = P(\lambda_c \le 0)\\).
- **Stationary Block Bootstrap** (Politis & Romano, 1994, \\(L = 21\\) days) for 95% CIs on Sharpe, CAGR, MaxDD, and paired excess Sharpe vs. `60/40`.
- **Fama-French 5-Factor OLS with Newey-West (1987) HAC standard errors** (`lag = 5`) for honest alpha vs. systematic beta attribution.

### 4. Grounded 3-Level AI Explainer & Full-Stack Delivery
A deterministic citation-grounded synthesis engine translates exact computed run outputs into `Beginner`, `Investor`, and `Quant` narratives offline with zero API keys (plus optional compliance-guarded BYOK LLM polish). FastAPI serves both `/api/*` and the compiled React 18 + TypeScript + Tailwind + Recharts SPA (`frontend/dist`) via a single `python run.py` command.

---

## Empirical Evaluation vs. Baselines

**Test Protocol:** `2007-06-01` → `2026-12-10` (4,914 trading days / 19.5 years), monthly rebalancing, **T+1 execution lag**, daily weight drift, **10 bps cost + 5 bps slippage (15 bps total)**, time-varying U.S. T-Bill risk-free rate.

### Primary Multi-Asset ETF Benchmark Results

| Strategy | Category | CAGR | Ann. Vol | Sharpe (95% Boot CI) | Max DD | 95% CVaR | DSR (N=6) | Turn/yr |
| :--- | :--- | ---: | ---: | :---: | ---: | ---: | ---: | ---: |
| **Equal Weight (1/N)** | Baseline | 6.78% | 10.38% | 0.54 `[0.11, 0.97]` | -32.29% | -1.58% | 85.7% | 34.8% |
| **Classic 60/40 (`SPY/IEF`)** | Baseline | **7.73%** | 11.11% | **0.59** `[0.19, 1.00]` | -32.46% | -1.68% | **90.3%** | **23.9%** |
| **Min-Variance (LW)** | Quant | 3.67% | 4.33% | 0.50 `[0.07, 1.00]` | **-13.01%** | **-0.62%** | 81.8% | 95.0% |
| **Static HRP** | Quant | 3.37% | 4.26% | 0.44 `[-0.01, 0.95]` | -13.66% | -0.62% | 74.0% | 94.7% |
| **Meridian HMM-HRP** | AI / ML | 5.34% | 6.69% | 0.58 `[0.16, 1.07]` | **-16.64%** | -0.98% | 89.7% | 143.1% |
| **Meridian Conformal BL** | AI / ML | 4.99% | 6.71% | 0.53 `[0.10, 1.04]` | -17.59% | -0.98% | 85.2% | 129.8% |

### Regime Honesty Map (Crisis Protection vs. Bull-Market Lag)

| Episode | Classic 60/40 | Meridian HMM-HRP | Conformal BL | Empirical Finding |
| :--- | :---: | :---: | :---: | :--- |
| **2008 Global Financial Crisis** | -32.2% (DD -32.5%) | **-1.4% (DD -11.4%)** | -2.3% | Causal HMM shifted into Treasuries & Gold |
| **2011 Euro Sovereign Debt** | -6.5% (DD -8.4%) | **+2.0% (DD -2.7%)** | **+3.0%** | Positive episode return during stress |
| **2018 Q4 Fed Tightening** | -10.1% (DD -10.6%) | **-2.9% (DD -4.0%)** | **-1.9%** | Volatility jump dampened equity risk |
| **2020 COVID Liquidity Crash** | -18.6% (DD -18.8%) | **-11.2% (DD -13.0%)** | **-8.2%** | Compressed severe sudden drawdown |
| **2022 Inflation & Dual Shock** | -20.7% (DD -20.7%) | **-15.4% (DD -16.1%)** | -16.1% | Positive stock-bond corr rule cut duration |
| **2023–2026 AI Expansion** | **+55.2% (DD -10.5%)** | +37.6% (DD -6.8%) | +35.7% | **60/40 won decisively** in concentrated bull run |

### Key Verification Highlights
- **Automated Zero Look-Ahead Proof (`tests/test_meridian_rigor.py`):** 6/6 unit tests pass, proving bit-for-bit prefix invariance (\\(\max|\Delta| < 10^{-10}\\)) for HMM posteriors, portfolio weights, and returns up to `2019-12-31` whether or not `2020–2026` data exists.
- **Conformal Calibration Accuracy:** Achieved **79.66% empirical out-of-sample coverage** against an **80.0% target** across **2,070** monthly forecasts (directional hit rate `52.95%`, confirming why return prediction requires strong uncertainty shrinkage).
- **Zero-Alpha Synthetic Overfitting Trap (`seed=7`, 36 momentum rules):** A naive in-sample winner (`Sharpe +0.77`) collapsed to **`-0.25` out-of-sample** — flagged immediately with **77.4% CSCV PBO** and **36.5% DSR**.

---

## Limitations, Failure Cases & What Users Should Verify

1. **Where Classic 60/40 Still Wins:** Over 2007–2026, `60/40` delivered higher raw CAGR (`7.73%` vs `5.34%`) with 6× lower turnover (`23.9%/yr` vs `143.1%/yr`). Paired 95% bootstrap excess Sharpe CI (`[-0.31, +0.33]`) includes zero, and Fama-French 5-Factor HAC alpha (`+1.91%/yr`, \\(t = 1.54, p = 0.12\\)) is **not statistically significant at the 5% level**.
2. **Transaction-Cost Breakeven (~12 bps):** Our friction sweep reveals that `Meridian HMM-HRP` edges out `60/40` on Sharpe at `0–10 bps` (`0.617 → 0.595` vs `0.593 → 0.590`), ties near `12–15 bps`, and **loses cleanly above 25 bps** (`0.561` vs `0.586`) because active regime rotation incurs higher turnover.
3. **Dependence on Safe-Haven Asset Classes:** On our survivorship-bias-free **Kenneth French CRSP 10-Industry** equity-only check (no bonds/gold/T-bills), `HMM-HRP` did **not** beat `1/N` on Sharpe (`0.52` vs `0.54`), though `Conformal BL` cut MaxDD from `-52.75%` to `-42.63%`.
4. **Causal Lag & Unmodeled Real-World Frictions:** Causal HMM reacts *after* stress starts and cannot foresee exogenous jumps; adjusted-close simulations omit capital-gains taxes, dividend withholding, and flash-crash liquidity gaps; the Macro Stress Simulator uses linear first-order factor betas.
5. **What Users Must Independently Verify:** Confirm personal foundations (3–6 months emergency savings, high-APR debt paydown), real brokerage fees and tax consequences, primary fund prospectuses, regulatory registration (FINRA BrokerCheck / SEC IAPD), and consult a licensed fiduciary advisor for personalized decisions.

---

## Challenges We Ran Into & What We Learned

- **The "Cash-Trap" in Multi-Asset Risk Parity:** Early benchmarks revealed that placing a low-volatility cash proxy (`SHY`, ~1.5% vol) inside pure inverse-variance/HRP caused cash to absorb ~50% weight even in calm bull markets (`3.37%` CAGR). Structurally separating productive risk sleeves in Calm Expansion from defensive cash rotation in Stress lifted CAGR to `5.34%` and Sharpe to `0.58` without curve-fitting.
- **Vectorizing Exact Causal Rolling Correlations & EM:** Naively looping Baum-Welch transitions and daily correlations took >60s. Rewriting pairwise correlation via \\(O(TN^2)\\) cumulative sums and vectorizing EM transitions cut full 20-year regime filtering dramatically while preserving bit-for-bit prefix invariance.
- **Honesty Beats Hype:** Discovering exact failure boundaries — like the ~12 bps cost breakeven and the 100%-equity CRSP limitation — taught us far more than tuning hyperparameters until an AI curve looked superficially invincible.

---

## Attributions

- **Public & Academic Data:** Yahoo Finance v8 historical adjusted closes (`SPY, QQQ, EFA, IEF, TLT, GLD, VNQ, DBC, SHY, ^IRX`, `2006-03-01`–`2026-12-10`); Kenneth R. French Data Library, Tuck School of Business at Dartmouth (Fama/French 5 Factors Daily & 10 Industry CRSP Portfolios, `2006-03-01`–`2026-10-30`).
- **Academic Methods:** Bailey & López de Prado (2014, DSR); Bailey et al. (2015, CSCV/PBO); López de Prado (2016, HRP; 2018, Purged/Embargoed CV); DeMiguel et al. (2009, 1/N); Ledoit & Wolf (2004); Black & Litterman (1992); Fama & French (2015); Newey & West (1987); Politis & Romano (1994); Lei et al. (2018, Split Conformal); Rabiner (1989, HMM).
- **Open-Source Stack:** Python 3.14, NumPy, SciPy, Pandas, scikit-learn, FastAPI, Uvicorn, Pydantic, Matplotlib; React 18, TypeScript 5.6, Vite 6, Tailwind CSS 3.4, Recharts 2.15, Lucide React. Full details in `docs/ATTRIBUTIONS.md`.

---

## What's Next

- Add after-tax lot accounting (short-term vs. long-term capital gains & tax-loss harvesting trade-offs) to quantify true taxable drag.
- Extend the causal regime model with optional public macroeconomic releases using strict ALFRED point-in-time vintage dates to prevent macroeconomic revision look-ahead bias.
- Expand classroom-ready financial literacy modules with exportable student lab worksheets.
