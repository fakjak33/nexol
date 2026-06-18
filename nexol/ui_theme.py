"""NEXOL theme: vintage grainy monospace, brutalist, retro palette.

Ported from Parallax with a bespoke Newton's-cradle logo and heatmap colorscale
helpers.
"""

from __future__ import annotations

import plotly.graph_objects as go

from .config import THEME, HEATMAP_SCALES, DEFAULT_HEATMAP_SCALE

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=VT323&family=Share+Tech+Mono&display=swap');

html, body, .stApp, [class*="css"],
input, button, select, textarea, .stMarkdown, p, label, span, div, td, th {{
    font-family: {THEME.font_body} !important;
}}
.stApp {{ background: {THEME.bg}; color: {THEME.text}; }}
.stApp, .stMarkdown, p, label, span, div {{ color: {THEME.text}; }}

/* CRT grain + scanlines */
.stApp::before {{
    content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 9999; opacity: 0.06;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}}
.stApp::after {{
    content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 9998; opacity: 0.35;
    background: repeating-linear-gradient(0deg, rgba(0,0,0,0) 0px, rgba(0,0,0,0) 2px, rgba(0,0,0,0.25) 3px, rgba(0,0,0,0) 4px);
}}

h1, h2, h3, h4 {{ font-family: {THEME.font_display}; color: #fff; letter-spacing: -0.01em; }}

.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div,
.stTextInput input, .stNumberInput input, div[data-baseweb="select"] {{
    border-radius: 0 !important; border: 2px solid {THEME.border} !important;
    background: {THEME.bg} !important; color: #fff !important; font-weight: 600;
}}
section[data-testid="stSidebar"] {{ background: {THEME.panel}; border-right: 2px solid {THEME.border}; }}
.stButton>button, .stDownloadButton>button {{
    border-radius: 0 !important; border: 2px solid {THEME.border} !important; background: {THEME.bg};
    color: #fff; font-family: {THEME.font_display}; font-weight: 700;
}}
.stButton>button:hover {{ background: linear-gradient(90deg, {THEME.teal}, {THEME.mustard}, {THEME.coral}); color:#000; }}
.parallax-sec {{
    font-family: {THEME.font_display}; font-size: 0.85rem; text-transform: uppercase;
    letter-spacing: 0.16em; margin: 0.4rem 0 0.2rem 0; padding: 0.2rem 0.5rem;
    border-left: 4px solid var(--sec, {THEME.teal});
}}
.stTabs [data-baseweb="tab-list"] {{ gap: 18px; border-bottom: 2px solid {THEME.border}; }}
.stTabs [data-baseweb="tab"] {{
    font-family: {THEME.font_display}; font-weight: 700; letter-spacing: 0.06em; color: {THEME.muted};
    background: {THEME.panel}; border: 2px solid {THEME.border}; border-bottom: none;
    border-radius: 0 !important; padding: 10px 22px;
}}
.stTabs [aria-selected="true"] {{ color: #000 !important; background: linear-gradient(120deg, {THEME.teal}, {THEME.mint}, {THEME.mustard}); }}
[data-testid="stMetric"] {{ border: 2px solid {THEME.border}; padding: 0.6rem; background: {THEME.panel}; }}
[data-testid="stMetricValue"] {{ color: #fff; font-family: {THEME.font_display}; }}
.stDataFrame {{ border: 2px solid {THEME.border}; }}
.parallax-tag {{ color: {THEME.muted}; font-size: 0.85rem; letter-spacing: 0.2em; text-transform: uppercase; }}
</style>
"""


def _logo_svg(size: int = 70) -> str:
    """Newton's-cradle mark: a support bar, five hanging palette-colored balls,
    the left ball swung out — abstract/modernist, transparent background."""
    balls = [THEME.coral, THEME.mustard, THEME.teal, THEME.mint, THEME.navy]
    pivots = [34, 50, 66, 82, 98]
    r = 8
    parts = [f'<rect x="14" y="7" width="92" height="5" fill="#ffffff"/>']  # support bar
    # swung-out left ball
    px0 = pivots[0]
    bx, by = 16, 46
    parts.append(f'<line x1="{px0}" y1="12" x2="{bx}" y2="{by}" stroke="{THEME.muted}" stroke-width="1.5"/>')
    parts.append(f'<circle cx="{bx}" cy="{by}" r="{r}" fill="{balls[0]}"/>')
    # four resting balls hang straight down, touching
    for i, px in enumerate(pivots[1:], start=1):
        parts.append(f'<line x1="{px}" y1="12" x2="{px}" y2="62" stroke="{THEME.muted}" stroke-width="1.5"/>')
        parts.append(f'<circle cx="{px}" cy="62" r="{r}" fill="{balls[i]}"/>')
    inner = "".join(parts)
    return (f'<svg width="{size}" height="{int(size*0.75)}" viewBox="0 0 120 80" '
            f'xmlns="http://www.w3.org/2000/svg" fill="none">{inner}</svg>')


BANNER = f"""
<div style="display:flex; align-items:center; gap:1rem; margin-bottom:0.3em;">
  <div style="line-height:0;">{_logo_svg(78)}</div>
  <div>
    <div style="font-family:{THEME.font_display}; font-size:4rem; letter-spacing:0.18em;
                color:#fff; line-height:1;">NEXOL</div>
    <div class="parallax-tag">options flow &amp; dealer exposure</div>
  </div>
</div>
"""


def section(label: str, idx: int = 0) -> str:
    cols = THEME.section_colors
    c1, c2 = cols[idx % len(cols)], cols[(idx + 1) % len(cols)]
    grad = f"linear-gradient(90deg, {c1}, {c2})"
    return (f'<div class="parallax-sec" style="--sec:{c1}; background:{grad}; '
            f'-webkit-background-clip:text; background-clip:text; '
            f'-webkit-text-fill-color:transparent;">{label}</div>')


def heat_colorscale(name: str = DEFAULT_HEATMAP_SCALE):
    return HEATMAP_SCALES.get(name, HEATMAP_SCALES[DEFAULT_HEATMAP_SCALE])


def style_fig(fig: go.Figure, height: int = 460) -> go.Figure:
    fig.update_layout(
        template="plotly_dark", height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Share Tech Mono, monospace", color=THEME.text, size=12),
        title_font=dict(family="VT323, monospace", size=20, color="#fff"),
        margin=dict(l=55, r=24, t=48, b=44),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor=THEME.grid, borderwidth=1),
        xaxis=dict(gridcolor=THEME.grid, linecolor=THEME.muted),
        yaxis=dict(gridcolor=THEME.grid, linecolor=THEME.muted),
    )
    return fig
