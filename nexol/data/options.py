"""Option-chain retrieval via yfinance, with a short-lived snapshot cache.

Free data caveat: yfinance option chains are delayed (~15 min) snapshots, not a
live trade feed. We fetch all (or the nearest N) expirations for a ticker and
return tidy calls/puts frames tagged with their expiry. Snapshots are cached to
parquet per (ticker, date-hour) so re-runs within the hour don't re-download.
"""

from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

from ..config import DATA_CACHE, DEFAULT_RATE
from .prices import clean_ticker

_CHAIN_COLS = ["strike", "lastPrice", "bid", "ask", "volume",
               "openInterest", "impliedVolatility"]


def get_spot(ticker: str) -> float:
    """Latest underlying price (fast path via yfinance fast_info)."""
    import yfinance as yf

    tk = yf.Ticker(clean_ticker(ticker))
    try:
        px = float(tk.fast_info["lastPrice"])
        if px > 0:
            return px
    except Exception:
        pass
    hist = tk.history(period="5d")
    if hist.empty:
        raise ValueError(f"No spot price for {ticker!r}.")
    return float(hist["Close"].iloc[-1])


def risk_free_rate() -> float:
    """Approx risk-free rate from ^IRX (13-week T-bill); fallback to default."""
    import yfinance as yf

    try:
        v = yf.Ticker("^IRX").fast_info["lastPrice"]
        if v and v > 0:
            return float(v) / 100.0
    except Exception:
        pass
    return DEFAULT_RATE


def _cache_path(ticker: str) -> Path:
    stamp = time.strftime("%Y%m%d_%H")
    return DATA_CACHE / f"chain_{ticker}_{stamp}.parquet"


def get_chain(ticker: str, max_expiries: int | None = 12,
              force_refresh: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (calls, puts) across expirations, each tagged with `expiry`.

    ``max_expiries`` limits how many chronological expirations to pull (None =
    all). Results cached per ticker per hour.
    """
    import yfinance as yf

    ticker = clean_ticker(ticker)
    path = _cache_path(ticker)
    if path.exists() and not force_refresh:
        cached = pd.read_parquet(path)
        return (cached[cached["kind"] == "call"].drop(columns="kind"),
                cached[cached["kind"] == "put"].drop(columns="kind"))

    tk = yf.Ticker(ticker)
    expiries = list(tk.options or [])
    if not expiries:
        raise ValueError(f"No options listed for {ticker!r}.")
    if max_expiries:
        expiries = expiries[:max_expiries]

    calls, puts = [], []
    for exp in expiries:
        try:
            oc = tk.option_chain(exp)
        except Exception:
            continue
        for df, bucket in ((oc.calls, calls), (oc.puts, puts)):
            d = df.copy()
            keep = [c for c in _CHAIN_COLS if c in d.columns]
            d = d[keep]
            d["expiry"] = pd.Timestamp(exp)
            bucket.append(d)
        time.sleep(0.05)

    calls_df = pd.concat(calls, ignore_index=True) if calls else pd.DataFrame(columns=_CHAIN_COLS + ["expiry"])
    puts_df = pd.concat(puts, ignore_index=True) if puts else pd.DataFrame(columns=_CHAIN_COLS + ["expiry"])

    cache = pd.concat([calls_df.assign(kind="call"), puts_df.assign(kind="put")], ignore_index=True)
    try:
        cache.to_parquet(path)
    except Exception:
        pass
    return calls_df, puts_df
