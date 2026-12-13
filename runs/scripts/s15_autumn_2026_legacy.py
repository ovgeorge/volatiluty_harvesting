#!/usr/bin/env python
"""Legacy pools, September to December 2026: why chain and simulator entered the November fall in different positions,
and why the tBTC pool kept re-pegging through it.

Two tables:
 runs/tables/autumn_2026_legacy_periods.csv   per pool and period, from the swap and liquidity tables:
     swaps, dollar volume, median swap, turnover (volume / pool value before each swap), swap fees in points,
     price-scale moves counted two ways (swaps that moved the scale; blocks in which the stored scale changed, which also
     catches moves at liquidity operations), median pool value, net LP deposits minus withdrawals.  Periods are UTC calendar days
 runs/tables/autumn_2026_legacy_dates.csv     per pool and date, chain and simulator (real parameters, daily donations, wrapper price in crvUSD):
     cumulative fees, re-peg loss, virtual price growth, market minus scale, open loss (points), and
     headroom = exp(virtual price growth) - (exp(fees) + 1)/2 in points: profit above the half the legacy rule reserves.
     Rows are the first stored daily snapshot on or after each date (about 14:39 UTC), not midnight

  cd sim && ./py ../runs/scripts/s15_autumn_2026_legacy.py"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
PER = [("2026-09-01", "2026-10-01"), ("2026-10-01", "2026-11-01"), ("2026-11-01", "2026-11-07"), ("2026-11-07", "2026-11-21"), ("2026-11-21", "2026-12-05 09")]
DAYS = ["2026-09-01", "2026-10-01", "2026-11-01", "2026-11-07", "2026-11-13", "2026-11-21", "2026-12-01", "2026-12-05 08"]
rows = []
for pool in LEGACY:
    s = swaps(pool).copy(); s["d"] = pd.to_datetime(s.ts, unit="s")
    l = liquidity(pool).copy(); l["d"] = pd.to_datetime(l.ts, unit="s")
    e = events(pool).copy(); e["d"] = pd.to_datetime(e.ts, unit="s"); e["dls"] = np.log(e.price_scale.astype(float)).diff()
    for a, b in PER:
        g = s[(s.d >= a) & (s.d < b)]; q = l[(l.d >= a) & (l.d < b)]; eb = e[(e.d >= a) & (e.d < b) & (e.dls.abs() > 0)]
        rows.append(dict(pool=pool, start=a, end=b[:10], n_swaps=len(g), volume_musd=g.volume_crvusd.sum() / 1e6, median_swap_usd=g.volume_crvusd.median(),
                         turnover=(g.volume_crvusd / g.pool_value_before_crvusd).sum(), swap_fees_pts=100 * (g.fee_crvusd / g.pool_value_before_crvusd).sum(),
                         n_swaps_that_moved_scale=int(g.price_scale_moved.sum()), sum_abs_scale_move_at_swaps_pts=100 * g.log_move_price_scale.abs().sum(),
                         n_blocks_scale_changed=len(eb), sum_abs_scale_change_pts=100 * eb.dls.abs().sum(),
                         median_pool_value_musd=g.pool_value_before_crvusd.median() / 1e6, net_lp_flow_musd=q.value_crvusd.sum() / 1e6))
per = pd.DataFrame(rows); per.to_csv(f"{RUNS}/tables/autumn_2026_legacy_periods.csv", index=False, float_format="%.4g")
d = pd.read_parquet(f"{RUNS}/tables/terms_daily_series.parquet"); d = d[(d.kind == "sched") & (d.driver == "wrapper")].copy()
d["date"] = pd.to_datetime(d.t, unit="s"); d["headroom"] = np.exp(d.M1) - (np.exp(d.F) + 1) / 2
rows = []
for pool in LEGACY:
    for src, lab in [("chain", "chain"), ("A|real|L|dondaily", "simulator")]:
        g = d[(d.pool == pool) & (d.src == src)].sort_values("t")
        for day in DAYS:
            r = g[g.date >= day].iloc[0]
            rows.append(dict(pool=pool, source=lab, date=str(r.date)[:10], btc_log_change_pts=100 * r.x, fees=100 * r.F, repeg_loss=100 * r.R, virtual_price_growth=100 * r.M1,
                             market_minus_scale=100 * r.z, open_loss=100 * r.Open, headroom=100 * r.headroom))
dt = pd.DataFrame(rows); dt.to_csv(f"{RUNS}/tables/autumn_2026_legacy_dates.csv", index=False, float_format="%.4g")
pd.set_option("display.width", 250)
print(per.round(2).to_string(index=False)); print(dt.round(2).to_string(index=False))
