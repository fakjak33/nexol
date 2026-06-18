# NEXOL — Options Flow & Dealer Exposure

> Dealer gamma/vega exposure heatmaps and Atlas-style dynamic chart levels for
> equities & ETFs. Vintage-terminal aesthetic. Built on **free** data.

## Features
- **Heatseeker**: dealer **GEX/VEX** heatmaps (strike × expiration) computed from
  option open interest + Black-Scholes greeks on a cleaned IV surface.
- **Atlas levels**: gamma-flip (zero-gamma pivot), call wall, put wall drawn on
  **white candle** charts (15m / daily / weekly). Level opacity/width reflects
  whether exposure is growing vs the last snapshot.
- **Trinity**: SPX / SPY / QQQ exposure side-by-side for confluence.
- ~200 liquid optionable stocks + ETFs screened from the master list by options
  volume (top 30%).

## Quick start
```bash
.venv/Scripts/python -m streamlit run app.py
```
Open http://localhost:8501.

## Screen the ETF universe (optional, slow; cached)
```bash
.venv/Scripts/python -m nexol.data.screen_etfs --top 0.30
```
Writes `nexol/data/liquid_etfs.json`. Until run, a built-in liquid-ETF list is used.

## Tests
```bash
.venv/Scripts/python -m pytest tests/ -q
```

## Conventions
- **GEX** = (call_gamma·callOI − put_gamma·putOI) · spot² · 0.01 · 100; positive ⇒
  dealers long gamma (vol-suppressive). **VEX** = net dealer vega.

## Free-data limitations (honest)
- yfinance option chains are **delayed (~15 min) snapshots**, not a live feed.
- **No trade-by-trade options time & sales for free** → a true buy/sell flow
  monitor (bid/ask classification, spread detection) isn't possible yet. Exposure
  is open-interest based. A pluggable feed interface is the path to add a paid feed
  (Polygon/Theta) later for real flow.
- Intraday GEX-change shading accumulates as you refresh (snapshots saved locally).
- SPX free option data is unreliable; Trinity falls back to SPY when needed.

## Disclaimer
Research/education only. Not investment advice. Data may be delayed or inaccurate.
