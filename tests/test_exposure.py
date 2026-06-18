import numpy as np
import pandas as pd

from nexol.greeks import exposure as exp
from nexol.greeks.surface import clean_iv
from nexol.levels import atlas
from nexol.ui_theme import heat_colorscale


def _toy_chain():
    asof = pd.Timestamp("2024-01-01")
    expiry = pd.Timestamp("2024-02-01")
    calls = pd.DataFrame({"strike": [90, 100, 110], "openInterest": [100, 500, 200],
                          "impliedVolatility": [0.25, 0.20, 0.22],
                          "expiry": [expiry] * 3})
    puts = pd.DataFrame({"strike": [90, 100, 110], "openInterest": [300, 400, 150],
                         "impliedVolatility": [0.28, 0.21, 0.23],
                         "expiry": [expiry] * 3})
    return calls, puts, 100.0, 0.05, asof


def test_compute_exposure_shape():
    calls, puts, spot, r, asof = _toy_chain()
    e = exp.compute_exposure(calls, puts, spot, r, asof)
    assert set(["expiry", "strike", "gex", "vex"]).issubset(e.columns)
    assert len(e) == 3  # 3 strikes
    assert np.isfinite(e["gex"]).all() and np.isfinite(e["vex"]).all()


def test_call_leg_positive_put_leg_negative():
    # pure call OI -> positive GEX; pure put OI -> negative GEX
    asof = pd.Timestamp("2024-01-01"); expiry = pd.Timestamp("2024-02-01")
    calls = pd.DataFrame({"strike": [100], "openInterest": [1000],
                          "impliedVolatility": [0.2], "expiry": [expiry]})
    puts = pd.DataFrame({"strike": [100], "openInterest": [0],
                         "impliedVolatility": [0.2], "expiry": [expiry]})
    e = exp.compute_exposure(calls, puts, 100.0, 0.05, asof)
    assert e["gex"].iloc[0] > 0
    puts2 = pd.DataFrame({"strike": [100], "openInterest": [1000],
                          "impliedVolatility": [0.2], "expiry": [expiry]})
    calls2 = pd.DataFrame({"strike": [100], "openInterest": [0],
                           "impliedVolatility": [0.2], "expiry": [expiry]})
    e2 = exp.compute_exposure(calls2, puts2, 100.0, 0.05, asof)
    assert e2["gex"].iloc[0] < 0


def test_heatmap_pivot():
    calls, puts, spot, r, asof = _toy_chain()
    e = exp.compute_exposure(calls, puts, spot, r, asof)
    mat = exp.to_heatmap(e, "gex")
    assert mat.shape[0] == 3  # strikes as rows
    assert list(mat.index) == sorted(mat.index, reverse=True)  # strikes descending


def test_atlas_key_levels():
    s = pd.Series({90: -500.0, 100: 800.0, 110: -100.0})
    lv = atlas.key_levels(s)
    assert lv["call_wall"] == 100.0   # largest positive
    assert lv["put_wall"] == 90.0     # most negative


def test_colorscale_endpoints():
    cs = heat_colorscale("Coral→Yellow→Green")
    assert cs[0][1] == "#ff5a3c"   # negative = coral/red
    assert cs[-1][1] == "#2ec4b6"  # positive = green/teal


def test_clean_iv_fills_bad_values():
    df = pd.DataFrame({"strike": [90, 100, 110], "impliedVolatility": [0.0, np.nan, 5.5]})
    iv = clean_iv(df, 100.0)
    assert (iv > 0).all() and (iv <= 3.0).all()
