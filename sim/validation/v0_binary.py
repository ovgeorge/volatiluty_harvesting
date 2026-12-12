#!/usr/bin/env python
"""V0: facts about the binary.  (a) patched == upstream on the same input (results JSON byte-identical, original row fields identical),
(b) what --out-skip does in each binary, (c) the thread race of upstream sim-threading, (d) the volume cap never binds at 1e12."""
import json, os, subprocess, sys, shutil
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
import config as C, minisim_io as IO
W = "/dev/shm/v0_binary"; shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
UP, PA = IO.UPSTREAM, IO.PATCHED
d = np.load("/home/george/tmp/cbbtc-one-block-xcp-replay/btc-market-12s.npz")
n = 100000
t = int(d["first_settlement_utc"]) + 12 * np.arange(n); p = d["price"][:n]
cfgs = C.expand(os.path.join(HERE, "..", "harness", "configs", "default.json"))
pick = [c for c in cfgs if c["cid"] in ("cp|f60|lpf0.45|b0.0055", "A5|f60|lpf0.45|b0.0055", "A20|f10|lpf0.5|b0")]
data = f"{W}/d.json"; IO.write_series(data, t, p)
IO.write_job(f"{W}/job.json", [c["minisim"] for c in pick], data)
out = {}
def run(binary, tag, skip, threads=1):
    subprocess.run([binary, f"{W}/job.json", "--threads", str(threads), "-r", f"{W}/{tag}_res.json", "--out-json", f"{W}/{tag}_", "--out-skip", str(skip)],
                   stdout=subprocess.DEVNULL, check=True)
for k in range(3):   # only one config per file ordering matters: threads=1 for the reference runs
    pass
run(UP, "up", 7200); run(PA, "pa1", 1); run(PA, "pa7200", 7200)
out["results_json_identical_upstream_vs_patched"] = open(f"{W}/up_res.json", "rb").read() == open(f"{W}/pa1_res.json", "rb").read()
out["results_json_identical_upstream_vs_patched_skip7200"] = open(f"{W}/up_res.json", "rb").read() == open(f"{W}/pa7200_res.json", "rb").read()
orig = ["t", "token0", "token1", "price_oracle", "price_scale", "profit", "xcp", "boost_rate"]
rows = {}
for k in range(len(pick)):
    u = pd.DataFrame(json.load(open(f"{W}/up_{k}.json"))); a = pd.DataFrame(json.load(open(f"{W}/pa1_{k}.json")))
    s = pd.DataFrame(json.load(open(f"{W}/pa7200_{k}.json")))
    rows[pick[k]["cid"]] = dict(upstream_rows_with_out_skip_7200=len(u), patched_rows_skip1=len(a), patched_rows_skip7200=len(s),
        original_fields_identical_skip1=bool((u[orig].values == a[orig].values).all()),
        strided_rows_equal_upstream_rows=bool((s[orig].values == u[orig].iloc[s["i"].values].values).all()),
        first_i=int(s.i.iloc[0]), last_i=int(s.i.iloc[-1]), n_points=n, last_t_is_input_last=bool(s.t.iloc[-1] == t[-1]))
out["rows"] = rows
# precision of the upstream fields vs high precision
a = pd.DataFrame(json.load(open(f"{W}/pa1_0.json")))
out["upstream_field_precision"] = dict(max_rel_err_token0=float(np.abs(a.token0 / a.x0 - 1).max()), max_rel_err_token1=float(np.abs(a.token1 / a.x1 - 1).max()),
    max_abs_err_profit=float(np.abs((a.profit + 1) - a.xcp_real).max()), max_abs_err_xcp_counter=float(np.abs(a.xcp - a.xcp_profit).max()))
# (c) thread race: 120 configs, 20000 points, 16 threads, several repeats
n2 = 20000; IO.write_series(f"{W}/d2.json", t[:n2], p[:n2]); IO.write_job(f"{W}/job2.json", [c["minisim"] for c in cfgs], f"{W}/d2.json")
race = []
for rep in range(4):
    pre = f"{W}/race{rep}_"
    subprocess.run([UP, f"{W}/job2.json", "--threads", "16", "--out-json", pre], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bad = 0
    for k in range(len(cfgs)):
        try:
            r = json.load(open(f"{pre}{k}.json")); bad += (len(r) != n2)
        except Exception:
            bad += 1
    race.append(bad)
out["thread_race_upstream_16_threads_120_configs_bad_output_files_per_repeat"] = race
# race frequency: many short jobs
n3 = 300; IO.write_series(f"{W}/d3.json", t[:n3], p[:n3]); IO.write_job(f"{W}/job3.json", [c["minisim"] for c in cfgs], f"{W}/d3.json")
tot_bad, runs_bad, R = 0, 0, 100
for rep in range(R):
    pre = f"{W}/r3_"
    subprocess.run([UP, f"{W}/job3.json", "--threads", "16", "--out-json", pre], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    bad = 0
    for k in range(len(cfgs)):
        try: bad += len(json.load(open(f"{pre}{k}.json"))) != n3
        except Exception: bad += 1
    tot_bad += bad; runs_bad += bad > 0
out["thread_race_upstream_16_threads_120_configs_300_points"] = dict(repeats=R, repeats_with_a_bad_file=runs_bad, bad_files_total=tot_bad)
# (d) volume cap
res = {}
for vol in (1e12, 1e15, 1.0):
    IO.write_series(f"{W}/dv.json", t[:30000], p[:30000], volume=vol); IO.write_job(f"{W}/jobv.json", [c["minisim"] for c in pick], f"{W}/dv.json")
    subprocess.run([PA, f"{W}/jobv.json", "--threads", "1", "--out-json", f"{W}/v{int(np.log10(vol))}_", "--out-skip", "30000"], stdout=subprocess.DEVNULL, check=True)
    res[vol] = [pd.DataFrame(json.load(open(f"{W}/v{int(np.log10(vol))}_{k}.json"))).iloc[-1] for k in range(len(pick))]
out["volume_cap"] = {}
for k, c in enumerate(pick):
    a, b, s = res[1e12][k], res[1e15][k], res[1.0][k]
    out["volume_cap"][c["cid"]] = dict(identical_1e12_vs_1e15=bool(all(a[f] == b[f] for f in ("x0", "x1", "xcp_real", "xcp_profit", "n_trades", "notional"))),
        max_trade_notional_at_1e12=float(a.max_trade_notional), cap_at_1e12_in_coin0=float(1e12 * p[:30000].min() / 2),
        value_with_volume_1_xcp_profit=float(s.xcp_profit), value_with_volume_1e12_xcp_profit=float(a.xcp_profit))
json.dump(out, open(os.path.join(HERE, "results", "v0_binary.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
