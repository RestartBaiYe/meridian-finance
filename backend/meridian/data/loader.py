"""
Verified Dataset Loader & Provenance Integrity Checker for Meridian.

Loads bundled public historical market snapshots (`etf_multi_asset`, `kf_10_industry`)
or controlled synthetic benchmarks (`synthetic_null`), verifies SHA-256 integrity
against `data/processed/dataset_manifest.json`, and returns strictly aligned
price, return, risk-free rate, and Fama-French 5-factor frames.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from meridian.data.synthetic import SYNTHETIC_ASSETS, generate_zero_alpha_regime_market

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


@dataclass
class MarketDataset:
    universe_id: str
    title: str
    description: str
    prices: pd.DataFrame
    returns: pd.DataFrame
    rf_daily: pd.Series
    ff5: Optional[pd.DataFrame]
    assets: List[Dict[str, str]]
    source: str
    caveats: List[str]
    is_synthetic: bool
    true_regimes: Optional[pd.Series] = None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=1)
def load_manifest() -> Dict[str, Any]:
    manifest_path = PROCESSED_DIR / "dataset_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Dataset manifest not found at {manifest_path}. Run `python scripts/fetch_market_data.py` first."
        )
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def verify_dataset_integrity() -> Dict[str, Any]:
    """Verify SHA-256 checksums of all bundled dataset files against the manifest."""
    manifest = load_manifest()
    checks = []
    all_valid = True
    for fname, meta in manifest.get("files", {}).items():
        fpath = PROJECT_ROOT / meta["path"]
        exists = fpath.exists()
        actual = _sha256(fpath) if exists else None
        expected = meta.get("sha256")
        valid = bool(exists and actual == expected)
        if not valid:
            all_valid = False
        checks.append(
            {
                "file": fname,
                "exists": exists,
                "valid": valid,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "rows": meta.get("rows"),
            }
        )
    return {
        "all_valid": all_valid,
        "dataset_name": manifest.get("dataset_name"),
        "generated_at_utc": manifest.get("generated_at_utc"),
        "checks": checks,
    }


@lru_cache(maxsize=4)
def _load_cached_raw(universe_id: str, seed: int = 42) -> MarketDataset:
    manifest = load_manifest()

    if universe_id == "synthetic_null":
        prices, rf_daily, true_regimes = generate_zero_alpha_regime_market(seed=seed)
        returns = prices.pct_change().dropna()
        prices = prices.loc[returns.index]
        rf_daily = rf_daily.loc[returns.index]
        true_regimes = true_regimes.loc[returns.index]
        return MarketDataset(
            universe_id="synthetic_null",
            title="Synthetic Null-Hypothesis Regime Market (8 Assets, Seeded)",
            description="Mathematically controlled 3-regime Markov-switching Student-t market with zero forecastable asset-selection alpha, designed to audit overfitting detectors (DSR & PBO).",
            prices=prices,
            returns=returns,
            rf_daily=rf_daily,
            ff5=None,
            assets=SYNTHETIC_ASSETS,
            source=f"Deterministic synthetic Student-t Markov-switching generator (seed={seed}).",
            caveats=[
                "Synthetic benchmark data; does not represent real market securities or real historical returns.",
                "Designed specifically to test whether backtesting engines fool themselves on pure noise under regime shifts.",
            ],
            is_synthetic=True,
            true_regimes=true_regimes,
        )

    ff5_path = PROCESSED_DIR / "fama_french_5_factors.csv"
    ff5 = pd.read_csv(ff5_path, index_col="date", parse_dates=True).sort_index() if ff5_path.exists() else None
    macro_path = PROCESSED_DIR / "macro_rates.csv"
    macro = pd.read_csv(macro_path, index_col="date", parse_dates=True).sort_index()

    if universe_id == "etf_multi_asset":
        prices = pd.read_csv(PROCESSED_DIR / "market_prices.csv", index_col="date", parse_dates=True).sort_index()
        meta = manifest["universes"]["etf_multi_asset"]
    elif universe_id == "kf_10_industry":
        prices = pd.read_csv(PROCESSED_DIR / "kf_10_industry_prices.csv", index_col="date", parse_dates=True).sort_index()
        meta = manifest["universes"]["kf_10_industry"]
    else:
        raise ValueError(f"Unknown universe_id '{universe_id}'. Expected one of: etf_multi_asset, kf_10_industry, synthetic_null.")

    returns = prices.pct_change().dropna(how="any")
    prices = prices.loc[returns.index]
    rf_daily = macro["rf_daily"].reindex(returns.index, method="ffill").bfill().fillna(0.0)
    ff5_aligned = ff5.reindex(returns.index).dropna(how="any") if ff5 is not None else None

    return MarketDataset(
        universe_id=universe_id,
        title=meta["title"],
        description=meta["description"],
        prices=prices,
        returns=returns,
        rf_daily=rf_daily,
        ff5=ff5_aligned,
        assets=meta["assets"],
        source=meta["source"],
        caveats=manifest.get("methodology_and_caveats", []),
        is_synthetic=False,
        true_regimes=None,
    )


def load_universe(
    universe_id: str = "etf_multi_asset",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    tickers: Optional[List[str]] = None,
    seed: int = 42,
) -> MarketDataset:
    """Load and optionally slice a verified market dataset."""
    ds = _load_cached_raw(universe_id, seed if universe_id == "synthetic_null" else 42)
    prices = ds.prices.copy()
    returns = ds.returns.copy()
    rf_daily = ds.rf_daily.copy()
    ff5 = ds.ff5.copy() if ds.ff5 is not None else None
    true_regimes = ds.true_regimes.copy() if ds.true_regimes is not None else None
    assets = list(ds.assets)

    if tickers:
        valid = [t for t in tickers if t in prices.columns]
        if len(valid) < 2:
            raise ValueError("At least 2 valid tickers are required.")
        prices = prices[valid]
        returns = returns[valid]
        assets = [a for a in assets if a["ticker"] in valid]

    if start_date:
        ts = pd.Timestamp(start_date)
        prices = prices.loc[prices.index >= ts]
        returns = returns.loc[returns.index >= ts]
        rf_daily = rf_daily.loc[rf_daily.index >= ts]
        if ff5 is not None:
            ff5 = ff5.loc[ff5.index >= ts]
        if true_regimes is not None:
            true_regimes = true_regimes.loc[true_regimes.index >= ts]

    if end_date:
        te = pd.Timestamp(end_date)
        prices = prices.loc[prices.index <= te]
        returns = returns.loc[returns.index <= te]
        rf_daily = rf_daily.loc[rf_daily.index <= te]
        if ff5 is not None:
            ff5 = ff5.loc[ff5.index <= te]
        if true_regimes is not None:
            true_regimes = true_regimes.loc[true_regimes.index <= te]

    return MarketDataset(
        universe_id=ds.universe_id,
        title=ds.title,
        description=ds.description,
        prices=prices,
        returns=returns,
        rf_daily=rf_daily,
        ff5=ff5,
        assets=assets,
        source=ds.source,
        caveats=ds.caveats,
        is_synthetic=ds.is_synthetic,
        true_regimes=true_regimes,
    )
