"""Implied-volatility surface smoothing — practical stand-in for a local-vol model.

Free chain data has noisy/missing IVs (especially deep OTM). Full Dupire local
volatility is fragile on sparse data, so we instead clean and interpolate the
quoted IV surface: per-expiry, sort by strike, replace non-positive/NaN IVs by
interpolation across moneyness, and clip to a sane band. The resulting per-row
IV is what feeds the Black-Scholes greeks (incl. for mid-quote contracts).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def clean_iv(df: pd.DataFrame, spot: float, iv_col: str = "impliedVolatility",
             strike_col: str = "strike") -> pd.Series:
    """Return a cleaned IV series aligned to ``df`` rows.

    Steps: drop absurd values (<=0 or >5.0), interpolate the rest across strike
    within the frame, back/forward fill the tails, and clip to [1%, 300%].
    """
    iv = pd.to_numeric(df.get(iv_col), errors="coerce").copy()
    iv[(iv <= 0.0) | (iv > 5.0)] = np.nan
    if iv.notna().sum() >= 2:
        order = df[strike_col].argsort()
        iv_sorted = iv.iloc[order].interpolate(method="linear", limit_direction="both")
        iv = iv_sorted.reindex(iv.index)
    iv = iv.bfill().ffill()
    if iv.isna().all():
        iv = pd.Series(0.30, index=df.index)   # last-resort flat 30% vol
    return iv.clip(0.01, 3.0)
