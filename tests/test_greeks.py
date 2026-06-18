import numpy as np

from nexol.greeks import blackscholes as bs


def test_atm_call_delta_near_half():
    # ATM, short maturity → call delta ≈ 0.5
    d = bs.delta(100, 100, 0.25, 0.0, 0.20, call=True)
    assert 0.45 < float(d) < 0.60


def test_put_call_delta_relationship():
    cd = bs.delta(100, 100, 0.5, 0.01, 0.25, call=True)
    pd_ = bs.delta(100, 100, 0.5, 0.01, 0.25, call=False)
    assert abs(float(cd) - float(pd_) - 1.0) < 0.05  # call - put delta ≈ 1


def test_gamma_vega_positive():
    g = bs.gamma(100, 100, 0.5, 0.01, 0.2)
    v = bs.vega(100, 100, 0.5, 0.01, 0.2)
    assert float(g) > 0 and float(v) > 0


def test_gamma_peaks_atm():
    g_atm = float(bs.gamma(100, 100, 0.5, 0.0, 0.2))
    g_otm = float(bs.gamma(100, 130, 0.5, 0.0, 0.2))
    assert g_atm > g_otm
