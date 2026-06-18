"""Atlas — key price levels from dealer exposure, with change tracking.

Levels surfaced:
  - **Gamma flip** (zero-gamma): strike where cumulative GEX crosses zero — the
    pivot between dealer-long-gamma (stabilizing) and short-gamma (accelerating).
  - **Call wall**: strike with the largest positive GEX (resistance/pin).
  - **Put wall**: strike with the most negative GEX (support).
  - Top-N strikes by |GEX| as secondary levels.

Free data has no intraday history, so we persist each computed snapshot to
``snapshots/<ticker>_<metric>.parquet`` and diff the latest against the prior
one to flag whether a level's exposure is growing or fading — the app maps that
to line opacity/width (growing = bolder, fading = more transparent).
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import SNAPSHOTS


def key_levels(by_strike_gex: pd.Series, n_secondary: int = 6) -> dict:
    """Compute gamma flip, call/put walls, and top-|GEX| strikes.

    ``by_strike_gex`` is net GEX indexed by strike (ascending).
    """
    if by_strike_gex is None or by_strike_gex.empty:
        return {"flip": None, "call_wall": None, "put_wall": None, "levels": pd.Series(dtype=float)}

    s = by_strike_gex.sort_index()
    cum = s.cumsum()
    flip = _zero_cross_strike(cum)
    call_wall = float(s.idxmax()) if s.max() > 0 else None
    put_wall = float(s.idxmin()) if s.min() < 0 else None
    top = s.reindex(s.abs().sort_values(ascending=False).index)[:n_secondary]
    return {"flip": flip, "call_wall": call_wall, "put_wall": put_wall, "levels": top}


def _zero_cross_strike(cum: pd.Series) -> float | None:
    """Interpolate the strike where cumulative GEX crosses zero."""
    vals = cum.to_numpy()
    strikes = cum.index.to_numpy(dtype=float)
    sign = np.sign(vals)
    idx = np.where(np.diff(sign) != 0)[0]
    if len(idx) == 0:
        return None
    i = idx[0]
    x0, x1, y0, y1 = strikes[i], strikes[i + 1], vals[i], vals[i + 1]
    if y1 == y0:
        return float(x0)
    return float(x0 - y0 * (x1 - x0) / (y1 - y0))


def _snap_path(ticker: str, metric: str) -> Path:
    return SNAPSHOTS / f"{ticker.upper()}_{metric}.parquet"


def save_snapshot(ticker: str, metric: str, by_strike: pd.Series) -> None:
    """Append the current per-strike exposure snapshot (timestamped)."""
    if by_strike is None or by_strike.empty:
        return
    path = _snap_path(ticker, metric)
    now = pd.Timestamp.utcnow()
    cur = by_strike.rename("value").reset_index()
    cur["ts"] = now
    if path.exists():
        prev = pd.read_parquet(path)
        # keep only the last few snapshots to bound file size
        keep_ts = sorted(prev["ts"].unique())[-8:]
        prev = prev[prev["ts"].isin(keep_ts)]
        cur = pd.concat([prev, cur], ignore_index=True)
    cur.to_parquet(path)


def level_changes(ticker: str, metric: str, by_strike: pd.Series) -> pd.Series:
    """Per-strike change vs the previous saved snapshot (NaN if none).

    Positive = exposure at that strike grew since last snapshot.
    """
    path = _snap_path(ticker, metric)
    if not path.exists():
        return pd.Series(index=by_strike.index, dtype=float)
    hist = pd.read_parquet(path)
    ts_sorted = sorted(hist["ts"].unique())
    if len(ts_sorted) < 1:
        return pd.Series(index=by_strike.index, dtype=float)
    prev = hist[hist["ts"] == ts_sorted[-1]].set_index("strike")["value"]
    return (by_strike - prev.reindex(by_strike.index)).reindex(by_strike.index)
