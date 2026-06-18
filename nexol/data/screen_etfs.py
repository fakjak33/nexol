"""One-time screen: rank master-list ETFs by average options volume, keep top 30%.

Slow (fetches near-term option volume per ETF), so run it occasionally and cache
the result to ``liquid_etfs.json``. The app reads that cache via
``universe.liquid_etfs()``.

Usage:
    .venv/Scripts/python -m nexol.data.screen_etfs            # full master list
    .venv/Scripts/python -m nexol.data.screen_etfs --limit 200 --top 0.30
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .universe import master_etf_tickers, _LIQUID_ETF_JSON


def _avg_options_volume(ticker: str, n_expiries: int = 3) -> float:
    """Sum of call+put volume over the nearest N expirations (0 if none)."""
    import yfinance as yf

    try:
        tk = yf.Ticker(ticker)
        exps = list(tk.options or [])[:n_expiries]
        total = 0.0
        for e in exps:
            oc = tk.option_chain(e)
            for df in (oc.calls, oc.puts):
                if "volume" in df:
                    total += float(df["volume"].fillna(0).sum())
        return total
    except Exception:
        return 0.0


def run(limit: int | None = None, top_frac: float = 0.30, pause: float = 0.1) -> dict:
    tickers = master_etf_tickers()
    if limit:
        tickers = tickers[:limit]
    scored = []
    for i, t in enumerate(tickers, 1):
        vol = _avg_options_volume(t)
        if vol > 0:
            scored.append({"ticker": t, "avg_options_volume": vol})
        if i % 25 == 0:
            print(f"  screened {i}/{len(tickers)} (kept {len(scored)})")
        time.sleep(pause)

    scored.sort(key=lambda d: d["avg_options_volume"], reverse=True)
    keep_n = max(1, int(len(scored) * top_frac))
    kept = scored[:keep_n]
    payload = {"top_frac": top_frac, "screened": len(tickers),
               "with_options": len(scored), "kept": len(kept), "etfs": kept}
    Path(_LIQUID_ETF_JSON).write_text(json.dumps(payload, indent=2))
    print(f"Kept top {top_frac:.0%}: {len(kept)} of {len(scored)} optionable ETFs "
          f"-> {_LIQUID_ETF_JSON.name}")
    return payload


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--top", type=float, default=0.30)
    args = ap.parse_args()
    run(limit=args.limit, top_frac=args.top)
