# Devpost Submission Package — Meridian

> Ready-to-paste copy tailored directly to the **AI in Finance: Investing & Financial Decisions** Devpost submission form and judging rubric (`Technical Depth 25%`, `Rigor & Reproducibility 25%`, `Financial Relevance & Honesty 25%`, `Project Quality 25%`).

---

## Project Title
**Meridian — Evidence-First AI Lab for Portfolio Decisions, Regime Risk & Financial Access**

## Tagline (Short Pitch)
Test investing & personal finance ideas across portfolios, market regimes, risk shocks, and financial access — then inspect the statistical proof and exact failure modes before trusting any model.

---

## Inspiration
Online finance is flooded with "AI trading bots" and cherry-picked backtests promising effortless returns while hiding look-ahead bias, survivorship bias, trading costs, and statistical noise. Meanwhile, the real quantitative tools designed to separate genuine risk reduction from data-mining illusions — **Deflated Sharpe Ratios**, **Combinatorial Symmetric Cross-Validation (PBO)**, **Split Conformal Prediction**, and **Fama-French HAC factor attribution** — remain locked inside institutional research desks, far out of reach for students and everyday people making real financial decisions.

We built **Meridian** to bridge that divide: an open-source, offline-reproducible, zero-API-key educational workbench that treats **evidence and limitations as first-class software outputs**, not buried fine print.

---

## What It Does
Meridian unites **four interconnected modules** in one cohesive, light/dark editorial web workstation:

1. **Walk-Forward Strategy Arena (Portfolios):**
   Tests **6 long-only allocation engines** head-to-head (`Equal Weight 1/N`, `Classic 60/40`, `Ledoit-Wolf Min-Variance`, `Hierarchical Risk Parity`, `Meridian Causal HMM-HRP`, and `Meridian Conformal Black-Litterman`) with strict **T+1 execution lag**, daily weight drift, configurable cost + slippage (`bps`), and historical **time-varying U.S. Treasury Bill risk-free rates** across **3 universes**:
   - Verified 20.7-year **9-ETF Multi-Asset Snapshot** (`2006–2026`, `5,229` trading days)
   - Official Dartmouth **Kenneth French CRSP 10-Industry** survivorship-bias-free equity dataset (`2006–2026`)
   - **Controlled Synthetic Zero-Alpha Regime Market** (ground-truth null hypothesis)

2. **Causal Regime Intelligence & Macro Stress Lab (Markets & Risk):**
   Implements a custom **Expanding-Window Diagonal Gaussian HMM** using **strictly causal Forward Filtering** $P(S_t \mid X_{1:t})$ (eliminating the look-ahead smoothing leak present in naive `predict_proba()` calls!). Visualizes live regime posteriors, rolling stock-bond correlation flips (exposing the 2022 inflation shock), **Regime-Conditional 9×9 Correlation Heatmaps**, a **6-Episode Historical Crisis Scorecard**, and an interactive **Macro Stress-Shock Simulator**.

3. **Statistical Rigor & Anti-Overfitting Audit Lab (Evidence & Limitations):**
   Runs first-principles **Deflated Sharpe Ratio (DSR)**, **Stationary Block-Bootstrap 95% CIs**, **Fama-French 5-Factor Newey-West HAC regressions**, **Transaction-Cost Sensitivity Sweeps (`0–100 bps` + `T+2`)**, **CSCV Probability of Backtest Overfitting (`924` symmetric splits)**, an interactive **Zero-Alpha Overfitting Trap** where judges watch 36 naive momentum rules overfit pure noise while Meridian catches them red-handed, and **1-click downloadable Markdown Research Dossiers**.

4. **Financial Access Studio & Claim Red-Flag Auditor (Literacy & Consumer Protection):**
   - **Global 3-Level Grounded Explainer** (`Beginner / Student`, `Investor`, `Quant`) translating exact computed metrics and failure periods into clear language without external API keys (with optional compliance-guarded BYOK LLM support).
   - **Personal Decision Sandbox** (100% ephemeral, zero PII): High-APR Debt Paydown vs. Uncertain Investing (`P10/P50/P90` block-bootstrap fan chart), Compound Expense-Ratio Fee-Drag Calculator, and a real **2007–2026 Behavioral Panic-Selling Historical Replay**.
   - **Financial Claim & Backtest Hype Auditor**: Screens marketing pitches for guaranteed-return fraud markers, survivorship bias, implausible Sharpe ratios, and omitted frictions against 20-year empirical reality anchors.

---

