<p align="center">
  <img src="brand/social-card.svg" alt="Meridian — Evidence-First AI Finance Workbench" width="100%" />
</p>

<h1 align="center">Meridian — Evidence-First AI Lab for Portfolio Decisions, Regime Risk &amp; Financial Access</h1>

<p align="center">
  <strong>Test investing &amp; personal finance ideas across portfolios, market regimes, risk shocks, and financial access — then inspect the statistical evidence, baseline comparisons, and exact failure modes before trusting any model.</strong>
</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-0D7A5F?style=flat-square" />
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%E2%80%933.14-1D4ED8?style=flat-square" />
  <img alt="React + TypeScript" src="https://img.shields.io/badge/Frontend-React_18_%2B_TypeScript-0F172A?style=flat-square" />
  <img alt="Zero Look-Ahead Verified" src="https://img.shields.io/badge/Look--Ahead_Bias-Prefix--Invariance_Verified-059669?style=flat-square" />
  <img alt="Educational Demo" src="https://img.shields.io/badge/Scope-Educational_Demo_%E2%80%A2_Not_Advice-B45309?style=flat-square" />
</p>

---

> **Educational Demonstration Notice:** Meridian is an educational and research workbench built for the *AI in Finance: Investing & Financial Decisions* hackathon. It does **not** promise or imply guaranteed returns, does **not** connect to brokerage accounts, does **not** store personal financial information (PII), and does **not** provide personalized investment, tax, or legal advice. Every simulation transparently reports uncertainty bounds, failure modes, and what users must independently verify.

---

## Why Meridian Exists

Retail investors, students, and self-directed learners face an information asymmetry: online "AI trading tools" routinely showcase cherry-picked bull-market backtests with zero transaction costs, hidden look-ahead leakage, survivorship bias, and overconfident LLM narratives — while institutional tools for quantifying uncertainty (`Deflated Sharpe Ratio`, `CSCV Probability of Backtest Overfitting`, `Split Conformal Prediction`, `Fama-French HAC attribution`) remain locked behind institutional research desks.

**Meridian** bridges both worlds in a single, zero-API-key, offline-reproducible web workbench:

1. **Portfolios (`Strategy Arena`)** — Walk-forward comparison of **6 transparent long-only strategies** (`1/N Equal Weight`, `Classic 60/40`, `Ledoit-Wolf Min-Variance`, `Hierarchical Risk Parity`, `Meridian Causal HMM-HRP`, and `Meridian Conformal Black-Litterman`) with T+1 execution lag, daily weight drift, proportional friction (`cost + slippage bps`), and time-varying U.S. Treasury Bill risk-free rates.
2. **Markets & Risk (`Regimes & Stress Lab`)** — Custom strictly causal **Expanding-Window Gaussian HMM** using **Forward Filtering only** (`P(S_t | X_{1:t})`, never Forward-Backward smoothing), regime-conditional cross-asset correlation heatmaps, a 6-episode historical crisis scorecard (`2008`, `2011`, `2018`, `2020`, `2022`, `2023–2026`), and an interactive **Macro Shock Stress Simulator**.
3. **Evidence & Limitations (`Statistical Rigor Lab`)** — First-principles implementations of **Deflated Sharpe Ratio (DSR)**, **Combinatorial Symmetric Cross-Validation (CSCV / PBO)**, **Stationary Block-Bootstrap 95% CIs**, **Fama-French 5-Factor Newey-West HAC regressions**, **Transaction-Cost Sensitivity Sweeps (0–100 bps)**, an interactive **Zero-Alpha Synthetic Overfitting Trap**, and **1-click downloadable Markdown Research Dossiers**.
4. **Financial Access & Risk Literacy (`Personal Decision Studio` + `Claim Auditor`)** — Plain-language 3-level explanations (`Beginner / Student`, `Investor`, `Quant`), an ephemeral **Foundations & High-APR Debt vs. Investing** bootstrap fan-chart simulator, a **Compound Fee-Drag Calculator**, a **2007–2026 Behavioral Panic-Selling Historical Replay**, and a **Financial Claim & Hype Red-Flag Auditor**.

---

## One-Command Quickstart (For Judges — Zero API Keys Required)

Meridian bundles its SHA-256 verified historical market datasets (`2006–2026`), prebuilt frontend static bundle (`frontend/dist`), and deterministic citation-grounded AI explainer so judges can run **every single feature locally in under 30 seconds** without registering for any external APIs.

```bash
# 1. Clone and enter the repository
git clone https://github.com/RestartBaiYe/meridian-finance.git
cd meridian-finance

# 2. Install lightweight Python dependencies (pure wheels, Python 3.10–3.14)
pip install -r requirements.txt

# 3. Launch the full web workbench + FastAPI quantitative backend
python run.py
```

Then open **`http://127.0.0.1:8000`** in your browser! *(Interactive OpenAPI docs at `http://127.0.0.1:8000/docs`.)*

### Verify Rigor & Reproduce All Paper Tables / Figures

