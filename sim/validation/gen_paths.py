#!/usr/bin/env python
"""Generate synthetic driving paths (npz: t, price, meta) on the 12 s grid.  Deterministic seeds
SeedSequence([20261210, kind_code, setting_code, index])."""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "harness"))
import synthetic as S

KIND = {"rw": 1, "ou": 2, "trend": 3, "sv": 4, "ou_off": 5, "trend_off": 6}
T0 = 1_786_924_788
P0 = 50000.0


def gen(kind, setting, idx, days, sigma_step=None, annual_vol=0.5, step_s=12):
    n = int(days * 86400 / step_s)
    sig = sigma_step if sigma_step is not None else S.step_sigma(annual_vol, step_s)
    rng = np.random.default_rng(np.random.SeedSequence([20261210, KIND[kind], int(round(setting * 1000)), idx]))
    if kind == "rw":
        r = S.random_walk_returns(n, setting, rng, step_s)          # setting = annual vol
    elif kind in ("ou", "ou_off"):
        r = S.ou_returns(n, int(setting * 86400 / step_s), sig, rng) if kind == "ou" else rng.normal(0, sig, n)
    elif kind in ("trend", "trend_off"):
        r = S.trend_returns(n, sig, setting, 0.9, rng) if kind == "trend" else rng.normal(0, sig, n)   # setting = q
    elif kind == "sv":
        r = S.sv_returns(n, annual_vol, setting, int(2 * 86400 / step_s), rng, step_s)   # setting = vol of vol
    else:
        raise ValueError(kind)
    t = T0 + step_s * np.arange(n + 1, dtype=np.int64)
    return t, S.to_price(P0, r)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True)
    ap.add_argument("--setting", type=float, required=True, help="rw: annual vol; ou: half-life days; trend: q; sv: vol of vol")
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--days", type=float, default=120)
    ap.add_argument("--sigma-step", type=float, default=None, help="per-step sigma for ou/trend (default: 50%% annual)")
    ap.add_argument("--annual-vol", type=float, default=0.5)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--prefix", required=True)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    for i in range(a.first, a.first + a.count):
        t, p = gen(a.kind, a.setting, i, a.days, a.sigma_step, a.annual_vol)
        meta = json.dumps(dict(kind=a.kind, setting=a.setting, index=i, days=a.days, sigma_step=a.sigma_step, annual_vol=a.annual_vol))
        np.savez(os.path.join(a.outdir, f"{a.prefix}_{i:03d}.npz"), t=t, price=p, meta=np.array(meta))
