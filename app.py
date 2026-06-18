"""NEXOL — Streamlit dashboard.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from nexol.config import THEME, TIMEFRAMES, TRINITY, HEATMAP_SCALES, DEFAULT_HEATMAP_SCALE
from nexol.data import options as opt
from nexol.data import prices as px
from nexol.data.universe import all_symbols
from nexol.greeks import exposure as exp
from nexol.levels import atlas
from nexol.auth import require_password
from nexol.ui_theme import CSS, BANNER, section, heat_colorscale, style_fig

st.set_page_config(page_title="NEXOL // options flow", layout="wide", page_icon="◍")
st.markdown(CSS, unsafe_allow_html=True)
require_password()
st.markdown(BANNER, unsafe_allow_html=True)

HELP = {
    "metric": "GEX = dealer gamma exposure (vol-suppressive when positive). VEX = dealer vega exposure. Computed from open interest + Black-Scholes greeks on the option chain.",
    "expiries": "How many chronological expirations to pull. More = fuller picture but slower (free data).",
    "scale": "Heatmap color scale for net exposure (negative → neutral → positive).",
    "timeframe": "Underlying candle frequency. Intraday (15m) limited to ~60 days by the free feed.",
    "atlas": "Key levels from dealer gamma: the gamma-flip (zero-gamma pivot), call wall (largest +GEX), and put wall (largest −GEX). Line opacity/width grows when a level's exposure is increasing vs the last snapshot.",
    "data": "Free data: yfinance option-chain snapshots (delayed ~15 min). Exposure uses open interest; greeks are computed via Black-Scholes with a cleaned IV surface.",
}


@st.cache_data(show_spinner=False, ttl=900)
def load_chain(ticker, max_exp):
    calls, puts = opt.get_chain(ticker, max_expiries=max_exp)
    spot = opt.get_spot(ticker)
    rate = opt.risk_free_rate()
    return calls, puts, spot, rate


@st.cache_data(show_spinner=False, ttl=900)
def load_candles(ticker, tf):
    return px.get_candles(ticker, tf)


def compute(ticker, max_exp):
    calls, puts, spot, rate = load_chain(ticker, max_exp)
    asof = pd.Timestamp.utcnow().tz_localize(None)
    exposure = exp.compute_exposure(calls, puts, spot, rate, asof)
    return exposure, spot


def heatmap_fig(exposure, metric, scale_name, title):
    mat = exp.to_heatmap(exposure, metric=metric)
    if mat.empty:
        return None
    z = mat.to_numpy(dtype=float)
    zmax = np.nanmax(np.abs(z)) or 1.0
    fig = go.Figure(go.Heatmap(
        z=z, x=[pd.Timestamp(c).strftime("%Y-%m-%d") for c in mat.columns],
        y=[f"{s:g}" for s in mat.index], colorscale=heat_colorscale(scale_name),
        zmid=0, zmin=-zmax, zmax=zmax, colorbar=dict(title=metric.upper())))
    fig.update_layout(title=title, xaxis_title="expiration", yaxis_title="strike")
    return style_fig(fig, height=560)


def candle_with_atlas(ticker, tf, exposure, spot):
    candles = load_candles(ticker, tf)
    fig = go.Figure(go.Candlestick(
        x=candles.index, open=candles["open"], high=candles["high"],
        low=candles["low"], close=candles["close"], name=ticker,
        increasing=dict(line=dict(color=THEME.candle_up), fillcolor=THEME.candle_up),
        decreasing=dict(line=dict(color=THEME.candle_down), fillcolor=THEME.candle_down)))

    gex_by_strike = exp.by_strike(exposure, "gex")
    atlas.save_snapshot(ticker, "gex", gex_by_strike)
    changes = atlas.level_changes(ticker, "gex", gex_by_strike)
    lv = atlas.key_levels(gex_by_strike)

    def hline(price, color, label, weight=1.0):
        if price is None:
            return
        chg = changes.get(price, np.nan) if hasattr(changes, "get") else np.nan
        # opacity grows when exposure increasing; fades when decreasing
        opacity = 0.85 if (pd.isna(chg) or chg >= 0) else 0.4
        width = max(1.0, min(4.0, 1.0 + 2.5 * weight))
        fig.add_hline(y=price, line=dict(color=color, width=width), opacity=opacity,
                      annotation_text=label, annotation_position="right")

    if lv["call_wall"]:
        hline(lv["call_wall"], THEME.teal, f"Call wall {lv['call_wall']:g}", 1.0)
    if lv["put_wall"]:
        hline(lv["put_wall"], THEME.coral, f"Put wall {lv['put_wall']:g}", 1.0)
    if lv["flip"]:
        hline(round(lv["flip"], 2), THEME.mustard, f"Gamma flip {lv['flip']:.1f}", 0.6)
    fig.update_layout(title=f"{ticker} — {tf} candles + Atlas levels",
                      xaxis_rangeslider_visible=False)
    return style_fig(fig, height=560), lv


# ----------------------------------------------------------------------------
def sidebar():
    cfg = {}
    st.sidebar.markdown(section("Symbol", 0), unsafe_allow_html=True)
    groups = all_symbols()
    grp = st.sidebar.selectbox("Group", list(groups))
    cfg["ticker"] = st.sidebar.selectbox("Ticker", groups[grp])
    custom = st.sidebar.text_input("Or type a ticker", "")
    if custom.strip():
        cfg["ticker"] = custom.strip().upper()

    st.sidebar.markdown(section("Exposure", 1), unsafe_allow_html=True)
    cfg["metric"] = st.sidebar.radio("Metric", ["gex", "vex"],
                                     format_func=str.upper, help=HELP["metric"])
    cfg["max_exp"] = int(st.sidebar.number_input("Expirations", 1, 30, 12, help=HELP["expiries"]))
    cfg["scale"] = st.sidebar.selectbox("Heatmap colors", list(HEATMAP_SCALES),
                                        index=list(HEATMAP_SCALES).index(DEFAULT_HEATMAP_SCALE),
                                        help=HELP["scale"])

    st.sidebar.markdown(section("Chart", 2), unsafe_allow_html=True)
    cfg["tf"] = st.sidebar.selectbox("Candles", list(TIMEFRAMES), index=1, help=HELP["timeframe"])
    st.sidebar.caption(HELP["data"])
    return cfg


def main():
    cfg = sidebar()
    ticker = cfg["ticker"]
    tab_heat, tab_trinity, tab_about = st.tabs(["HEATSEEKER", "TRINITY", "ABOUT"])

    with tab_heat:
        try:
            exposure, spot = compute(ticker, cfg["max_exp"])
        except Exception as e:
            st.error(f"Could not load options for {ticker}: {e}")
            return
        if exposure.empty:
            st.warning(f"No option data available for {ticker}.")
            return
        st.markdown(section(f"{ticker} dealer {cfg['metric'].upper()} — spot {spot:.2f}", 0),
                    unsafe_allow_html=True)
        hm = heatmap_fig(exposure, cfg["metric"], cfg["scale"],
                         f"{ticker} {cfg['metric'].upper()} (strike × expiration)")
        if hm:
            st.plotly_chart(hm, use_container_width=True)

        st.markdown(section("Atlas chart levels", 1), unsafe_allow_html=True)
        st.caption(HELP["atlas"])
        try:
            cfig, lv = candle_with_atlas(ticker, cfg["tf"], exposure, spot)
            st.plotly_chart(cfig, use_container_width=True)
            c1, c2, c3 = st.columns(3)
            c1.metric("Gamma flip", f"{lv['flip']:.1f}" if lv["flip"] else "—")
            c2.metric("Call wall", f"{lv['call_wall']:g}" if lv["call_wall"] else "—")
            c3.metric("Put wall", f"{lv['put_wall']:g}" if lv["put_wall"] else "—")
        except Exception as e:
            st.error(f"Chart error: {e}")

    with tab_trinity:
        st.markdown(section("Trinity confluence — SPX / SPY / QQQ", 0), unsafe_allow_html=True)
        st.caption("Side-by-side dealer exposure. SPX free data is unreliable; it "
                   "falls back to SPY if unavailable.")
        cols = st.columns(3)
        for col, sym in zip(cols, TRINITY):
            with col:
                use = sym
                try:
                    exposure, spot = compute(use, cfg["max_exp"])
                    if exposure.empty and sym == "SPX":
                        use = "SPY"
                        exposure, spot = compute(use, cfg["max_exp"])
                    st.markdown(f"**{use}** · {spot:.2f}")
                    hm = heatmap_fig(exposure, cfg["metric"], cfg["scale"],
                                     f"{use} {cfg['metric'].upper()}")
                    if hm:
                        st.plotly_chart(hm, use_container_width=True)
                except Exception as e:
                    st.warning(f"{sym}: {e}")

    with tab_about:
        st.markdown(section("About NEXOL", 0), unsafe_allow_html=True)
        st.markdown(
            "- **HEATSEEKER**: dealer GEX/VEX heatmaps (strike × expiration) + Atlas "
            "chart levels (gamma flip, call/put walls) on white candles.\n"
            "- **TRINITY**: SPX/SPY/QQQ exposure side-by-side for confluence.\n\n"
            f"{HELP['data']}\n\n"
            "**Conventions**: GEX = (call_gamma·callOI − put_gamma·putOI)·spot²·0.01·100; "
            "positive = dealers long gamma (vol-suppressive). VEX = net dealer vega.\n\n"
            "**Free-data limits**: no live trade-by-trade feed, so a true buy/sell flow "
            "monitor isn't possible yet — exposure uses open interest. Intraday GEX-change "
            "shading builds up as snapshots accumulate across refreshes.")


if __name__ == "__main__":
    main()
