# Meridian Mathematical & Algorithmic Methodology

This document specifies the exact mathematical formulations implemented in `backend/meridian/` so every number in Meridian can be audited and reproduced independently.

---

## 1. Strictly Causal Expanding-Window Gaussian HMM (`backend/meridian/ml/regime_hmm.py`)

### 1.1 Eliminating Subtle HMM Look-Ahead Leakage
Standard Hidden Markov Model libraries expose `predict_proba(X)`, which runs the **Forward-Backward smoothing algorithm** computing $\gamma_t(k) = P(S_t = k \mid X_{1:T})$ conditioned on the *entire* sequence including future observations $X_{t+1:T}$. Using smoothed posteriors in a portfolio backtest injects severe look-ahead leakage.

Meridian enforces strict causality at three layers:
1. **Causal Feature Vector $x_t \in \mathbb{R}^6$** (computed exclusively from returns $r_{\tau}, \tau \le t$):
   - `vol_21d`: Trailing 21-day annualized volatility of the equal-weight basket.
   - `vol_ratio`: Volatility acceleration ratio $\sigma_{21,t} / \sigma_{126,t}$.
   - `drawdown_63d`: Trailing 63-day peak-to-trough drawdown of the equal-weight basket.
   - `avg_corr_63d`: Exact 63-day rolling average off-diagonal pairwise correlation across all $N$ assets (computed in $O(T N^2)$ via cumulative sums).
   - `cs_dispersion_21d`: Trailing 21-day mean cross-sectional return dispersion across assets.
   - `eq_bond_corr_63d`: Trailing 63-day correlation between equities (`SPY`) and intermediate Treasuries (`IEF`) when present (detecting inflationary positive stock-bond correlation shocks like 2022), falling back to causal downside semivolatility ratio on equity-only universes.
2. **Expanding-Window EM Refits (`min_train_days=210`, `refit_interval=126`):**
   At each refit index $\tau$, features are standardized strictly using mean and standard deviation over $[t_{\text{warmup}}, \tau]$. A 3-state diagonal-covariance Gaussian HMM $(\pi, A, \{\mu_k, \Sigma_k\}_{k=0}^2)$ is fitted via log-space Baum-Welch EM with sticky Dirichlet transition regularization ($+3.0$ diagonal, $+0.2$ off-diagonal) to prevent degenerate state collapse. Latent states are deterministically sorted by a fixed composite stress projection so state identities remain invariant across refits:
   - **State 0:** `Calm Expansion`
   - **State 1:** `Transitional / Inflationary`
   - **State 2:** `Crisis / Stress`
3. **Single-Step Causal Forward Filtering:**
   On every day $t$, posterior regime probabilities are computed strictly via the Forward recursion:
   $$\alpha_t(j) = P(S_t = j \mid X_{1:t}) \propto p(x_t \mid S_t = j) \sum_{i=0}^{2} \alpha_{t-1}(i) A_{ij}$$
   Never using $x_{t+1:T}$.

Automated unit test `test_02_strict_prefix_invariance_causal_hmm` verifies mathematically that truncating returns at `2018-12-31` produces identical posteriors ($\max |\Delta| < 10^{-10}$) to running on the full `2006–2026` series.

---

## 2. Purged & Embargoed Walk-Forward Ridge + Split Conformal Prediction (`backend/meridian/ml/conformal.py`)

To forecast next-month ($H = 21$ trading days) excess returns $y_{s,i} = \prod_{\tau=s+1}^{s+H}(1+r_{\tau,i}) - \prod_{\tau=s+1}^{s+H}(1+r_{f,\tau})$ without overlapping-label leakage:
1. **Strict Horizon Embargo:** At decision date $t$, only non-overlapping historical windows whose target periods completed on or before $t$ ($s + H \le t$) enter training or calibration.
2. **Chronological Split Conformal Calibration:** Completed samples are split chronologically into Train (first 70%) and Calibration (last 30%). An L2-regularized Ridge model ($\lambda = 25$) is fit strictly on standardized Train features (63d/126d risk-adjusted momentum, 21d short-term reversal, vol ratio, cross-sectional momentum rank, and causal HMM regime posteriors).
3. **Finite-Sample Conformal Quantile:** On held-out Calibration residuals $R_j = |y_j - \hat{y}_j|$, we compute the exact finite-sample quantile at level $\lceil (n_{\text{cal}} + 1)(1 - \alpha) \rceil / n_{\text{cal}}$ ($\alpha = 0.20 \implies 80\%$ nominal coverage) and scale locally by trailing asset volatility relative to universe median volatility.
4. **Epistemic Humility in Black-Litterman:** The resulting annualized conformal half-width $h_i$ sets the Black-Litterman view uncertainty diagonal:
   $$\Omega_{ii} = 1.5 \cdot \left(\frac{h_i}{1.28}\right)^2$$
   Wider prediction uncertainty automatically increases $\Omega_{ii}$ and shrinks uncertain ML return views $\mathbf{Q}$ back toward the HRP-implied equilibrium prior $\mathbf{\Pi} = \delta \Sigma w_{\text{prior}}$:
   $$\mu_{\text{BL}} = \left[(\tau \Sigma)^{-1} + \Omega^{-1}\right]^{-1}\left[(\tau \Sigma)^{-1}\mathbf{\Pi} + \Omega^{-1}\mathbf{Q}\right]$$

