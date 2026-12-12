"""Shared helpers for the pool-lifetime replay study (paths, windows, parameter sets, price series)."""
from __future__ import annotations
import json, os, sys
import numpy as np
import pandas as pd

ROOT = os.environ.get("VH_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNS = f"{ROOT}/runs"
ON = f"{ROOT}/onchain"
MK = f"{ROOT}/market"
sys.path.insert(0, f"{ROOT}/sim/harness")

POOLS = ["wbtc_v21", "cbbtc_v21", "tbtc_v21", "wbtc_v3", "cbbtc_v3", "tbtc_v3"]
LEGACY = POOLS[:3]
MAY26 = POOLS[3:]
WRAPPER_SERIES = {"wbtc": "wbtc_crvusd_12s", "cbbtc": "cbbtc_crvusd_12s", "tbtc": "tbtc_crvusd_12s"}
BTC = "btc_usd_12s"
DRIVERS = ["wrapper", "btc_usd"]            # driving price labels
YEAR_S = 365.0 * 86400.0                    # minisim: boost_rate / (86400*365)
A_OF = {"v21": 9.0, "v3": 5.0}              # on-chain stableswap A (verified in stage 0)
BIG_STEP = 1e9                              # legacy pools: no cap on the re-peg step (step = norm/5)
GRID_BP = [30, 60, 100, 130, 200]


def wrap_of(pool):
    return pool.split("_")[0]


def ver_of(pool):
    return pool.split("_")[1]


def source_name(pool, driver):
    return WRAPPER_SERIES[wrap_of(pool)] if driver == "wrapper" else BTC


def driver_of_source(src):
    return "btc_usd" if src == BTC else "wrapper"


_cache = {}


def pools_json():
    if "pj" not in _cache:
        _cache["pj"] = json.load(open(f"{ON}/pools.json"))
    return _cache["pj"]


def events(pool):
    k = ("ev", pool)
    if k not in _cache:
        e = pd.read_parquet(f"{ON}/{pool}_events.parquet").reset_index(drop=True)
        e["ts"] = e["timestamp"].astype("int64")
        _cache[k] = e
    return _cache[k]


def swaps(pool):
    k = ("sw", pool)
    if k not in _cache:
        s = pd.read_parquet(f"{ON}/{pool}_swaps.parquet").reset_index(drop=True)
        s["ts"] = s["timestamp"].astype("int64")
        _cache[k] = s
    return _cache[k]


def donations(pool):
    k = ("dn", pool)
    if k not in _cache:
        d = pd.read_parquet(f"{ON}/{pool}_donations.parquet").reset_index(drop=True)
        d["ts"] = d["timestamp"].astype("int64")
        _cache[k] = d
    return _cache[k]


def liquidity(pool):
    k = ("lq", pool)
    if k not in _cache:
        d = pd.read_parquet(f"{ON}/{pool}_liquidity.parquet").reset_index(drop=True)
        d["ts"] = d["timestamp"].astype("int64")
        _cache[k] = d
    return _cache[k]


def market(series):
    k = ("mk", series)
    if k not in _cache:
        d = np.load(f"{MK}/{series}.npz")
        _cache[k] = (np.asarray(d["t"], np.int64), np.asarray(d["price"], float))
    return _cache[k]


def iso_to_ts(s):
    return int(pd.Timestamp(s).tz_convert("UTC").timestamp()) if pd.Timestamp(s).tzinfo else int(pd.Timestamp(s, tz="UTC").timestamp())


def first_slot_at_or_after(t_grid, ts):
    return int(np.searchsorted(t_grid, ts, side="left"))


def regime_table(pool):
    """Parameter regimes of a May26 pool from the stored state series: first row, then every change of policy_address.
    Returns list of dict(k, start_ts, start_block, mid_bp, out_bp, fee_gamma, step_max, lpf, policy)."""
    e = events(pool)
    pa = e.policy_address.fillna("none").astype(str)
    idx = list(e.index[pa.ne(pa.shift())])
    out = []
    for k, i in enumerate(idx, 1):
        r = e.loc[i]
        out.append(dict(k=k, start_ts=int(r.ts), start_block=int(r.block), mid_bp=float(r.fee_mid_bp), out_bp=float(r.fee_out_bp),
                        fee_gamma=float(r.fee_gamma), step_max=float(r.adjustment_step_or_step_max),
                        lpf=float(r.reserved_profit_fraction), policy=str(pa[i])))
    return out


def first_liquidity_ts(pool):
    return iso_to_ts(pools_json()[pool]["first_liquidity_time"])


def market_end_ts():
    return int(market(BTC)[0][-1])


def state_index_at(pool, ts):
    """Row of the last event with timestamp <= ts (state at the end of that block)."""
    e = events(pool)
    return int(np.searchsorted(e["ts"].values, ts, side="right") - 1)


def realized_fee(pool, t0, t1):
    """Volume-weighted emitted fee rate over swaps with t0 < timestamp <= t1 (weights: crvUSD volume, gross).
    Also fee_income/volume (valuation of the fee at price_scale; differs when the crvUSD leg is the input)."""
    s = swaps(pool)
    m = (s.ts > t0) & (s.ts <= t1)
    g = s[m]
    if len(g) == 0 or g.volume_crvusd.sum() <= 0:
        return dict(n=0, fee_rate_vw=np.nan, fee_income_over_volume=np.nan, volume=0.0)
    return dict(n=int(len(g)), fee_rate_vw=float((g.fee_rate * g.volume_crvusd).sum() / g.volume_crvusd.sum()),
                fee_income_over_volume=float(g.fee_crvusd.sum() / g.volume_crvusd.sum()), volume=float(g.volume_crvusd.sum()))


def donation_log_growth(pool, t0, t1):
    """sum over donations with t0 < ts <= t1 of ln(1 + value / pool value before), pool value at price_scale."""
    d = donations(pool)
    m = (d.ts > t0) & (d.ts <= t1)
    g = d[m]
    if len(g) == 0:
        return dict(n=0, log_growth=0.0, ratio_sum=0.0, value=0.0)
    r = (g.value_crvusd / g.pool_value_before_crvusd).values
    r = r[np.isfinite(r)]
    return dict(n=int(len(g)), log_growth=float(np.log1p(r).sum()), ratio_sum=float(r.sum()), value=float(g.value_crvusd.sum()))