```bash
# Run automated SHA-256 integrity + strict Zero-Look-Ahead Prefix-Invariance tests
python -m unittest discover -s tests -v

# Reproduce every benchmark table, JSON artifact, and 4 publication PNG figures
python -m research.run_benchmarks

# (Optional) Re-download fresh public market data from Yahoo Finance v8 & Dartmouth Kenneth French
python scripts/fetch_market_data.py

# (Optional) Run frontend in Vite hot-reload dev mode
cd frontend && npm install && npm run dev
```

*(Optional BYOK LLM Mode: Setting `MERIDIAN_LLM_API_KEY` enables optional OpenAI-compatible narrative polishing guarded by strict anti-advice compliance checks; leaving it unset uses Meridian's deterministic citation-grounded engine with zero external calls.)*

---

## System Architecture

```mermaid
flowchart LR
    subgraph Data["Verified Multi-Universe Data (SHA-256 Manifest)"]
        D1["9 Public Multi-Asset ETFs\n(2006–2026, 5,229 days)"]
        D2["Kenneth French CRSP\n10-Industry & FF5 Factors"]
        D3["Synthetic Zero-Alpha\n3-Regime Null Market"]
    end

    subgraph Engine["Strictly Causal Quant & ML Engine (Python)"]
        M1["Expanding-Window Causal HMM\n(Forward Filter Only, Zero Leakage)"]
        M2["Purged/Embargoed Ridge +\nSplit Conformal Calibration"]
        M3["6-Strategy Walk-Forward Engine\n(T+1 Lag, Drift, Cost+Slippage)"]
        M4["Statistical Audit Suite\n(DSR, CSCV/PBO, Bootstrap, FF5 HAC)"]
    end

    subgraph Access["Grounded AI & Financial Literacy Layer"]
        A1["3-Level Grounded Explainer\n(Beginner / Investor / Quant)"]
        A2["Personal Decision Studio\n(Debt vs Invest, Fees, Panic Replay)"]
        A3["Claim & Hype Red-Flag Auditor"]
    end

    subgraph UI["Editorial Precision Workstation (React + TypeScript)"]
        U1["FastAPI /api/* + SPA Server\n(One-Command Launch)"]
    end

    Data --> Engine --> Access --> UI
```

---

## Verified Empirical Benchmark Highlights (2007-06-01 → 2026-12-10)

All primary results below are strictly walk-forward, net of **10 bps transaction cost + 5 bps slippage (15 bps total per traded dollar)**, with **T+1 execution lag** and **time-varying U.S. Treasury Bill risk-free rate** (`4,914` trading days, `19.5` years).

### 1. Primary Multi-Asset ETF Universe (`SPY, QQQ, EFA, IEF, TLT, GLD, VNQ, DBC, SHY`)

| Strategy | Category | CAGR | Ann. Vol | Sharpe (95% Boot CI) | Max DD | 95% Daily CVaR | DSR (N=6) | Turn/yr |
| :--- | :--- | ---: | ---: | :---: | ---: | ---: | ---: | ---: |
| **Equal Weight (1/N)** | Baseline | 6.78% | 10.38% | 0.54 `[0.11, 0.97]` | -32.29% | -1.58% | 85.7% | 34.8% |
| **Classic 60/40 (`SPY/IEF`)** | Baseline | **7.73%** | 11.11% | **0.59** `[0.19, 1.00]` | -32.46% | -1.68% | **90.3%** | **23.9%** |
| **Min-Variance (Ledoit-Wolf)** | Quant | 3.67% | 4.33% | 0.50 `[0.07, 1.00]` | **-13.01%** | **-0.62%** | 81.8% | 95.0% |
| **Static HRP (López de Prado)** | Quant | 3.37% | 4.26% | 0.44 `[-0.01, 0.95]` | -13.66% | -0.62% | 74.0% | 94.7% |
| **Meridian Regime-HMM HRP** | AI / ML | 5.34% | 6.69% | 0.58 `[0.16, 1.07]` | **-16.64%** | -0.98% | 89.7% | 143.1% |
| **Meridian Conformal BL** | AI / ML | 4.99% | 6.71% | 0.53 `[0.10, 1.04]` | -17.59% | -0.98% | 85.2% | 129.8% |

### 2. Regime Honesty Scorecard — Where AI Helps vs. Where Simple Baselines Win

| Market Episode | 60/40 Return (MaxDD) | Meridian HMM-HRP (MaxDD) | Conformal BL Return | Honest Takeaway |
| :--- | :---: | :---: | :---: | :--- |
| **2008 Global Financial Crisis** | -32.2% (-32.5%) | **-1.4% (-11.4%)** | -2.3% | Causal HMM shifted into defensive Treasuries & Gold |
| **2011 Euro Debt & Downgrade** | -6.5% (-8.4%) | **+2.0% (-2.7%)** | +3.0% | Avoided equity contagion drawdown |
| **2018 Q4 Fed Tightening** | -10.1% (-10.6%) | **-2.9% (-4.0%)** | -1.9% | Volatility spike dampened equity risk |
| **2020 COVID Liquidity Shock** | -18.6% (-18.8%) | **-11.2% (-13.0%)** | **-8.2%** | Compressed peak crash loss significantly |
| **2022 Inflation & Dual Shock** | -20.7% (-20.7%) | **-15.4% (-16.1%)** | -16.1% | Positive stock-bond corr rule trimmed long bonds |
| **2023–2026 AI Bull Expansion** | **+55.2% (-10.5%)** | +37.6% (-6.8%) | +35.7% | **60/40 WON cleanly** — diversified defensive models lag concentrated bull runs |

### 3. Headline Rigor & Anti-Overfitting Findings
- **Zero Look-Ahead Proof:** Automated prefix-invariance tests (`tests/test_meridian_rigor.py`) confirm **< 10⁻¹⁰ max difference** in HMM probabilities, portfolio weights, and returns up to `2019-12-31` whether or not `2020–2026` data exists.
- **Split Conformal Uncertainty Calibration:** Achieved **79.66% empirical out-of-sample coverage** against the **80.0% nominal target** across **2,070 monthly asset forecasts** (purged with a 21-day embargo).
- **Transaction-Cost Breakeven Discovery:** Meridian HMM-HRP beats Classic 60/40 on Sharpe at **0–10 bps** (`0.617 → 0.595` vs `0.593 → 0.590`), ties around **12–15 bps**, and **loses cleanly above 25 bps** (`0.561` vs `0.586`) due to higher turnover (`143%/yr` vs `24%/yr`).
- **CSCV Overfitting Detection:** On our zero-alpha synthetic noise market (36 naive momentum variants, `seed=7`), the naive in-sample winner (`Sharpe +0.77`) collapsed to **`-0.25` out-of-sample**, flagged immediately by Meridian with **77.4% PBO** and **36.5% DSR**.
- **Survivorship-Bias-Free Stress Check (`Kenneth French CRSP 10-Industry`):** Inside a 100%-equity universe with no bond/gold safe havens, `Meridian Conformal BL` cut MaxDD from `-52.75%` to `-42.63%` (Sharpe `0.54` vs `0.54`), while `HMM-HRP` did **not** beat `1/N` on Sharpe (`0.52` vs `0.54`) — proving transparently that regime-risk allocation depends critically on cross-asset safe-haven availability.

<p align="center">
  <img src="research/outputs/fig1_equity_and_drawdowns.png" alt="Walk-Forward Equity Curves and Drawdowns" width="96%" />
</p>

---

## Honest Limitations & What Users Must Verify

Meridian treats limitations as first-class outputs rather than fine print. Full analysis is documented in [`docs/LIMITATIONS_AND_ETHICS.md`](docs/LIMITATIONS_AND_ETHICS.md):

1. **Statistical Uncertainty Over 20 Years:** The 95% stationary block-bootstrap confidence interval for paired excess Sharpe of `Meridian HMM-HRP` vs. `60/40` is **`[-0.31, +0.33]`** (spans zero), and Newey-West HAC Fama-French 5-Factor alpha (`+1.91%/yr`, `t = 1.54`, `p = 0.12`) is **not statistically significant at the 5% level**. Its empirical value is **tail-risk compression**, not guaranteed alpha.
2. **Causal Reaction Lag:** Because the Forward-Filtered HMM never peeks into the future, it can only react *after* volatility or correlation stress begins — never before sudden exogenous shocks.
3. **Unmodeled Taxes & Market Impact:** Adjusted-close prices assume frictionless pre-tax dividend reinvestment and omit short-term capital gains taxes (which disproportionately penalize higher-turnover strategies in taxable accounts).
4. **Universe Selection Caveat:** The 9-ETF universe uses major surviving liquid ETFs incepted by Feb 2006. We mitigate this via our second survivorship-bias-free Kenneth French CRSP 10-Industry benchmark, though non-U.S. and emerging-market structural shifts remain outside scope.

---

## Documentation & Brand Kit

- [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) — Mathematical specifications for Causal HMM, HRP, Ledoit-Wolf, Split Conformal Black-Litterman, DSR, CSCV/PBO, Newey-West FF5, and Stationary Block Bootstrap.
- [`docs/EVALUATION_REPORT.md`](docs/EVALUATION_REPORT.md) — Complete empirical evaluation report across all 3 universes, crisis episodes, cost sweeps, and factor regressions.
- [`docs/LIMITATIONS_AND_ETHICS.md`](docs/LIMITATIONS_AND_ETHICS.md) — Failure modes, ethical guardrails, uncertainty communication, and verification checklist.
- [`docs/ATTRIBUTIONS.md`](docs/ATTRIBUTIONS.md) — Full citations for datasets, academic papers, software libraries, and tool versions.
- [`docs/DEVPOST_SUBMISSION.md`](docs/DEVPOST_SUBMISSION.md) — Complete Devpost write-up & walkthrough narrative.
- [`brand/BRAND_GUIDELINES.md`](brand/BRAND_GUIDELINES.md) — Meridian visual brand system & SVG logo kit.

---

## License

Released under the [MIT License](LICENSE). Public market data and academic research datasets remain subject to their respective upstream terms (see [`docs/ATTRIBUTIONS.md`](docs/ATTRIBUTIONS.md)).
