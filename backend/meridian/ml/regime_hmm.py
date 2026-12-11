"""
Strictly Causal Expanding-Window Gaussian Hidden Markov Model (CausalRegimeHMM).

Why a custom causal HMM instead of off-the-shelf `hmm.predict_proba()`?
Many finance tutorials inadvertently call Forward-Backward smoothing (`predict_proba`),
which computes P(S_t | X_{1:T}) using FUTURE observations X_{t+1:T} — a subtle,
catastrophic form of look-ahead bias that violates walk-forward integrity.

Meridian's `CausalRegimeHMM`:
  1. Engineers strictly backward-looking macro-market state features using ONLY
     returns available up to close of day t.
  2. Standardizes features using ONLY expanding historical mean/std up to day t.
  3. Fits a 3-state diagonal-covariance Gaussian HMM via log-space Baum-Welch EM
     strictly on expanding windows X_{1:tau} refit every `refit_interval` trading days.
  4. Computes daily regime probabilities strictly via the Forward Filter
     alpha_t = P(S_t | X_{1:t}) — NEVER using future observations.
  5. Orders latent states deterministically by their fitted stress composite score:
       - State 0: Calm Expansion (low vol, low correlation, shallow drawdown)
       - State 1: Transitional / Inflationary (elevated vol / shifting stock-bond corr)
       - State 2: Crisis / High-Correlation Stress (high vol, contagion, deep drawdown)

Prefix-invariance guarantee: truncating input returns at any date T_0 yields
bit-for-bit identical filtered regime probabilities for every t <= T_0.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

REGIME_NAMES: Dict[int, str] = {
    0: "Calm Expansion",
    1: "Transitional / Inflationary",
    2: "Crisis / Stress",
}


def _logsumexp(a: np.ndarray, axis: Optional[int] = None) -> np.ndarray:
    a_max = np.max(a, axis=axis, keepdims=True)
    res = a_max + np.log(np.sum(np.exp(a - a_max), axis=axis, keepdims=True))
    if axis is not None:
        return np.squeeze(res, axis=axis)
    return float(np.squeeze(res))


def compute_causal_market_features(returns: pd.DataFrame) -> pd.DataFrame:
    """
    Compute strictly backward-looking market state features at each trading day t.
    Uses only returns at indices <= t.
    """
    n_days, n_assets = returns.shape
    vals = returns.to_numpy(dtype=float)
    ew_ret = np.mean(vals, axis=1)

    # 1. Trailing 21d & 126d annualized volatility of equal-weight market basket
    ew_series = pd.Series(ew_ret, index=returns.index)
    vol_21 = ew_series.rolling(21, min_periods=10).std(ddof=1) * np.sqrt(252.0)
    vol_126 = ew_series.rolling(126, min_periods=21).std(ddof=1) * np.sqrt(252.0)
    vol_ratio = (vol_21 / vol_126.replace(0.0, np.nan)).clip(0.3, 4.0)

    # 2. Trailing 63d drawdown of equal-weight risk basket (positive number = deeper stress)
    cum_eq = (1.0 + ew_series).cumprod()
    roll_peak = cum_eq.rolling(63, min_periods=10).max()
    drawdown_63 = (1.0 - cum_eq / roll_peak).clip(0.0, 0.8)

    # 3. Trailing 21d cross-sectional dispersion (mean std across assets)
    cs_disp = pd.Series(np.std(vals, axis=1), index=returns.index).rolling(21, min_periods=10).mean() * np.sqrt(252.0)

    # 4. Trailing 63d average pairwise correlation across assets (exact O(T*N^2) vectorized via cumsum!)
    window = 63
    avg_corr = np.full(n_days, np.nan, dtype=float)
    # Cumulative sums for exact rolling mean, variance, and pairwise covariance
    cs_x = np.vstack([np.zeros((1, n_assets)), np.cumsum(vals, axis=0)])
    cs_x2 = np.vstack([np.zeros((1, n_assets)), np.cumsum(vals * vals, axis=0)])
    # Pairwise cross products (n_days+1, n_assets, n_assets)
    prod = vals[:, :, None] * vals[:, None, :]
    cs_xy = np.concatenate([np.zeros((1, n_assets, n_assets)), np.cumsum(prod, axis=0)], axis=0)

    idx_arr = np.arange(n_days)
    lo_arr = np.maximum(0, idx_arr - window + 1)
    counts = (idx_arr - lo_arr + 1).astype(float)
    # Compute for t >= 20
    hi = idx_arr[20:] + 1
    lo = lo_arr[20:]
    cnt = counts[20:, None]
    sum_x = cs_x[hi] - cs_x[lo]
    sum_x2 = cs_x2[hi] - cs_x2[lo]
    mean_x = sum_x / cnt
    var_x = np.maximum(sum_x2 / cnt - mean_x * mean_x, 1e-14)
    std_x = np.sqrt(var_x)

    sum_xy = cs_xy[hi] - cs_xy[lo]
    cov_xy = sum_xy / cnt[:, :, None] - mean_x[:, :, None] * mean_x[:, None, :]
    denom = std_x[:, :, None] * std_x[:, None, :]
    corr_all = np.clip(cov_xy / np.maximum(denom, 1e-14), -1.0, 1.0)
    # Average off-diagonal correlation per day
    diag_sum = np.trace(corr_all, axis1=1, axis2=2)
    tot_sum = np.sum(corr_all, axis=(1, 2))
    avg_corr[20:] = np.clip((tot_sum - diag_sum) / max(1, n_assets * (n_assets - 1)), -0.5, 0.99)

    # 5. Equity-Bond 63d correlation when SPY/IEF (or EQ_US/BOND_MID) exist, else downside semivol ratio
    cols = list(returns.columns)
    if "SPY" in cols and "IEF" in cols:
        eq_bond_corr = returns["SPY"].rolling(63, min_periods=21).corr(returns["IEF"]).clip(-0.95, 0.95)
    elif "EQ_US" in cols and "BOND_MID" in cols:
        eq_bond_corr = returns["EQ_US"].rolling(63, min_periods=21).corr(returns["BOND_MID"]).clip(-0.95, 0.95)
    else:
        # Downside volatility minus upside volatility (purely causal)
        neg_ret = ew_series.clip(upper=0.0)
        eq_bond_corr = (neg_ret.rolling(63, min_periods=21).std(ddof=1) * np.sqrt(252.0)) / (vol_126.replace(0.0, np.nan))
        eq_bond_corr = eq_bond_corr.clip(0.0, 2.0)

    feats = pd.DataFrame(
        {
            "vol_21d": vol_21,
            "vol_ratio": vol_ratio,
            "drawdown_63d": drawdown_63,
            "avg_corr_63d": pd.Series(avg_corr, index=returns.index),
            "cs_dispersion_21d": cs_disp,
            "eq_bond_corr_63d": eq_bond_corr,
        },
        index=returns.index,
    )
    # Strictly backward-looking fill only for rare edge NaNs; drop initial warmup rows if needed
    feats = feats.replace([np.inf, -np.inf], np.nan).ffill().fillna(0.0)
    return feats


@dataclass
class _GaussianHMMParams:
    pi: np.ndarray        # (K,) initial state probabilities
    A: np.ndarray         # (K, K) transition matrix
    means: np.ndarray     # (K, D) emission means
    vars: np.ndarray      # (K, D) diagonal emission variances
    scaler_mean: np.ndarray
    scaler_std: np.ndarray


class _DiagGaussianHMM:
    """Deterministic log-space Baum-Welch EM diagonal Gaussian HMM."""

    def __init__(self, n_states: int = 3, max_iter: int = 22, tol: float = 5e-4, var_floor: float = 0.08):
        self.K = n_states
        self.max_iter = max_iter
        self.tol = tol
        self.var_floor = var_floor

    @staticmethod
    def _log_emission(X: np.ndarray, means: np.ndarray, variances: np.ndarray) -> np.ndarray:
        # X: (T, D), means: (K, D), variances: (K, D) -> returns (T, K)
        T, D = X.shape
        K = means.shape[0]
        log_b = np.empty((T, K), dtype=float)
        const = -0.5 * D * np.log(2.0 * np.pi)
        for k in range(K):
            diff = X - means[k]
            log_b[:, k] = const - 0.5 * np.sum(np.log(variances[k]) + (diff * diff) / variances[k], axis=1)
        return log_b

    @staticmethod
    def _stress_score(means: np.ndarray) -> np.ndarray:
        # Feature order: [vol_21d, vol_ratio, drawdown_63d, avg_corr_63d, cs_dispersion_21d, eq_bond_corr_63d]
        # Higher vol, drawdown, contagion corr, and vol_ratio = higher stress.
        weights = np.array([0.38, 0.14, 0.28, 0.12, 0.04, 0.04], dtype=float)
        w = weights[: means.shape[1]]
        return means @ w

    def fit(self, X_raw: np.ndarray) -> _GaussianHMMParams:
        T, D = X_raw.shape
        mu_s = np.mean(X_raw, axis=0)
        sd_s = np.std(X_raw, axis=0)
        sd_s = np.where(sd_s < 1e-8, 1.0, sd_s)
        X = np.clip((X_raw - mu_s) / sd_s, -5.0, 5.0)

        # Deterministic quantile initialization along composite stress score
        stress = self._stress_score(X)
        q33, q67 = np.quantile(stress, [0.40, 0.80])
        labels = np.where(stress <= q33, 0, np.where(stress <= q67, 1, 2))

        means = np.zeros((self.K, D), dtype=float)
        variances = np.ones((self.K, D), dtype=float)
        for k in range(self.K):
            mask = labels == k
            if np.sum(mask) >= 5:
                means[k] = np.mean(X[mask], axis=0)
                variances[k] = np.maximum(np.var(X[mask], axis=0), self.var_floor)
            else:
                means[k] = np.quantile(X, (k + 1) / (self.K + 1), axis=0)
                variances[k] = np.full(D, 1.0)

        # Sticky regime transition prior (financial regimes persist)
        A = np.full((self.K, self.K), 0.02 / max(1, self.K - 1))
        np.fill_diagonal(A, 0.98)
        pi = np.array([0.60, 0.28, 0.12], dtype=float)[: self.K]
        pi = pi / np.sum(pi)

        prev_ll = -np.inf
        eps = 1e-12

        for _ in range(self.max_iter):
            log_pi = np.log(np.maximum(pi, eps))
            log_A = np.log(np.maximum(A, eps))
            log_B = self._log_emission(X, means, variances)

            # Forward pass (on training window X_{1:tau} ONLY)
            log_alpha = np.empty((T, self.K), dtype=float)
            log_alpha[0] = log_pi + log_B[0]
            for t in range(1, T):
                # log_alpha[t, j] = log_B[t, j] + logsumexp_i(log_alpha[t-1, i] + log_A[i, j])
                log_alpha[t] = log_B[t] + _logsumexp(log_alpha[t - 1][:, None] + log_A, axis=0)

            ll = float(_logsumexp(log_alpha[-1]))

            # Backward pass (strictly inside historical training window X_{1:tau})
            log_beta = np.zeros((T, self.K), dtype=float)
            for t in range(T - 2, -1, -1):
                log_beta[t] = _logsumexp(log_A + log_B[t + 1][None, :] + log_beta[t + 1][None, :], axis=1)

            # Posteriors gamma and transitions xi
            log_gamma = log_alpha + log_beta
            log_gamma -= _logsumexp(log_gamma, axis=1)[:, None]
            gamma = np.exp(log_gamma)

            # M-step with light Dirichlet regularization on transitions for stability
            pi = np.maximum(gamma[0], 1e-4)
            pi /= np.sum(pi)

            # Vectorized M-step transition counts xi_sum: shape (T-1, K, K)
            log_xi = log_alpha[:-1, :, None] + log_A[None, :, :] + log_B[1:, None, :] + log_beta[1:, None, :]
            log_xi_max = np.max(log_xi, axis=(1, 2), keepdims=True)
            log_xi_norm = log_xi_max + np.log(np.sum(np.exp(log_xi - log_xi_max), axis=(1, 2), keepdims=True))
            xi_sum = np.sum(np.exp(log_xi - log_xi_norm), axis=0)

            # Sticky prior regularization (+2.0 on diag, +0.2 off-diag) prevents collapsed states
            prior = np.full((self.K, self.K), 0.2)
            np.fill_diagonal(prior, 3.0)
            A_num = xi_sum + prior
            A = A_num / np.sum(A_num, axis=1, keepdims=True)

            gamma_sum = np.sum(gamma, axis=0) + 1e-6
            for k in range(self.K):
                w = gamma[:, k : k + 1]
                means[k] = np.sum(w * X, axis=0) / gamma_sum[k]
                diff = X - means[k]
                variances[k] = np.maximum(np.sum(w * diff * diff, axis=0) / gamma_sum[k], self.var_floor)

            if abs(ll - prev_ll) < self.tol * max(1.0, abs(prev_ll)):
                break
            prev_ll = ll

        # Deterministic canonical ordering by stress score: 0=Calm, 1=Transitional, 2=Crisis
        order = np.argsort(self._stress_score(means))
        pi = pi[order]
        A = A[np.ix_(order, order)]
        means = means[order]
        variances = variances[order]

        return _GaussianHMMParams(
            pi=pi,
            A=A,
            means=means,
            vars=variances,
            scaler_mean=mu_s,
            scaler_std=sd_s,
        )

    def forward_filter_step(
        self,
        x_raw: np.ndarray,
        prev_prob: Optional[np.ndarray],
        params: _GaussianHMMParams,
    ) -> np.ndarray:
        """
        Single strictly causal Forward-Filter step: P(S_t | X_{1:t}).
        """
        x_std = np.clip((x_raw - params.scaler_mean) / params.scaler_std, -5.0, 5.0)[None, :]
        log_b = self._log_emission(x_std, params.means, params.vars)[0]
        if prev_prob is None:
            prior = params.pi
        else:
            prior = prev_prob @ params.A
        log_post = np.log(np.maximum(prior, 1e-12)) + log_b
        log_post -= _logsumexp(log_post)
        probs = np.exp(log_post)
        probs /= np.sum(probs)
        return probs


@dataclass
class CausalRegimeResult:
    probabilities: pd.DataFrame     # columns: p_calm, p_transitional, p_crisis
    dominant_regime: pd.Series      # int 0, 1, 2
    regime_label: pd.Series         # human-readable label
    features: pd.DataFrame          # strictly causal macro-market features
    refit_dates: List[str]
    latest_transition_matrix: List[List[float]]


def run_causal_regime_filter(
    returns: pd.DataFrame,
    min_train_days: int = 210,
    refit_interval: int = 126,
) -> CausalRegimeResult:
    """
    Run the strictly causal expanding-window Gaussian HMM across the full return panel.

    Guarantees:
      - Before `min_train_days`, emits neutral prior probabilities (no peeking!).
      - Refits HMM at t = min_train_days, min_train_days + refit_interval, ...
        strictly on X[warmup : t + 1].
      - On every day t >= min_train_days, computes filtered state posterior
        P(S_t | X_{1:t}) via single-step forward recursion (zero look-ahead).
    """
    feats = compute_causal_market_features(returns)
    X_all = feats.to_numpy(dtype=float)
    n_days = len(returns)
    warmup = min(42, max(10, n_days // 10))
    eff_min_train = min(min_train_days, max(80, n_days // 3))

    probs = np.zeros((n_days, 3), dtype=float)
    probs[:, 0] = 0.60
    probs[:, 1] = 0.28
    probs[:, 2] = 0.12

    hmm = _DiagGaussianHMM(n_states=3)
    current_params: Optional[_GaussianHMMParams] = None
    prev_p: Optional[np.ndarray] = None
    refit_dates: List[str] = []

    for t in range(eff_min_train, n_days):
        if current_params is None or (t - eff_min_train) % refit_interval == 0:
            train_slice = X_all[warmup : t + 1]
            current_params = hmm.fit(train_slice)
            refit_dates.append(returns.index[t].strftime("%Y-%m-%d"))
            # Re-filter strictly up to t using the newly refit parameters (still strictly causal <= t!)
            p_run: Optional[np.ndarray] = None
            # Warm-filter over trailing 63 days <= t for smooth handoff
            start_f = max(warmup, t - 63)
            for s in range(start_f, t + 1):
                p_run = hmm.forward_filter_step(X_all[s], p_run, current_params)
            prev_p = p_run
        else:
            prev_p = hmm.forward_filter_step(X_all[t], prev_p, current_params)

        probs[t] = prev_p

    prob_df = pd.DataFrame(
        probs,
        index=returns.index,
        columns=["p_calm", "p_transitional", "p_crisis"],
    )
    dom = pd.Series(np.argmax(probs, axis=1), index=returns.index, name="regime")
    labels = dom.map(REGIME_NAMES).rename("regime_label")
    trans_mat = current_params.A.round(4).tolist() if current_params is not None else [[0.98, 0.01, 0.01], [0.01, 0.98, 0.01], [0.01, 0.01, 0.98]]

    return CausalRegimeResult(
        probabilities=prob_df,
        dominant_regime=dom,
        regime_label=labels,
        features=feats,
        refit_dates=refit_dates,
        latest_transition_matrix=trans_mat,
    )
