"""Dealer gamma/vega exposure (GEX/VEX) from an option chain.

Given a chain (calls + puts with strike, expiry, OI, IV) plus spot and rate, we
compute per-contract greeks and aggregate dealer exposure per strike/expiration.

Convention (SpotGamma-style, the common retail standard):
    GEX_strike = (call_gamma·callOI − put_gamma·putOI) · spot² · 0.01 · multiplier
    VEX_strike = (call_vega·callOI  − put_vega·putOI)  · multiplier
Positive GEX ⇒ dealers are long gamma (they sell rallies / buy dips → vol
suppressive). The call leg is positive and the put leg negative, reflecting the
assumption that dealers are short customer puts and long the call side.

Output is a tidy long DataFrame [expiry, strike, gex, vex] plus helpers to pivot
into the heatmap matrix (strikes × expirations).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..config import CONTRACT_MULTIPLIER
from . import blackscholes as bs
from .surface import clean_iv


def _years_to_expiry(expiries: pd.Series, asof: pd.Timestamp) -> pd.Series:
    days = (pd.to_datetime(expiries) - asof).dt.total_seconds() / 86400.0
    return (days.clip(lower=0.0) + 0.5) / 365.0   # +0.5d so 0DTE isn't exactly 0


def compute_exposure(calls: pd.DataFrame, puts: pd.DataFrame, spot: float,
                     rate: float, asof: pd.Timestamp,
                     multiplier: int = CONTRACT_MULTIPLIER) -> pd.DataFrame:
    """Return per (expiry, strike) net dealer GEX & VEX from calls/puts frames.

    Each input frame needs columns: strike, expiry, openInterest, impliedVolatility.
    """
    def _legs(df, sign, is_call):
        if df is None or df.empty:
            return pd.DataFrame(columns=["expiry", "strike", "gex", "vex"])
        d = df.copy()
        d["strike"] = pd.to_numeric(d["strike"], errors="coerce")
        d["openInterest"] = pd.to_numeric(d.get("openInterest"), errors="coerce").fillna(0.0)
        d = d.dropna(subset=["strike"])
        T = _years_to_expiry(d["expiry"], asof).to_numpy()
        iv = clean_iv(d, spot).to_numpy()
        K = d["strike"].to_numpy()
        oi = d["openInterest"].to_numpy()
        g = bs.gamma(spot, K, T, rate, iv)
        v = bs.vega(spot, K, T, rate, iv)
        gex = sign * g * oi * spot**2 * 0.01 * multiplier
        vex = sign * v * oi * multiplier
        return pd.DataFrame({"expiry": pd.to_datetime(d["expiry"]).values,
                             "strike": K, "gex": gex, "vex": vex})

    parts = [_legs(calls, +1.0, True), _legs(puts, -1.0, False)]
    allp = pd.concat(parts, ignore_index=True)
    if allp.empty:
        return allp
    out = (allp.groupby(["expiry", "strike"], as_index=False)[["gex", "vex"]].sum()
                .sort_values(["expiry", "strike"]))
    return out


def to_heatmap(exposure: pd.DataFrame, metric: str = "gex") -> pd.DataFrame:
    """Pivot to a matrix: index = strike (descending), columns = expiry (chrono)."""
    if exposure.empty:
        return pd.DataFrame()
    mat = exposure.pivot_table(index="strike", columns="expiry", values=metric,
                               aggfunc="sum")
    mat = mat.sort_index(ascending=False)
    mat = mat.reindex(sorted(mat.columns), axis=1)
    return mat


def by_strike(exposure: pd.DataFrame, metric: str = "gex") -> pd.Series:
    """Aggregate a metric across all expirations, indexed by strike (ascending)."""
    if exposure.empty:
        return pd.Series(dtype=float)
    return exposure.groupby("strike")[metric].sum().sort_index()
