"""Shared loaders and constants for the YB BTC pools on-chain tables (minisim-gain-attribution, 2026-12-10).

Reads only stored data under ~/datasets (and, as the stored decoded replay of those logs, the
btc-pools-data-acquisition-20261207 derived tape, which is checked against raw storage in 05_reconcile.py).
"""
import json, math, os
from math import isqrt
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]          # .../onchain
WORK = ROOT / 'work'
DS = Path(os.environ.get('VH_DATASETS', '/home/george/datasets'))  # primary chain data, not part of this repository
ACQ = Path('/home/george/yb/revenue/work/btc-pools-data-acquisition-20261207')
F1 = ACQ / 'derived/f1'
RAW_STATE_DIR = DS / 'ethereum/mainnet/pool_states/yb_btc_pools_data_acquisition_20261207'
HEAD = 26_576_636
HEAD_TS = 1796626007   # block 26,576,636, 2026-12-07 06:46:47 UTC
WAD = 10**18
M64 = 2**64 - 1
CRVUSD = '0xf939e0a03fb07f59a73314e73794be0e57ac1b4e'

POOLS = {
 'wbtc_v21':  dict(pid='yieldbasis_wbtc_v21',  wrapper='WBTC',  dec=8,  version='v21', address='0xd9ff8396554a0d18b2cfbec53e1979b7ecce8373', created=23433430, token='0x2260fac5e5542a773aa44fbcfedf7c193bc2c599'),
 'cbbtc_v21': dict(pid='yieldbasis_cbbtc_v21', wrapper='cbBTC', dec=8,  version='v21', address='0x83f24023d15d835a213df24fd309c47dab5beb32', created=23433451, token='0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf'),
 'tbtc_v21':  dict(pid='yieldbasis_tbtc_v21',  wrapper='tBTC',  dec=18, version='v21', address='0xf1f435b05d255a5dbde37333c0f61da6f69c6127', created=23433457, token='0x18084fba666a33d37592fa2633fd49a74dd93a88'),
 'wbtc_v3':   dict(pid='yieldbasis_wbtc_v3',   wrapper='WBTC',  dec=8,  version='v3',  address='0x313698667d7fdd6789a9bc70821309ff891e729a', created=25145898, token='0x2260fac5e5542a773aa44fbcfedf7c193bc2c599'),
 'cbbtc_v3':  dict(pid='yieldbasis_cbbtc_v3',  wrapper='cbBTC', dec=8,  version='v3',  address='0x862cb4e988fb66e72f128d1183829f8c05b6c6a0', created=25145899, token='0xcbb7c0000ab88b473b1f5afd9ef808440eed33bf'),
 'tbtc_v3':   dict(pid='yieldbasis_tbtc_v3',   wrapper='tBTC',  dec=18, version='v3',  address='0x4f52c3a81e33521e5a9a47fd9d3be475d2279c2e', created=25145901, token='0x18084fba666a33d37592fa2633fd49a74dd93a88'),
}
POOL_ORDER = list(POOLS)

# legacy raw slot index == panel vector index; v3 vector shares indices below, other v3 fields are in extras_json
VEC = dict(price_scale=2, price_oracle=3, last_prices=4, last_timestamp=5, initial_A_gamma=6, initial_A_gamma_time=7,
           future_A_gamma=8, future_A_gamma_time=9, donation_shares=10, donation_shares_max_ratio=11, donation_duration=12,
           last_donation_release_ts=13, donation_protection_expiry_ts=14, donation_protection_period=15,
           donation_protection_lp_threshold=16, bal0=17, bal1=18, D=19, xcp_profit=20, virtual_price=22,
           packed_rebalancing_params=23, packed_fee_params=24, totalSupply=29)

def ts_utc(s):
    return pd.to_datetime(s, unit='s', utc=True)

def amplification(vec, ts):
    """A as stored (A_stored; the pool's A() getter): linear ramp from initial to future between the two times."""
    future, end = vec[8] >> 128, vec[9]
    if ts < end:
        start = vec[7]
        future = ((vec[6] >> 128) * (end - ts) + future * (ts - start)) // (end - start)
    return future

def fee_rate(packed, x):
    """Pool-native dynamic fee at xp x (FEE_PRECISION 1e10), same integer rounding as the contract."""
    mid, outer, gamma = packed >> 128, (packed >> 64) & M64, packed & M64
    total = sum(x)
    if total == 0:
        return mid
    b = WAD * 4 * x[0] // total * x[1] // total
    b = gamma * b // (gamma * b // WAD + WAD - b)
    return (mid * b + outer * (WAD - b)) // WAD

def unlocked_shares(ds, last_release, duration, expiry, period, ts, protection=True):
    if ds == 0:
        return 0
    amount = min(ds, ds * (ts - last_release) // duration)
    if protection and expiry > ts:
        factor = min((expiry - ts) * WAD // period, WAD)
        amount = amount * (WAD - factor) // WAD
    return amount

def load_states(p):
    """One row per state-changing block: parsed integer fields (python ints in object columns)."""
    cfg = POOLS[p]
    s = pd.read_parquet(F1 / f"states_{cfg['pid']}.parquet")
    s = s.sort_values('block').reset_index(drop=True)
    vecs = [json.loads(x) for x in s.state_json]
    extras = [json.loads(x) if x else {} for x in s.extras_json]
    return s, vecs, extras

def load_ops(p):
    cfg = POOLS[p]
    o = pd.read_parquet(F1 / f"operations_{cfg['pid']}.parquet")
    return o.sort_values(['block', 'log_index']).reset_index(drop=True)
