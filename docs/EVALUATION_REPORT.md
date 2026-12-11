# Meridian Empirical Evaluation Report

> **Reproducibility Statement:** Every table, metric, and figure in this report is deterministically produced by `python -m research.run_benchmarks` using SHA-256 verified datasets bundled in `data/processed/`. Educational research demonstration only — not investment advice.

---

## 1. Experimental Protocol & Baselines

| Parameter | Primary Benchmark (`etf_multi_asset`) | Secondary Validation (`kf_10_industry`) | Null-Hypothesis Trap (`synthetic_null`) |
| :--- | :--- | :--- | :--- |
| **Data Source** | Yahoo Finance v8 Adj. Close (9 ETFs) + Kenneth French `RF` / `^IRX` | Kenneth R. French CRSP 10-Industry Daily (Survivorship-Bias-Free) | Seeded 3-Regime Student-t Markov Generator (`seed=7`) |
| **Evaluation Window** | `2007-06-01` → `2026-12-10` (4,914 days / 19.5 yrs) | `2007-06-01` → `2026-10-30` (4,886 days / 19.4 yrs) | 11-yr synthetic split (IS vs OOS) |
| **Warmup History** | `2006-03-01` → `2007-05-31` (strictly causal) | `2006-03-01` → `2007-05-31` | 252 trading days |
| **Rebalancing & Lag** | Monthly (21d), **T+1 execution lag**, daily weight drift | Monthly (21d), **T+1 execution lag**, daily weight drift | Grid: 5d / 21d |
| **Friction Assumed** | **10 bps cost + 5 bps slippage = 15 bps** per traded dollar | **10 bps cost + 5 bps slippage = 15 bps** | 10 bps cost |
| **Reference Baselines** | Equal Weight (`1/N`) & Classic `60/40` (`SPY/IEF`) | Equal Weight (`1/N`) & Static `HRP` | Equal Weight (`1/N`) |

---

## 2. Primary Results: Multi-Asset Public ETF Universe (2007–2026)

| Strategy | CAGR | Ann. Vol | Sharpe | 95% Boot Sharpe CI | Paired ΔSR vs 60/40 (95% CI) | Max DD | 95% CVaR | DSR (N=6) | Turn/yr |
| :--- | ---: | ---: | ---: | :---: | :---: | ---: | ---: | ---: | ---: |
| **Equal Weight (1/N)** | 6.78% | 10.38% | 0.54 | `[0.11, 0.97]` | `[-0.22, +0.13]` | -32.29% | -1.58% | 85.7% | 34.8% |
| **Classic 60/40 (`SPY/IEF`)** | **7.73%** | 11.11% | **0.59** | `[0.19, 1.00]` | *Baseline* | -32.46% | -1.68% | **90.3%** | **23.9%** |
| **Min-Variance (LW)** | 3.67% | 4.33% | 0.50 | `[0.07, 1.00]` | `[-0.40, +0.27]` | **-13.01%** | **-0.62%** | 81.8% | 95.0% |
| **Static HRP** | 3.37% | 4.26% | 0.44 | `[-0.01, 0.95]` | `[-0.51, +0.26]` | -13.66% | -0.62% | 74.0% | 94.7% |
| **Meridian HMM-HRP** | 5.34% | 6.69% | 0.58 | `[0.16, 1.07]` | `[-0.31, +0.33]` | **-16.64%** | -0.98% | 89.7% | 143.1% |
| **Meridian Conformal BL** | 4.99% | 6.71% | 0.53 | `[0.10, 1.04]` | `[-0.39, +0.28]` | -17.59% | -0.98% | 85.2% | 129.8% |

![Walk-Forward Equity Curves and Drawdowns](../research/outputs/fig1_equity_and_drawdowns.png)

### Key Empirical Insights
1. **Clear Ablation Improvement Over Static HRP:** Pure `HRP` and `Min-Variance` allow low-volatility short-term Treasuries (`SHY`) to absorb excessive weight even during calm expansions (dragging CAGR to `3.37%` and Sharpe to `0.44`). Separating productive risk sleeves during `Calm Expansion` while rotating defensively only under causal HMM stress lifted **Meridian HMM-HRP** CAGR to **`5.34%`** (`+1.97%/yr`), Sharpe to **`0.58`** (`+0.14`), and DSR to **`89.7%`**.
2. **49% Maximum Drawdown Compression vs. 60/40:** Meridian HMM-HRP reduced worst peak-to-trough loss from **`-32.46%`** (60/40) to **`-16.64%`**, and compressed daily 95% tail loss (CVaR) from **`-1.68%`** to **`-0.98%`**.
3. **Honest Trade-Off — Classic 60/40 Still Leads in Raw Growth & Low Turnover:** Classic `60/40` produced higher raw CAGR (`7.73%` vs `5.34%`) with 6× lower turnover (`23.9%/yr` vs `143.1%/yr`), and paired bootstrap excess Sharpe CI (`[-0.31, +0.33]`) spans zero. Thus, Meridian's advantage is **risk-profile shaping and crash resilience**, not free-lunch return maximization.

---

## 3. Historical Crisis & Expansion Scorecard

