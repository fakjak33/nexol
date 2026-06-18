"""Selectable symbol universe: ~200 liquid optionable stocks + screened ETFs.

Stocks are a curated set of high-options-liquidity mid/large caps. ETFs come
from the master list screened by average options volume (top 30%), cached to
``liquid_etfs.json`` by ``screen_etfs.py``. If that cache is absent, a sensible
fallback list of the most liquid ETFs is used so the app still works.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_MASTER_CSV = _HERE / "etf_master_list.csv"
_LIQUID_ETF_JSON = _HERE / "liquid_etfs.json"

# Curated ~200 most options-liquid mid/large-cap US stocks.
STOCKS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "GOOG", "META", "TSLA", "AVGO", "AMD",
    "NFLX", "INTC", "MU", "QCOM", "TXN", "ADBE", "CRM", "ORCL", "CSCO", "IBM",
    "NOW", "PLTR", "SNOW", "PANW", "CRWD", "ZS", "DDOG", "NET", "SMCI", "ARM",
    "MRVL", "ON", "DELL", "HPQ", "WDC", "STX", "ANET", "APP", "UBER", "LYFT",
    "ABNB", "DASH", "SHOP", "SQ", "PYPL", "COIN", "HOOD", "SOFI", "AFRM", "MARA",
    "RIOT", "MSTR", "CLSK",
    "JPM", "BAC", "WFC", "C", "GS", "MS", "SCHW", "AXP", "BLK", "BX",
    "KKR", "V", "MA", "COF", "USB", "PNC", "TFC", "BK",
    "BRK-B", "UNH", "JNJ", "LLY", "PFE", "MRK", "ABBV", "ABT", "TMO", "DHR",
    "BMY", "AMGN", "GILD", "CVS", "CI", "HUM", "ISRG", "MDT", "VRTX", "REGN",
    "MRNA", "BIIB", "HCA",
    "WMT", "COST", "TGT", "HD", "LOW", "NKE", "SBUX", "MCD", "CMG", "BKNG",
    "KO", "PEP", "PG", "PM", "MO", "MDLZ", "CL", "KMB", "GIS", "EL",
    "DIS", "CMCSA", "T", "VZ", "TMUS", "CHTR", "WBD", "ROKU", "SPOT", "EA",
    "TTWO", "RBLX", "DKNG", "PINS", "SNAP",
    "XOM", "CVX", "COP", "SLB", "EOG", "MPC", "PSX", "VLO", "OXY", "HAL",
    "DVN", "FANG", "KMI", "WMB", "LNG",
    "BA", "CAT", "DE", "GE", "HON", "MMM", "LMT", "RTX", "NOC", "GD",
    "UPS", "FDX", "UNP", "CSX", "EMR", "ETN", "PH", "ITW", "GM", "F",
    "RIVN", "LCID", "NIO", "TM",
    "LIN", "APD", "SHW", "FCX", "NEM", "NUE", "DOW", "DD", "ECL",
    "NEE", "DUK", "SO", "D", "AEP", "EXC", "SRE",
    "AMT", "PLD", "EQIX", "CCI", "SPG", "O", "PSA", "WELL", "DLR",
    "ACN", "INTU", "AMAT", "LRCX", "KLAC", "ADI", "SNPS", "CDNS", "FTNT", "WDAY",
    "TEAM", "DOCU", "TWLO", "OKTA", "MDB", "CFLT", "GTLB", "U", "PATH",
    "GME", "AMC", "CVNA", "CHWY", "ETSY", "W", "BABA", "PDD", "JD", "NTES",
    "TSM", "ASML", "SE", "MELI", "GLOB",
]

# Fallback liquid ETFs if the screen hasn't been run.
_FALLBACK_ETFS = [
    "SPY", "QQQ", "IWM", "DIA", "TLT", "HYG", "LQD", "GLD", "SLV", "USO",
    "UNG", "XLE", "XLF", "XLK", "XLV", "XLI", "XLP", "XLY", "XLU", "XLB",
    "XLRE", "XLC", "SMH", "SOXX", "ARKK", "EEM", "EFA", "FXI", "EWZ", "VXX",
    "UVXY", "SQQQ", "TQQQ", "SPXL", "KRE", "XBI", "GDX", "XOP", "XRT", "IBIT",
]


def _is_category_header(ticker: str, name: str) -> bool:
    if name.strip():
        return False
    t = ticker.strip()
    return bool(t) and (len(t) > 5 or any(c in t for c in " -(/"))


def master_etf_tickers() -> list[str]:
    """All tickers from the master ETF CSV (excludes category headers)."""
    out: list[str] = []
    if not _MASTER_CSV.exists():
        return out
    with _MASTER_CSV.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.reader(fh):
            if not row or not row[0].strip():
                continue
            ticker = row[0].strip()
            name = row[1].strip() if len(row) > 1 else ""
            if ticker.lower() == "ticker" or _is_category_header(ticker, name):
                continue
            out.append(ticker.upper())
    return list(dict.fromkeys(out))


def liquid_etfs() -> list[str]:
    """Screened top-30%-by-options-volume ETFs, or the fallback list."""
    if _LIQUID_ETF_JSON.exists():
        try:
            data = json.loads(_LIQUID_ETF_JSON.read_text())
            tickers = [d["ticker"] for d in data.get("etfs", [])]
            if tickers:
                return tickers
        except Exception:
            pass
    return _FALLBACK_ETFS


def all_symbols() -> dict[str, list[str]]:
    """Grouped selectable universe for the UI."""
    return {"Stocks": STOCKS, "ETFs (screened)": liquid_etfs()}
