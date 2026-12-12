#!/usr/bin/env python
"""Reproduction check: the legacy `donflat` run without a schedule, P0, must reproduce the stored `A|real|L|don` P0 row of
runs/tables/sim_terminal_life.parquet.  Runs the stored configuration (units/life__<pool>.json) and the scheduled-run unit's
`A|real|L|donflat` configuration (units_sched) with sim/sched-minisim, and the stored configuration also with sim/patched-minisim;
prints, for every numeric terminal column, the stored value, the new value and the differences at full precision.
Writes runs/tables/sched_repro_check_<pool>_<driver>.csv.

  ./py ../runs/scripts/s13_sched_repro_check.py [pool] [wrapper|btc_usd]       (from sim/)
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s11_sched_sweep as S
from common import *

pool = sys.argv[1] if len(sys.argv) > 1 else "wbtc_v21"
driver = sys.argv[2] if len(sys.argv) > 2 else "wrapper"
src = source_name(pool, driver)
stored = pd.read_parquet(f"{RUNS}/tables/sim_terminal_life.parquet")
stored = stored[(stored.unit == f"life__{pool}") & (stored.source == src) & (stored.arm == "P0") & (stored.cid == "A|real|L|don")].iloc[0]
old = json.load(open(f"{RUNS}/units/life__{pool}.json"))
new = json.load(open(f"{RUNS}/units_sched/sched__{pool}.json"))
cold = [c for c in old["configs"] if c["cid"] == "A|real|L|don"]
cnew = [c for c in new["configs"] if c["cid"] == "A|real|L|donflat"]
print("stored config fee/boost:", cold[0]["minisim"]["fee"], "| sched unit:", cnew[0]["minisim"]["fee"], "schedule" in cnew[0]["minisim"])
import copy
c100 = copy.deepcopy(cold)
c100[0]["minisim"]["fee"]["fee"] = 0.01          # exactly 100 bp instead of the stored realized 99.99991 bp
task = dict(source=src, arm="P0", L=0, Llabel="", seed=0, unit=old["unit"], id="repro")
res = {}
for name, unit, cfgs, binary in [("stored_cfg_sched_bin", old, cold, S.BIN), ("stored_cfg_patched_bin", old, cold, f"{ROOT}/sim/patched-minisim/minisim"),
                                 ("sched_unit_donflat_sched_bin", new, cnew, S.BIN),
                                 ("fee_exactly_100bp_sched_bin", old, c100, S.BIN)]:
    ser, term, failed = S.run_task(unit, task, 1, f"/dev/shm/repro-{os.getpid()}", None, binary=binary, cfgs=cfgs)
    assert not failed, failed
    res[name] = term.iloc[0]
cols = [c for c in stored.index if c in res["stored_cfg_sched_bin"].index and isinstance(stored[c], (float, np.floating, int, np.integer)) and not isinstance(stored[c], bool)]
rows = []
for c in cols:
    r = dict(column=c, stored=float(stored[c]))
    for k, v in res.items():
        r[k] = float(v[c])
        r["diff_" + k] = float(v[c]) - float(stored[c])
    rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(f"{RUNS}/tables/sched_repro_check_{pool}_{driver}.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.float_format", lambda x: f"{x:.17g}")
dc = [c for c in df.columns if c.startswith("diff_")]
print(f"{len(df)} numeric columns compared; columns with any nonzero difference:")
nz = df[(df[dc] != 0).any(axis=1)]
print(nz[["column", "stored"] + dc].to_string() if len(nz) else "none")
print("max |diff| per run:", {c: float(df[c].abs().max()) for c in dc})
