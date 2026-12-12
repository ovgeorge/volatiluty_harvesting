#!/usr/bin/env python
"""Variance ratio of the driving prices over the legacy pools' life (24 Sep 2025 to 5 Dec 2026).
VR(h) = variance of non-overlapping h-returns / (h/12 s x variance of 12 s returns), both around zero mean.
1 for a random walk, below 1 for mean reversion, above 1 for trend.  n_blocks = number of non-overlapping h-returns;
the sampling standard deviation of VR for a Gaussian random walk is about sqrt(2/n_blocks).
  ./py ../runs/scripts/s14_variance_ratio.py   ->  runs/tables/variance_ratio.csv"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
w = pd.read_csv(f"{RUNS}/tables/windows.csv"); w = w[(w.window == "life") & (w.pool == "wbtc_v21")].iloc[0]
rows = []
for name in [BTC] + list(WRAPPER_SERIES.values()):
    t, p = market(name); m = (t >= w.start_ts) & (t <= w.end_ts); x = np.log(p[m]); r = np.diff(x); v1 = np.mean(r ** 2)
    for lab, h in [("1 min", 5), ("5 min", 25), ("1 h", 300), ("4 h", 1200), ("1 d", 7200), ("7 d", 50400), ("30 d", 216000)]:
        rh = x[h::h] - x[:-h:h]
        rows.append(dict(series=name, horizon=lab, steps=h, n_blocks=len(rh), variance_ratio=np.mean(rh ** 2) / (h * v1), approx_sd_random_walk=np.sqrt(2 / len(rh))))
d = pd.DataFrame(rows); d.to_csv(f"{RUNS}/tables/variance_ratio.csv", index=False, float_format="%.4g")
print(d.pivot(index="horizon", columns="series", values="variance_ratio").loc[["1 min", "5 min", "1 h", "4 h", "1 d", "7 d", "30 d"]].round(3).to_string())
print(d[d.series == BTC][["horizon", "n_blocks", "approx_sd_random_walk"]].round(3).to_string(index=False))
