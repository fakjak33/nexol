"""Underlying price candles via yfinance (15m / daily / weekly) + ticker hygiene."""

from __future__ import annotations

import re

import pandas as pd

from ..config import TIMEFRAMES

_TICKER_RE = re.compile(r"[^A-Z0-9.\-^=]")


def clean_ticker(ticker: str) -> str:
    """Uppercase & whitelist ticker chars (blocks junk / path traversal)."""
    t = _TICKER_RE.sub("", str(ticker).upper())[:15]
    t = re.sub(r"\.+", ".", t).strip(".")
    if not t or t.strip("-^=") == "":
        raise ValueError(f"Invalid ticker: {ticker!r}")
    return t


def get_candles(ticker: str, timeframe: str = "Daily") -> pd.DataFrame:
    """Return OHLCV candles for a timeframe key in TIMEFRAMES.

    Columns: open, high, low, close, volume; tz-naive DatetimeIndex.
    """
    import yfinance as yf

    ticker = clean_ticker(ticker)
    interval, period = TIMEFRAMES.get(timeframe, TIMEFRAMES["Daily"])
    raw = yf.download(ticker, interval=interval, period=period, auto_adjust=False,
                      progress=False, threads=False)
    if raw is None or raw.empty:
        raise ValueError(f"No candles for {ticker!r} ({timeframe}).")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw = raw.rename(columns=str.lower)
    cols = [c for c in ["open", "high", "low", "close", "volume"] if c in raw.columns]
    out = raw[cols].copy()
    idx = pd.to_datetime(out.index)
    try:
        idx = idx.tz_localize(None)
    except (TypeError, AttributeError):
        idx = idx.tz_convert(None)
    out.index = idx
    out.index.name = "date"
    return out.dropna(how="any")