---

## 3. Portfolio Allocation & Execution Realism (`backend/meridian/quant/`)

- **Covariance Estimation:** Annualized Ledoit-Wolf shrinkage covariance (`sklearn.covariance.LedoitWolf`) with positive-definite eigenvalue floor ($10^{-6}$).
- **Hierarchical Risk Parity (López de Prado, 2016):** Correlation distance $d_{ij} = \sqrt{(1 - \rho_{ij})/2}$, Ward hierarchical clustering (`scipy.cluster.hierarchy.linkage`), quasi-diagonalization leaf ordering, and recursive bisection inverse-variance weighting.
- **Meridian Regime-HMM HRP:** Separates productive multi-asset sleeves from cash reserves (`SHY`) during `Calm Expansion` (preventing ultra-low-vol T-bills from starving risk deployment), penalizes long-duration bonds (`TLT`, `IEF`) during `Transitional / Inflationary` states when 63-day stock-bond correlation exceeds `+0.10` while tilting toward real hedges (`GLD`, `DBC`), and rotates smoothly into defensive inverse-vol + cash reserves during `Crisis / Stress`, blended continuously via causal HMM posteriors with turnover damping ($\lambda = 0.45$).
- **Realistic Backtest Simulation:**
  - Decision made after close on day $t$ executes at $t + \text{lag}$ (default **T+1**).
  - Weights drift daily with realized asset returns between rebalances.
  - Proportional two-way turnover friction is deducted directly from NAV:
    $$r_{t}^{\text{net}} = (1 - c \cdot \text{TO}_t)(1 + w_t^\top r_t) - 1, \quad \text{TO}_t = \sum_{i=1}^N |w_{t,i}^{\text{target}} - w_{t,i}^{\text{pre}}|$$
  - Excess returns subtract historical daily U.S. Treasury Bill yields (`Kenneth French RF` bridged with Yahoo `^IRX`).

---

## 4. Statistical Rigor & Anti-Overfitting Estimators (`backend/meridian/stats/evidence.py`)

### 4.1 Deflated Sharpe Ratio (Bailey & López de Prado, 2014)
Accounts for non-normal skewness $\gamma_3$, Pearson kurtosis $\gamma_4$, sample length $T$, and multiple-testing selection across $N$ trials:
$$\widehat{\sigma}(\widehat{SR}) = \sqrt{\frac{1 - \gamma_3 \widehat{SR} + \frac{\gamma_4 - 1}{4}\widehat{SR}^2}{T - 1}}, \qquad SR^* = \frac{1}{\sqrt{T}}\left[(1 - \gamma_{\text{EM}})\Phi^{-1}\!\left(1 - \frac{1}{N}\right) + \gamma_{\text{EM}}\Phi^{-1}\!\left(1 - \frac{1}{Ne}\right)\right]$$
$$\text{DSR} = \Phi\!\left(\frac{\widehat{SR} - SR^*}{\widehat{\sigma}(\widehat{SR})}\right)$$

### 4.2 Combinatorial Symmetric Cross-Validation & PBO (Bailey et al., 2015)
Given a $T \times M$ excess-return matrix across $M$ strategy hyperparameter variants partitioned into $S = 12$ chronological blocks, we evaluate all $\binom{12}{6} = 924$ symmetric in-sample/out-of-sample combinations. For each split $c$, let $m_c^* = \arg\max_m SR_{\text{IS}}(m)$ and let $\bar{\omega}_c \in (0, 1)$ denote its relative rank in the complementary out-of-sample blocks. The rank logit is $\lambda_c = \ln\left(\frac{\bar{\omega}_c}{1 - \bar{\omega}_c}\right)$, and the Probability of Backtest Overfitting is:
$$\text{PBO} = P(\lambda_c \le 0) = \frac{1}{924}\sum_{c=1}^{924} \mathbf{1}\{\lambda_c \le 0\}$$

### 4.3 Stationary Block Bootstrap (Politis & Romano, 1994)
Preserves volatility clustering and serial dependence using random geometric block lengths (expected length $L = 21$ trading days, seeded deterministic resamples) to estimate 95% confidence bands for Sharpe, CAGR, Max Drawdown, and paired excess Sharpe vs. `60/40`.

### 4.4 Fama-French 5-Factor Regression with Newey-West (1987) HAC Errors
Regresses daily excess strategy returns $R_{p,t} - R_{f,t}$ on `[1, Mkt-RF, SMB, HML, RMW, CMA]` via OLS with Bartlett-kernel Newey-West HAC covariance (`max_lag = 5`) to report robust annualized alpha, $t$-statistics, $p$-values, and systematic factor loadings.