| Episode | Window | Classic 60/40 | Meridian HMM-HRP | Meridian Conformal BL | Regime Behavior |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **2008 Global Financial Crisis** | `2007-10-09 → 2009-03-09` | -32.2% (DD -32.5%) | **-1.4% (DD -11.4%)** | -2.3% | Strong defensive rotation into Treasuries/Gold |
| **2011 Euro Sovereign Debt** | `2011-04-29 → 2011-10-03` | -6.5% (DD -8.4%) | **+2.0% (DD -2.7%)** | **+3.0%** | Positive episode return during equity stress |
| **2018 Q4 Fed Tightening** | `2018-09-20 → 2018-12-24` | -10.1% (DD -10.6%) | **-2.9% (DD -4.0%)** | **-1.9%** | Rapid volatility detection trimmed risk |
| **2020 COVID Liquidity Shock** | `2020-02-19 → 2020-03-23` | -18.6% (DD -18.8%) | **-11.2% (DD -13.0%)** | **-8.2%** | Significant crash attenuation despite suddenness |
| **2022 Inflation & Rate Surge** | `2022-01-03 → 2022-10-12` | -20.7% (DD -20.7%) | **-15.4% (DD -16.1%)** | -16.1% | Positive stock-bond corr rule cut long duration |
| **2023–2026 AI Expansion** | `2023-01-03 → 2026-12-10` | **+55.2% (DD -10.5%)** | +37.6% (DD -6.8%) | +35.7% | **Honest Counter-Example:** 60/40 outperformed by +17.6 pts |

![Regime Honesty Map](../research/outputs/fig2_regime_scorecard.png)

---

## 4. Factor Attribution (Fama-French 5-Factor Newey-West HAC, Lag=5)

| Strategy | Ann. Alpha | HAC t-stat | Mkt-RF β | R² | Attribution Interpretation |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Classic 60/40** | +0.83% | 1.31 | 0.54 | 92.6% | Driven overwhelmingly by equity market beta |
| **Equal Weight (1/N)** | +1.05% | 0.91 | 0.45 | 75.3% | Broad beta + real-asset diversification |
| **Meridian HMM-HRP** | +1.91% | 1.54 | **0.20** | 34.6% | 63% lower equity beta than 60/40; alpha not significant at p<0.05 |
| **Meridian Conformal BL** | +1.80% | 1.39 | **0.18** | 28.4% | Low market beta; uncertainty shrinkage stabilizes factor exposure |

---

## 5. Transaction-Cost Sensitivity & Execution-Lag Audit

| One-Way Friction | Classic 60/40 Sharpe | Meridian HMM-HRP Sharpe | Meridian Conformal BL Sharpe | Observation |
| :--- | ---: | ---: | ---: | :--- |
| **0 bps (Unrealistic)** | 0.593 | **0.617** | 0.562 | HMM-HRP leads before trading costs |
| **5 bps (Institutional ETF)** | 0.592 | **0.606** | 0.552 | HMM-HRP maintains modest Sharpe lead |
| **10 bps** | 0.590 | **0.595** | 0.542 | Approximate breakeven zone (~12 bps) |
| **25 bps** | **0.586** | 0.561 | 0.512 | Passive 60/40 pulls ahead due to 6× lower turnover |
| **50 bps** | **0.580** | 0.506 | 0.461 | Active rebalancing becomes a clear drag |
| **100 bps (Illiquid)** | **0.567** | 0.394 | 0.360 | High-friction environments strongly favor passive baselines |

![Transaction Cost Sensitivity Sweep](../research/outputs/fig3_cost_sensitivity.png)

---

## 6. Anti-Overfitting Audits: Split Conformal, CSCV PBO & Null-Hypothesis Trap

1. **Split Conformal Prediction Coverage:** Across **2,070 out-of-sample monthly asset forecasts** (purged with 21-day embargo), Meridian's 80% nominal prediction intervals achieved **79.66% empirical coverage** (directional hit rate `52.95%` — honestly demonstrating that return direction is barely above a coin flip, which is *why* uncertainty-scaled Black-Litterman shrinkage matters!).
2. **Real Hyperparameter Grid CSCV (`18` configurations × `924` symmetric splits):** Estimated **PBO = 35.6%** — transparently showing moderate configuration sensitivity that cautions against post-hoc parameter tuning.
3. **Zero-Alpha Synthetic Overfitting Trap (`36` naive momentum variants, `seed=7`):** Sweeping 36 momentum rules on a pure zero-alpha synthetic market discovered a naive in-sample winner (`Mom-126d Top-1 Reb-5d`) with **In-Sample Sharpe `+0.77`**, which collapsed to **`-0.25` out-of-sample** (`-1.02` collapse!). Meridian's CSCV flagged **PBO = 77.4%** and **DSR = 36.5%** (against expected max null Sharpe `0.92`).

![CSCV Overfitting Audit](../research/outputs/fig4_cscv_overfitting_audit.png)

---

## 7. Survivorship-Bias-Free Robustness Check (`Kenneth French CRSP 10-Industry`, 2007–2026)

To test whether ETF survivorship/selection bias explains results — and to probe model boundaries when defensive bonds/gold/cash are absent — we re-ran all strategies on the official Dartmouth CRSP 10-Industry equity universe:

| Strategy | CAGR | Ann. Vol | Sharpe | Max DD | DSR |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Equal Weight (1/N)** | **10.45%** | 19.08% | 0.54 | -52.75% | 85.5% |
| **Min-Variance (LW)** | 8.83% | **15.36%** | 0.53 | **-38.15%** | 84.8% |
| **Static HRP** | 9.40% | 17.34% | 0.52 | -48.10% | 83.5% |
| **Meridian HMM-HRP** | 9.52% | 17.64% | 0.52 | -48.49% | 83.5% |
| **Meridian Conformal BL** | 9.40% | 16.34% | **0.54** | -42.63% | **85.7%** |

**Critical Boundary Finding:** Inside a 100%-equity universe without uncorrelated defensive asset classes (`SHY`, `IEF`, `GLD`), `Meridian HMM-HRP` **does not outperform Equal Weight**, whereas `Conformal BL` and `Min-Variance` still reduce crash drawdowns by 10–14 percentage points. Regime-adaptive allocation requires genuinely diversifying defensive sleeves to deliver its full tail-risk benefit.
