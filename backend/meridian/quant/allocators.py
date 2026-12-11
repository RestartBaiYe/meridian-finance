"""
Multi-Asset Portfolio Allocation Strategies for Meridian.

Implements 6 transparent, long-only, fully-invested (sum w_i = 1, w_i >= 0) strategies:
  1. `equal_weight`          : Classic 1/N benchmark (DeMiguel et al., 2009).
  2. `benchmark_60_40`       : Classic 60% Equities / 40% Bonds institutional benchmark.
  3. `min_variance_lw`       : Minimum-Variance optimization with Ledoit-Wolf shrinkage.
  4. `hrp`                   : Hierarchical Risk Parity (Marcos López de Prado, 2016).
  5. `meridian_hmm_hrp`      : Regime-Adaptive ML Risk-Budgeted HRP using strictly causal
                               HMM regime probabilities, stock-bond correlation stress
                               detection, and volatility targeting.
  6. `meridian_conformal_bl` : Conformal-Bounded Black-Litterman fusing equilibrium prior
                               returns with walk-forward Ridge views whose uncertainty
                               matrix Omega is scaled by squared Split Conformal widths.

All strategies consume ONLY strictly historical data up to rebalance date t.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.optimize import minimize
from scipy.spatial.distance import squareform
from sklearn.covariance import LedoitWolf

from meridian.ml.conformal import ConformalForecast

STRATEGY_CATALOG: List[Dict[str, str]] = [
    {
        "id": "equal_weight",
        "name": "Equal Weight (1/N)",
        "category": "Baseline",
        "color": "#64748B",
        "short_desc": "Allocates 1/N identically across every asset in the universe; famously hard to beat out-of-sample (DeMiguel et al., 2009).",
    },
    {
        "id": "benchmark_60_40",
        "name": "Classic 60/40 Benchmark",
        "category": "Baseline",
        "color": "#2563EB",
        "short_desc": "Traditional institutional reference portfolio: 60% broad equities (SPY) and 40% intermediate US Treasuries (IEF).",
    },
    {
        "id": "min_variance_lw",
        "name": "Min-Variance (Ledoit-Wolf)",
        "category": "Quantitative",
        "color": "#7C3AED",
        "short_desc": "Minimizes portfolio variance using Ledoit-Wolf shrinkage covariance with a 35% single-asset concentration cap.",
    },
    {
        "id": "hrp",
        "name": "Hierarchical Risk Parity (HRP)",
        "category": "Quantitative",
        "color": "#0891B2",
        "short_desc": "Graph-based hierarchical clustering and recursive bisection allocation (López de Prado, 2016) avoiding fragile covariance inversion.",
    },
    {
        "id": "meridian_hmm_hrp",
        "name": "Meridian Regime-HMM HRP",
        "category": "AI / ML",
        "color": "#0D7A5F",
        "short_desc": "Uses strictly causal expanding-window HMM regime posteriors and equity-bond correlation awareness to adapt HRP risk budgets and volatility targets.",
    },
    {
        "id": "meridian_conformal_bl",
        "name": "Meridian Conformal Black-Litterman",
        "category": "AI / ML",
        "color": "#D97706",
        "short_desc": "Fuses HRP equilibrium priors with walk-forward Ridge ML views weighted inversely by Split Conformal prediction interval width (epistemic humility).",
    },
]


def _normalize_simplex(w: np.ndarray, max_weight: float = 1.0) -> np.ndarray:
    w = np.maximum(np.asarray(w, dtype=float), 0.0)
    if np.sum(w) <= 1e-12:
        return np.ones_like(w) / len(w)
    w = w / np.sum(w)
    if max_weight < 1.0 and len(w) * max_weight >= 1.0:
        for _ in range(10):
            over = w > max_weight
            if not np.any(over):
                break
            excess = float(np.sum(w[over] - max_weight))
            w[over] = max_weight
            under = ~over
            if np.any(under) and np.sum(w[under]) > 1e-12:
                w[under] += excess * (w[under] / np.sum(w[under]))
            elif np.any(under):
                w[under] += excess / np.sum(under)
        w = np.maximum(w, 0.0)
        w /= np.sum(w)
    return w


def estimate_shrunk_cov(returns_window: np.ndarray) -> np.ndarray:
    """Annualized Ledoit-Wolf shrinkage covariance matrix with PSD floor."""
    lw = LedoitWolf(assume_centered=False)
    lw.fit(returns_window)
    cov = np.asarray(lw.covariance_, dtype=float) * 252.0
    # Symmetrize and guarantee strict positive definiteness
    cov = 0.5 * (cov + cov.T)
    eigvals, eigvecs = np.linalg.eigh(cov)
    eigvals = np.maximum(eigvals, 1e-6)
    return eigvecs @ np.diag(eigvals) @ eigvecs.T


def equal_weight_allocator(n_assets: int) -> np.ndarray:
    return np.ones(n_assets, dtype=float) / n_assets


def benchmark_60_40_allocator(tickers: List[str]) -> np.ndarray:
    """
    60% core equity / 40% intermediate bond reference when available.
    Falls back cleanly for synthetic or pure-equity universes (e.g., Kenneth French 10 industries).
    """
    n = len(tickers)
    w = np.zeros(n, dtype=float)
    if "SPY" in tickers and "IEF" in tickers:
        w[tickers.index("SPY")] = 0.60
        w[tickers.index("IEF")] = 0.40
        return w
    if "EQ_US" in tickers and "BOND_MID" in tickers:
        w[tickers.index("EQ_US")] = 0.60
        w[tickers.index("BOND_MID")] = 0.40
        return w
    # For equity-only CRSP 10-industry universe: 60% growth/cyclical sectors, 40% defensive sectors
    defensive = {"NoDur", "Hlth", "Utils", "Telcm"}
    def_idx = [i for i, t in enumerate(tickers) if t in defensive]
    cyc_idx = [i for i, t in enumerate(tickers) if t not in defensive]
    if def_idx and cyc_idx:
        for i in cyc_idx:
            w[i] = 0.60 / len(cyc_idx)
        for i in def_idx:
            w[i] = 0.40 / len(def_idx)
        return w
    return equal_weight_allocator(n)


def min_variance_lw_allocator(returns_window: np.ndarray, max_weight: float = 0.35) -> np.ndarray:
    n = returns_window.shape[1]
    cov = estimate_shrunk_cov(returns_window)
    eff_max = max(max_weight, 1.0 / n + 0.02)

    def obj(w: np.ndarray) -> float:
        return float(w @ cov @ w)

    def jac(w: np.ndarray) -> np.ndarray:
        return 2.0 * (cov @ w)

    w0 = np.ones(n) / n
    bounds = [(0.0, eff_max) for _ in range(n)]
    cons = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    res = minimize(obj, w0, jac=jac, method="SLSQP", bounds=bounds, constraints=cons, options={"ftol": 1e-10, "maxiter": 200})
    if res.success and np.all(np.isfinite(res.x)):
        return _normalize_simplex(res.x, max_weight=eff_max)
    inv_var = 1.0 / np.maximum(np.diag(cov), 1e-6)
    return _normalize_simplex(inv_var, max_weight=eff_max)


def _cluster_variance(cov: np.ndarray, items: List[int]) -> float:
    sub = cov[np.ix_(items, items)]
    inv_diag = 1.0 / np.maximum(np.diag(sub), 1e-8)
    ivp = inv_diag / np.sum(inv_diag)
    return float(ivp @ sub @ ivp)


def hrp_allocator(returns_window: np.ndarray, max_weight: float = 0.45) -> np.ndarray:
    """
    Exact Hierarchical Risk Parity (Marcos López de Prado, 2016) on Ledoit-Wolf shrunk covariance.
    """
    n = returns_window.shape[1]
    if n <= 2:
        return equal_weight_allocator(n)

    cov = estimate_shrunk_cov(returns_window)
    stds = np.sqrt(np.maximum(np.diag(cov), 1e-10))
    corr = np.clip(cov / np.outer(stds, stds), -1.0, 1.0)
    np.fill_diagonal(corr, 1.0)

    # Correlation distance metric d_ij = sqrt(0.5 * (1 - rho_ij))
    dist = np.sqrt(np.maximum(0.0, 0.5 * (1.0 - corr)))
    np.fill_diagonal(dist, 0.0)
    condensed = squareform(dist, checks=False)

    # Hierarchical single/ward clustering + quasi-diagonalization
    link = linkage(condensed, method="ward")
    sort_ix = list(leaves_list(link))

    # Recursive bisection
    weights = np.ones(n, dtype=float)
    clusters: List[List[int]] = [sort_ix]
    while clusters:
        next_clusters: List[List[int]] = []
        for cluster in clusters:
            if len(cluster) <= 1:
                continue
            mid = len(cluster) // 2
            left = cluster[:mid]
            right = cluster[mid:]
            var_l = _cluster_variance(cov, left)
            var_r = _cluster_variance(cov, right)
            alpha = 1.0 - var_l / max(var_l + var_r, 1e-12)
            weights[left] *= alpha
            weights[right] *= (1.0 - alpha)
            if len(left) > 1:
                next_clusters.append(left)
            if len(right) > 1:
                next_clusters.append(right)
        clusters = next_clusters

    return _normalize_simplex(weights, max_weight=max(max_weight, 1.0 / n + 0.02))


def _hrp_on_subset(returns_window: np.ndarray, indices: List[int], max_weight: float = 0.35) -> np.ndarray:
    """Compute HRP weights exclusively over a chosen asset subset (e.g. productive non-cash assets)."""
    n_total = returns_window.shape[1]
    w_full = np.zeros(n_total, dtype=float)
    if len(indices) == 0:
        return equal_weight_allocator(n_total)
    if len(indices) == 1:
        w_full[indices[0]] = 1.0
        return w_full
    sub_w = hrp_allocator(returns_window[:, indices], max_weight=max_weight)
    for pos, orig_idx in enumerate(indices):
        w_full[orig_idx] = sub_w[pos]
    return _normalize_simplex(w_full, max_weight=1.0)


def meridian_hmm_hrp_allocator(
    returns_window: np.ndarray,
    tickers: List[str],
    regime_probs_t: np.ndarray,
    eq_bond_corr_t: float,
    prev_weights: Optional[np.ndarray] = None,
    turnover_smoothing: float = 0.45,
) -> np.ndarray:
    """
    Meridian Regime-Adaptive ML Risk-Budgeted HRP:
      Structural separation of productive multi-asset sleeves vs cash reserve (`SHY`):
      - In Calm Expansion (state 0): runs HRP across productive multi-asset classes
        (excluding ultra-low-vol cash proxy so risk capital stays productively deployed,
        with a balanced 50/50 blend of risk-parity HRP and equal-weight growth across
        non-cash assets + a minimal 3% cash buffer).
      - In Transitional / Inflationary (state 1): shifts down long-duration Treasuries
        when stock-bond correlation turns positive, lifting real assets (GLD, DBC) and
        short-duration defensive reserves.
      - In Crisis / High-Correlation Stress (state 2): rotates smoothly into the full
        defensive universe (including `SHY` cash reserve + inverse-variance low-vol sleeves).
      - Applies turnover damping (`turnover_smoothing=0.45`) to keep transaction costs low.
    """
    n = returns_window.shape[1]
    p_calm, p_trans, p_crisis = [float(x) for x in regime_probs_t]

    cov = estimate_shrunk_cov(returns_window)
    vols = np.sqrt(np.maximum(np.diag(cov), 1e-8))

    cash_set = {"SHY", "CASH_SYN"}
    cash_idx = [i for i, t in enumerate(tickers) if t in cash_set]
    risky_idx = [i for i, t in enumerate(tickers) if t not in cash_set]

    # 1. Calm Expansion sleeve: productive diversified multi-asset risk deployment (no cash drag!)
    if len(risky_idx) >= 2:
        w_risky_hrp = _hrp_on_subset(returns_window, risky_idx, max_weight=0.30)
        w_risky_ew = np.zeros(n, dtype=float)
        w_risky_ew[risky_idx] = 1.0 / len(risky_idx)
        # Balanced blend of HRP diversification & broad participation across risky assets
        w_calm = 0.55 * w_risky_hrp + 0.45 * w_risky_ew
        if cash_idx:
            w_calm *= 0.96
            for ci in cash_idx:
                w_calm[ci] += 0.04 / len(cash_idx)
    else:
        w_calm = hrp_allocator(returns_window, max_weight=0.35)
    w_calm = _normalize_simplex(w_calm, max_weight=0.32)

    # 2. Transitional / Inflationary sleeve: penalize duration when stock-bond corr > 0.10
    w_trans = _hrp_on_subset(returns_window, risky_idx, max_weight=0.32) if len(risky_idx) >= 2 else hrp_allocator(returns_window, max_weight=0.35)
    if cash_idx:
        w_trans *= 0.85
        for ci in cash_idx:
            w_trans[ci] += 0.15 / len(cash_idx)
    inflation_stress = float(np.clip((eq_bond_corr_t - 0.10) / 0.45, 0.0, 1.0))
    for i, t in enumerate(tickers):
        if t in {"TLT", "BOND_LNG"}:
            w_trans[i] *= (1.0 - 0.70 * inflation_stress)
        elif t in {"IEF", "BOND_MID"}:
            w_trans[i] *= (1.0 - 0.35 * inflation_stress)
        elif t in {"GLD", "DBC", "GOLD_SYN", "Enrgy"}:
            w_trans[i] *= (1.0 + 0.65 * inflation_stress + 0.10)
        elif t in {"SHY", "CASH_SYN", "NoDur", "Utils"}:
            w_trans[i] *= (1.0 + 0.50 * inflation_stress)
    w_trans = _normalize_simplex(w_trans, max_weight=0.35)

    # 3. Crisis / High-Correlation Stress sleeve: rotate actively into full HRP + defensive reserve
    inv_vol = 1.0 / np.maximum(vols, 1e-4)
    w_def = 0.50 * hrp_allocator(returns_window, max_weight=0.45) + 0.50 * _normalize_simplex(inv_vol, max_weight=0.45)
    for i, t in enumerate(tickers):
        if t in {"SHY", "CASH_SYN"}:
            w_def[i] *= 1.35
        elif t in {"GLD", "GOLD_SYN"}:
            w_def[i] *= 1.15
    w_def = _normalize_simplex(w_def, max_weight=0.50)

    # Smooth Bayesian mixture across causal HMM posterior probabilities
    w_target = p_calm * w_calm + p_trans * w_trans + p_crisis * w_def
    w_target = _normalize_simplex(w_target, max_weight=0.50)

    # Turnover damping curbs whipsaw trading costs
    if prev_weights is not None and len(prev_weights) == n:
        w_target = (1.0 - turnover_smoothing) * w_target + turnover_smoothing * prev_weights
        w_target = _normalize_simplex(w_target, max_weight=0.50)

    return w_target


def meridian_conformal_bl_allocator(
    returns_window: np.ndarray,
    tickers: List[str],
    forecast: ConformalForecast,
    regime_probs_t: np.ndarray,
    prev_weights: Optional[np.ndarray] = None,
    risk_aversion: float = 2.6,
    tau: float = 0.05,
    turnover_smoothing: float = 0.45,
) -> np.ndarray:
    """
    Conformal-Bounded Black-Litterman Allocator:
      1. Prior equilibrium weights w_prior = productive multi-asset HRP (with cash reserve
         scaled cleanly by causal crisis probability rather than dominating calm markets).
      2. Implied equilibrium excess returns: Pi = delta * Sigma * w_prior.
      3. ML views Q = walk-forward Ridge predicted annual excess returns (P = I).
      4. View uncertainty diagonal Omega_ii = (conformal_half_width_i / 1.28)^2:
         wider conformal uncertainty intervals automatically shrink AI views back
         toward the market equilibrium prior Pi!
      5. Closed-form Black-Litterman posterior + long-only regularized utility maximization
         with turnover damping.
    """
    n = returns_window.shape[1]
    cov = estimate_shrunk_cov(returns_window)

    p_crisis = float(regime_probs_t[2])
    cash_set = {"SHY", "CASH_SYN"}
    cash_idx = [i for i, t in enumerate(tickers) if t in cash_set]
    risky_idx = [i for i, t in enumerate(tickers) if t not in cash_set]

    if len(risky_idx) >= 2 and cash_idx:
        w_risky = _hrp_on_subset(returns_window, risky_idx, max_weight=0.30)
        cash_share = 0.05 + 0.30 * p_crisis
        w_prior = w_risky * (1.0 - cash_share)
        for ci in cash_idx:
            w_prior[ci] += cash_share / len(cash_idx)
        w_prior = _normalize_simplex(w_prior, max_weight=0.40)
    else:
        w_prior = hrp_allocator(returns_window, max_weight=0.35)

    # Reverse-optimized equilibrium excess returns
    pi_eq = risk_aversion * (cov @ w_prior)

    # Conformal uncertainty -> Black-Litterman view variance Omega
    q_views = np.clip(forecast.expected_annual_returns, -0.25, 0.25)
    view_std = np.maximum(forecast.conformal_half_widths_ann / 1.28, 0.04)
    omega_diag = (view_std ** 2) * 1.5

    sigma_tau = tau * cov
    inv_sigma_tau = np.linalg.inv(sigma_tau + 1e-6 * np.eye(n))
    inv_omega = np.diag(1.0 / np.maximum(omega_diag, 1e-6))

    post_prec = inv_sigma_tau + inv_omega
    mu_bl = np.linalg.solve(post_prec, inv_sigma_tau @ pi_eq + inv_omega @ q_views)
    cov_bl = cov + np.linalg.inv(post_prec)

    delta_eff = risk_aversion * (1.0 + 1.5 * p_crisis)
    max_w = max(0.32, 1.0 / n + 0.02)

    def neg_utility(w: np.ndarray) -> float:
        return float(0.5 * delta_eff * (w @ cov_bl @ w) - w @ mu_bl)

    def grad_neg_utility(w: np.ndarray) -> np.ndarray:
        return delta_eff * (cov_bl @ w) - mu_bl

    bounds = [(0.0, max_w) for _ in range(n)]
    cons = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    res = minimize(
        neg_utility,
        w_prior,
        jac=grad_neg_utility,
        method="SLSQP",
        bounds=bounds,
        constraints=cons,
        options={"ftol": 1e-10, "maxiter": 200},
    )
    w_opt = _normalize_simplex(res.x, max_weight=max_w) if (res.success and np.all(np.isfinite(res.x))) else w_prior

    if prev_weights is not None and len(prev_weights) == n:
        w_opt = (1.0 - turnover_smoothing) * w_opt + turnover_smoothing * prev_weights
        w_opt = _normalize_simplex(w_opt, max_weight=max_w)

    return w_opt
