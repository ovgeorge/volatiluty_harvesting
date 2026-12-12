"""Measures M1..M5 and diagnostics from minisim rows (patched JSON output) and the driving price path.

Definitions (p external price, coin0 numeraire, V = x0 + x1 p, V0 = value at row 0):
 M1  net virtual price growth        xcp_real / xcp_real(0)      (field xcp_real; minisim's "profit"+1)
 M2  gross fee counter               xcp_profit                  (minisim "xcp")
 M3  marked LP vs fee-less CP        V / (V0 sqrt(p/p0))
 M4  LP vs HODL                      V / (0.5 V0 + 0.5 V0 p/p0)
 M5  LP vs rebalanced 50/50 (5 bp)   V / (V0 * B_rule), one per rule in the benchmark family
Everything is stored as natural-log growth (ln M*).  *_u columns divide by RV8_total = RV/8 of the whole path.
All measures are evaluated only at recorded rows (the rows minisim wrote).
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

DEPTH_TABLE = os.path.join(os.path.dirname(__file__), "data", "depth_table.csv")
_depth_cache = {}


def realized_variance(price):
    r = np.diff(np.log(np.asarray(price, float)))
    return float(np.sum(r * r))


def cum_rv(price):
    r = np.diff(np.log(np.asarray(price, float)))
    return np.concatenate([[0.0], np.cumsum(r * r)])


def kappa_of(f, sigma):
    eta = np.sqrt(2.0) * f / sigma
    return eta / (1.0 + eta)


def daily_reference(price, f, step_s, rows_i):
    """Cumulative sum over 24h blocks of kappa(f, sigma_block) * RV_block / 8, evaluated at row indices.
    sigma_block = sqrt(RV_block / steps_in_block); the block containing the row uses the part observed so far."""
    price = np.asarray(price, float)
    r = np.diff(np.log(price))
    B = int(round(86400 / step_s))
    n = len(r)
    nb = -(-n // B)
    rv2 = r * r
    csum = np.concatenate([[0.0], np.cumsum(rv2)])
    rows_i = np.asarray(rows_i, np.int64)
    # a row at index i has observed returns 1..i  (r index 0..i-1)
    blk = np.minimum(rows_i // B, nb - 1) if len(rows_i) else rows_i
    # contribution of complete blocks before blk
    starts = np.arange(nb) * B
    ends = np.minimum(starts + B, n)
    rv_b = csum[ends] - csum[starts]
    sg_b = np.sqrt(rv_b / (ends - starts))
    contrib = kappa_of(f, np.where(sg_b > 0, sg_b, np.nan)) * rv_b / 8.0
    contrib = np.nan_to_num(contrib)
    cc = np.concatenate([[0.0], np.cumsum(contrib)])
    out = np.empty(len(rows_i))
    for k, (i, b) in enumerate(zip(rows_i, blk)):
        s0 = b * B
        if i <= s0 and b > 0 and i == s0:
            out[k] = cc[b]
            continue
        steps = i - s0
        if steps <= 0:
            out[k] = cc[b]
            continue
        rv = csum[i] - csum[s0]
        sg = np.sqrt(rv / steps)
        out[k] = cc[b] + (kappa_of(f, sg) * rv / 8.0 if sg > 0 else 0.0)
    return out


def depth_function(A):
    """c(|z|) for a curve with stableswap A (np.nan -> constant product, c = 1)."""
    if A is None or (isinstance(A, float) and np.isnan(A)):
        return lambda z: np.ones_like(np.asarray(z, float))
    key = float(A)
    if key not in _depth_cache:
        if not os.path.exists(DEPTH_TABLE):
            _depth_cache[key] = None
        else:
            d = pd.read_csv(DEPTH_TABLE)
            d = d[(d.A == key)].sort_values("z")
            _depth_cache[key] = (d.z.values, d.c.values) if len(d) else None
    tab = _depth_cache[key]
    if tab is None:
        return lambda z: np.full_like(np.asarray(z, float), np.nan)
    zz, cc = tab
    return lambda z: np.interp(np.abs(z), zz[zz >= 0], cc[zz >= 0])


def compute(rows: pd.DataFrame, price, bench: dict, step_s=12, A=None, with_units=True):
    """rows: patched-minisim output rows for one run (all recorded points).  Returns a DataFrame."""
    price = np.asarray(price, float)
    idx = rows["i"].values.astype(np.int64)
    p = rows["p"].values
    p0 = price[0]
    assert np.allclose(p, price[idx], rtol=0, atol=0) or np.allclose(p, price[idx], rtol=1e-15), "row price != path price"
    V = rows["x0"].values + rows["x1"].values * p
    V0 = V[0]
    rvc = cum_rv(price)
    RV_total = rvc[-1]
    RV8 = RV_total / 8.0
    out = pd.DataFrame({"i": idx, "t": rows["t"].values})
    out["rv_cum"] = rvc[idx]
    out["x_net"] = np.log(p / p0)
    out["lnM1"] = np.log(rows["xcp_real"].values)
    out["lnM2"] = np.log(rows["xcp_profit"].values)
    out["lnM3"] = np.log(V / (V0 * np.sqrt(p / p0)))
    out["lnM4"] = np.log(V / (0.5 * V0 + 0.5 * V0 * p / p0))
    for lab, b in bench.items():
        out["lnM5_" + lab] = np.log(V / V0 / b)
    dt = (rows["t"].values - rows["t"].values[0]).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        out["turnover"] = rows["notional"].values / V
        out["turnover_V0"] = rows["notional"].values / V0
        out["mean_abs_dev"] = rows["int_dev"].values / dt           # time-average |ln(p/s)|
        out["mean_fee"] = rows["int_fee"].values / dt
    out["n_trades"] = rows["n_trades"].values
    out["n_moves"] = rows["n_moves"].values
    out["abs_move"] = rows["abs_move"].values
    out["max_trade_notional"] = rows["max_trade_notional"].values
    out["donation_log"] = rows["ln_boost"].values
    out["z"] = np.log(p / rows["s"].values)                      # ln(p/price_scale)
    out["z_cp"] = np.log(p * rows["x1"].values / rows["x0"].values)  # ln(p/q), q = x0/x1 (the pool price for constant product only)
    out["V_over_V0"] = V / V0
    # reference estimates
    n = len(price) - 1
    sig = np.sqrt(RV_total / n) if n > 0 else np.nan
    out["rv8_total"] = RV8
    out["rv8_cum"] = rvc[idx] / 8.0
    out["sigma_step"] = sig
    f = out["mean_fee"].values
    with np.errstate(divide="ignore", invalid="ignore"):
        kap = kappa_of(f, sig)
        out["kappa_window"] = kap
        out["ref_kappa_window"] = kap * out["rv8_cum"]
        # causal sigma to date for the "to date" version
        sig_to_date = np.sqrt(rvc[idx] / np.maximum(idx, 1))
        out["ref_kappa_todate"] = kappa_of(f, sig_to_date) * out["rv8_cum"]
    fval = float(np.nanmedian(f[1:])) if len(f) > 1 else np.nan
    out["ref_kappa_daily"] = daily_reference(price, fval, step_s, idx) if np.isfinite(fval) else np.nan
    cfun = depth_function(A)
    cz = cfun(out["z"].values)
    out["c_local"] = cz
    out["c_bar"] = np.cumsum(cz) / np.arange(1, len(cz) + 1)        # mean over recorded rows to date
    out["ref_c_kappa_window"] = out["c_bar"] * out["ref_kappa_window"]
    if with_units:
        for c in [c for c in out.columns if c.startswith("lnM") or c.startswith("ref_")]:
            out[c + "_u"] = out[c] / RV8
    return out