## How We Built It
- **Quantitative & ML Core (Python 3.14, NumPy, SciPy, scikit-learn, Pandas):** Built custom vectorized log-space Baum-Welch EM + Causal Forward Filter HMM, exact cumulative-sum rolling pairwise correlation, purged/embargoed 21-day Ridge + Split Conformal calibration, Ledoit-Wolf shrinkage covariance, López de Prado HRP, Conformal-Bounded Black-Litterman, DSR, CSCV/PBO, Politis-Romano Stationary Bootstrap, and Newey-West HAC OLS.
- **Automated Zero-Look-Ahead Proof (`tests/test_meridian_rigor.py`):** 6 automated tests including **strict prefix-invariance proofs** asserting that truncating data at `2019-12-31` yields bit-for-bit identical HMM posteriors, weights, and returns (`< 1e-10`) across all 6 strategies compared to running through `2026-12-10`.
- **Single-Command Full-Stack Delivery (FastAPI + React 18 + TypeScript + Tailwind + Recharts):** FastAPI serves both `/api/*` and the compiled Vite SPA (`frontend/dist`) so judges launch everything with `python run.py` and zero API keys.
- **Bespoke Visual Brand (`brand/`):** Original geometric SVG **Meridian** logo integrating a calibrated compass ring, architectural "M" trajectory, and translucent Split Conformal confidence arc.

---

## Empirical Evidence & Honest Limitations

Over **`2007-06-01` → `2026-12-10`** (`4,914` trading days, net of **15 bps** friction, **T+1 lag**):
- **Crisis & Tail-Risk Evidence:** `Meridian HMM-HRP` cut Max Drawdown nearly in half (**`-16.64%`** vs **`-32.46%`** for Classic `60/40`), cut daily 95% CVaR by 42% (`-0.98%` vs `-1.68%`), lifted CAGR/Sharpe cleanly over Static HRP (`5.34% / 0.58` vs `3.37% / 0.44`), and shielded capital during **2008 GFC** (`-1.4%` vs `-32.2%`), **2020 COVID** (`-11.2%` vs `-18.6%`), and **2022 Inflation** (`-15.4%` vs `-20.7%`).
- **Calibrated Conformal Uncertainty:** Split Conformal Prediction achieved **79.66% actual out-of-sample coverage** against an **80.0% nominal target** across **2,070** monthly asset forecasts.
- **Overfitting Trap Caught:** On our zero-alpha noise universe (`seed=7`), the naive 36-rule in-sample winner (`Sharpe +0.77`) collapsed to **`-0.25` out-of-sample**, flagged immediately with **77.4% CSCV PBO** and **36.5% DSR**.
- **Where Simple Baselines Win & Models Fail (Disclosed Openly):**
  - Classic `60/40` achieved higher raw CAGR (**`7.73%`** vs `5.34%`) with 6× lower turnover (`23.9%/yr` vs `143.1%/yr`), outperforming by `+17.6` points during the concentrated `2023–2026` AI bull run.
  - Paired 95% bootstrap CI for excess Sharpe vs. `60/40` is `[-0.31, +0.33]` (spans zero), and Fama-French 5-Factor HAC alpha (`+1.91%/yr`, `p = 0.12`) is not statistically significant at 5%.
  - **Transaction-Cost Breakeven:** `HMM-HRP` beats `60/40` on Sharpe at `0–10 bps`, ties around `12–15 bps`, and loses above `25 bps`.
  - **Equity-Only Boundary (`CRSP 10-Industry`):** Without uncorrelated bonds/gold/cash safe havens, `HMM-HRP` does not beat `1/N` on Sharpe (`0.52` vs `0.54`).
  - Taxes, dividend withholding, and acute liquidity gap slippage remain unmodeled; users must verify personal foundations, fees, taxes, and licensed regulatory status independently.

---

## Optional 3-Minute Live Walkthrough Script (If Recording a Video)
1. **0:00–0:35 (`Executive Brief`):** Show the Meridian logo, SHA-256 Verified & Zero Look-Ahead pills, and the side-by-side "Where Evidence Supports AI vs. Where Classic 60/40 Wins" honesty panel.
2. **0:35–1:15 (`Strategy Arena`):** Show the 20-year equity curve with shaded HMM crisis bands, adjust friction from 10 bps to 50 bps live, switch audience comprehension from `Beginner` → `Quant`, and click **Export Research Dossier (.md)**.
3. **1:15–1:55 (`Regimes & Stress`):** Switch the 9×9 Correlation Heatmap between `Calm` and `Crisis`, show the 2022 positive stock-bond correlation spike, and click **2022 Stagflation Shock** on the Macro Stress Simulator.
4. **1:55–2:30 (`Evidence & Limits`):** Point to the **79.7% Conformal Coverage**, Fama-French 5-Factor table, and click **Generate New Pure-Noise Market** on the Zero-Alpha Overfitting Trap to watch CSCV PBO catch fake alpha live.
5. **2:30–3:00 (`Financial Access` & `Claim Auditor`):** Show the High-APR Debt vs. Investing uncertainty cone and paste a "Guaranteed 28% AI Quantum Bot" claim into the Claim Auditor to show its 84/100 Red-Flag score and 5 verification questions.
