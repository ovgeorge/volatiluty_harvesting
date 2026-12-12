#!/usr/bin/env python
"""Variance ratio of the driving prices over the legacy pools' life (24 Sep 2025 to 5 Dec 2026).

VR(h) = sum of squared non-overlapping h-returns / sum of squared 12 s returns (no mean removed).
1 for a random walk, below 1 for mean reversion, above 1 for trend.

The non-overlapping grid can start at any of h/12 s phases, and the answer depends on the phase.  For each horizon the
table gives the mean over 20 evenly spaced phases (the estimate), the lowest and highest single phase, and the phase-0
value (grid anchored at the window start).  n_blocks = number of non-overlapping h-returns in the window; for a Gaussian
random walk the sampling standard deviation of a single-phase VR is about sqrt(2/n_blocks) (fat tails make it larger).

  cd sim && ./py ../runs/scripts/s14_variance_ratio.py   ->  runs/tables/variance_ratio.csv"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
w = pd.read_csv(f"{RUNS}/tables/windows.csv"); w = w[(w.window == "life") & (w.pool == "wbtc_v21")].iloc[0]
rows = []
for name in [BTC] + list(WRAPPER_SERIES.values()):
    t, p = market(name); m = (t >= w.start_ts) & (t <= w.end_ts); x = np.log(p[m]); rv = np.sum(np.diff(x) ** 2)
    for lab, h in [("1 min", 5), ("5 min", 25), ("1 h", 300), ("4 h", 1200), ("1 d", 7200), ("7 d", 50400), ("30 d", 216000)]:
        offs = sorted(set(int(round(o)) for o in np.linspace(0, h, 20, endpoint=False)))
        v = np.array([np.sum(np.diff(x[o::h]) ** 2) for o in offs]) / rv
        rows.append(dict(series=name, horizon=lab, steps=h, n_blocks=(len(x) - 1) // h, n_phases=len(offs), variance_ratio=v.mean(),
                         phase_min=v.min(), phase_max=v.max(), phase0=v[0], approx_sd_single_phase_random_walk=np.sqrt(2 / ((len(x) - 1) // h))))
d = pd.DataFrame(rows); d.to_csv(f"{RUNS}/tables/variance_ratio.csv", index=False, float_format="%.4g")
print(d.round(3).to_string(index=False))
