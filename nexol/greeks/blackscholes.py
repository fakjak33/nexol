"""Black-Scholes greeks (vectorized, numpy/pandas friendly).

Used to compute per-contract delta/gamma/vega/theta from the chain's implied
volatility, the spot price, time to expiry, and a risk-free rate. These feed
the dealer gamma/vega exposure (GEX/VEX) calculations.

Conventions:
- T is in years; sigma is annualized implied vol (decimal, e.g. 0.20).
- gamma is per $1 move; vega is per 1.00 (100%) vol change (divide by 100 for
  per-1-vol-point); theta is per year (divide by 365 for per-day).
"""

from __future__ import annotations

import numpy as np
from scipy.stats import norm


def _d1_d2(S, K, T, r, sigma):
    S, K, T, sigma = map(np.asarray, (S, K, T, sigma))
    T = np.maximum(T, 1e-9)
    sigma = np.maximum(sigma, 1e-9)
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return d1, d2


def delta(S, K, T, r, sigma, call=True):
    d1, _ = _d1_d2(S, K, T, r, sigma)
    return np.where(call, norm.cdf(d1), norm.cdf(d1) - 1.0)


def gamma(S, K, T, r, sigma):
    """Same for calls and puts. Per $1 underlying move."""
    d1, _ = _d1_d2(S, K, T, r, sigma)
    S = np.asarray(S); T = np.maximum(np.asarray(T), 1e-9); sigma = np.maximum(np.asarray(sigma), 1e-9)
    return norm.pdf(d1) / (S * sigma * np.sqrt(T))


def vega(S, K, T, r, sigma):
    """Per 1.00 (100%) change in vol. Same for calls and puts."""
    d1, _ = _d1_d2(S, K, T, r, sigma)
    S = np.asarray(S); T = np.maximum(np.asarray(T), 1e-9)
    return S * norm.pdf(d1) * np.sqrt(T)


def theta(S, K, T, r, sigma, call=True):
    """Per year. Divide by 365 for per-calendar-day."""
    d1, d2 = _d1_d2(S, K, T, r, sigma)
    S = np.asarray(S); K = np.asarray(K); T = np.maximum(np.asarray(T), 1e-9)
    sigma = np.maximum(np.asarray(sigma), 1e-9)
    term1 = -(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T))
    term2 = r * K * np.exp(-r * T)
    return np.where(call, term1 - term2 * norm.cdf(d2), term1 + term2 * norm.cdf(-d2))
