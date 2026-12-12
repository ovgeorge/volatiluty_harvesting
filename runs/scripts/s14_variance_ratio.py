#!/usr/bin/env python
"""Ratio of squared h-returns to squared 12 s returns ("variance ratio", no mean removed) of the driving prices over
the legacy pools' life (24 Sep 2025 to 5 Dec 2026).  1 for returns with no serial correlation, below 1 when moves tend
to reverse within h, above 1 when they tend to continue.

A non-overlapping grid of h-returns can start at any of h/12 s phases.  For each phase the ratio is
  sum of squared h-returns / sum of squared 12 s returns over exactly the span those h-returns cover
(so the end of the window, which falls in a large move, is in both or in neither).  The table gives the mean over ALL
phases (variance_ratio), the lowest and highest phase, and phase 0 (grid anchored at the window start).  The phase range
shows how much the answer depends on where the grid starts; it is not a sampling-error interval.  n_blocks = number of
h-returns per phase; for a Gaussian random walk the standard deviation of one phase's ratio is about sqrt(2/n_blocks).

  cd sim && ./py ../runs/scripts/s14_variance_ratio.py   ->  runs/tables/variance_ratio.csv"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
w = pd.read_csv(f"{RUNS}/tables/windows.csv"); w = w[(w.window == "life") & (w.pool == "wbtc_v21")].iloc[0]
rows = []
for name in [BTC] + list(WRAPPER_SERIES.values()):
    t, p = market(name); m = (t >= w.start_ts) & (t <= w.end_ts); x = np.log(p[m]); N = len(x) - 1
    c2 = np.concatenate([[0.0], np.cumsum(np.diff(x) ** 2)])
    for lab, h in [("1 min", 5), ("5 min", 25), ("1 h", 300), ("4 h", 1200), ("1 d", 7200), ("7 d", 50400), ("30 d", 216000)]:
        v = np.empty(h)
        for o in range(h):
            y = x[o::h]; last = o + (len(y) - 1) * h
            v[o] = np.sum(np.diff(y) ** 2) / (c2[last] - c2[o])
        rows.append(dict(series=name, horizon=lab, steps=h, n_blocks=N // h, n_phases=h, variance_ratio=v.mean(),
                         phase_min=v.min(), phase_max=v.max(), phase0=v[0], approx_sd_single_phase_random_walk=np.sqrt(2 / (N // h))))
d = pd.DataFrame(rows); d.to_csv(f"{RUNS}/tables/variance_ratio.csv", index=False, float_format="%.6g")
print(d.round(3).to_string(index=False))
