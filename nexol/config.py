"""Global config: theme (ported from Parallax), defaults, and conventions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_CACHE = PROJECT_ROOT / "data_cache"
SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"
DATA_CACHE.mkdir(exist_ok=True)
SNAPSHOTS.mkdir(exist_ok=True)

# --- Market conventions ----------------------------------------------------
TRADING_DAYS = 252
CONTRACT_MULTIPLIER = 100        # shares per option contract
DEFAULT_RATE = 0.05             # fallback risk-free rate if ^IRX unavailable

# Candle timeframes (yfinance interval, period) — intraday limited to ~60d.
TIMEFRAMES = {
    "15m": ("15m", "60d"),
    "Daily": ("1d", "2y"),
    "Weekly": ("1wk", "5y"),
}

# Trinity confluence tickers.
TRINITY = ["SPX", "SPY", "QQQ"]


# --- Theme (ported from Parallax: vintage mono, brutalist, retro palette) ---
@dataclass(frozen=True)
class Theme:
    bg: str = "#000000"
    panel: str = "#0b0b0b"
    grid: str = "#2c2c2c"
    border: str = "#ffffff"
    teal: str = "#2ec4b6"
    coral: str = "#ff5a3c"
    orange: str = "#ff8c2b"
    mustard: str = "#ffc857"
    mauve: str = "#c46b8b"
    mint: str = "#7bdcb5"
    navy: str = "#2a9bc4"
    text: str = "#ffffff"
    muted: str = "#b8b8b8"
    font_display: str = "'VT323', 'Share Tech Mono', 'Courier New', monospace"
    font_body: str = "'Share Tech Mono', 'VT323', 'Courier New', monospace"
    section_colors: tuple = ("#2ec4b6", "#ffc857", "#ff5a3c", "#c46b8b", "#2a9bc4", "#7bdcb5")
    # candles: white up/down per user request
    candle_up: str = "#ffffff"
    candle_down: str = "#7a7a7a"


THEME = Theme()

# Heatmap colorscales for net exposure (negative -> neutral -> positive).
# User choice: negative = red (coral), neutral = yellow, positive = green.
HEATMAP_SCALES = {
    "Coral→Yellow→Green": [[0.0, "#ff5a3c"], [0.5, "#ffc857"], [1.0, "#2ec4b6"]],
    "Yellow→Blue→Purple": [[0.0, "#ffc857"], [0.5, "#2a9bc4"], [1.0, "#c46b8b"]],
}
DEFAULT_HEATMAP_SCALE = "Coral→Yellow→Green"
