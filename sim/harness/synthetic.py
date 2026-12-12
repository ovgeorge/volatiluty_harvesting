"""Synthetic log-return generators (12-second grid by default).  Each returns an array of n log returns."""
from __future__ import annotations
import numpy as np

SEC_YEAR = 365.0 * 86400.0


def step_sigma(annual_vol, step_s=12):
    return annual_vol * np.sqrt(step_s / SEC_YEAR)


def random_walk_returns(n, annual_vol, rng, step_s=12):
    return rng.normal(0.0, step_sigma(annual_vol, step_s), n)


def ou_returns(n, half_life_steps, sigma_step, rng):
    """Returns of an Ornstein-Uhlenbeck log price X_i = phi X_{i-1} + eps_i, phi = 2^(-1/half_life_steps).
    eps variance chosen so that the per-step variance of the *returns* equals sigma_step^2 exactly
    (Var r = 2 sigma_eps^2/(1+phi)).  X_0 is drawn from the stationary law; the path is X_i - X_0."""
    phi = 0.5 ** (1.0 / half_life_steps)
    s_eps = sigma_step * np.sqrt((1 + phi) / 2.0)
    eps = rng.normal(0.0, s_eps, n + 1)
    x0 = rng.normal(0.0, s_eps / np.sqrt(1 - phi ** 2))
    # AR(1) filter; vectorised through scipy
    from scipy.signal import lfilter
    zi = np.array([phi * x0])
    x, _ = lfilter([1.0], [1.0, -phi], eps[1:], zi=zi)
    X = np.concatenate([[x0], x])
    return np.diff(X)


def trend_returns(n, sigma_step, q, rho, rng, block_steps=300):
    """r_i = m_k/block_steps + sigma_step eps_i with the hourly drift m_k (k = hour of step i) following
    an AR(1): m_k = rho m_{k-1} + sqrt(1-rho^2) q sigma_step sqrt(block_steps) eta_k.  q is the standard deviation of the
    hourly drift in units of the hourly noise std sigma_step*sqrt(block_steps).  Positive autocorrelation of hourly returns
    ~ q^2 rho/(1+q^2) at lag 1 block."""
    nb = -(-n // block_steps)
    from scipy.signal import lfilter
    sd_m = q * sigma_step * np.sqrt(block_steps)
    eta = rng.normal(0.0, sd_m * np.sqrt(1 - rho ** 2), nb)
    m0 = rng.normal(0.0, sd_m)
    m, _ = lfilter([1.0], [1.0, -rho], eta, zi=np.array([rho * m0]))
    drift = np.repeat(m, block_steps)[:n] / block_steps
    return drift + rng.normal(0.0, sigma_step, n)


def sv_returns(n, annual_vol, vol_of_vol, half_life_steps, rng, step_s=12):
    """Random walk with stochastic volatility: ln sigma_i = ln sigma_bar - v^2/2 + OU (half-life, stationary std v), so that
    E sigma^2 = sigma_bar^2.  r_i = sigma_i eps_i: no autocorrelation in r, strong clustering in |r|."""
    phi = 0.5 ** (1.0 / half_life_steps)
    from scipy.signal import lfilter
    s_eta = vol_of_vol * np.sqrt(1 - phi ** 2)
    x0 = rng.normal(0.0, vol_of_vol)
    x, _ = lfilter([1.0], [1.0, -phi], rng.normal(0.0, s_eta, n), zi=np.array([phi * x0]))
    sig = step_sigma(annual_vol, step_s) * np.exp(x - vol_of_vol ** 2)   # E exp(2x - 2v^2) = 1 for stationary var v^2
    return sig * rng.normal(0.0, 1.0, n)


def to_price(p0, r):
    out = np.empty(len(r) + 1); out[0] = p0
    out[1:] = p0 * np.exp(np.cumsum(r))
    return out
