#!/usr/bin/env python
"""Stage 11 worker: run every task of every schedule unit (runs/units_sched/*.json) through sim/sched-minisim.

Same measures, arms, seeds, benchmark family and terminal rows as sweep.py (harness modules unchanged); differences: binary =
sim/sched-minisim/minisim, outputs under runs/out_sched/<unit>/parts, the P0 series part also carries price_scale (`s`) and the
parameters in force (fee_now, lpf_now, step_now, boost_annual_now).  Scheduling and claim protocol as sweep.py
(claim = mkdir runs/out_sched/<unit>/claims/<task id>; a task is done when its .terminal.parquet exists).

  ./py ../runs/scripts/s11_sched_sweep.py --shard k/N --procs P [--list] [--units glob]
"""
import argparse, glob, json, os, sys, time, shutil, traceback, hashlib, platform, datetime as dt
import multiprocessing as mp
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, f"{ROOT}/sim/harness")
import benchmarks, measures, minisim_io, paths  # noqa: E402

RUNS = f"{ROOT}/runs"
OUT = f"{RUNS}/out_sched"
BIN = f"{ROOT}/sim/sched-minisim/minisim"
BASE_SEED = 20261210
BENCH_FEE = 5e-4
VOLUME = minisim_io.BIG_VOLUME
STEP_S = 12
EXTRA = ["s", "fee_now", "lpf_now", "step_now", "boost_annual_now"]


def load_units(pattern="*"):
    return [json.load(open(f)) for f in sorted(glob.glob(f"{RUNS}/units_sched/{pattern}.json"))]


def tasks_of(unit):
    out = []
    for src in unit["sources"]:
        for a in unit["arms"]:
            if a["arm"] == "P0":
                out.append(dict(source=src, arm="P0", L=0, Llabel="", seed=0))
            else:
                out += [dict(source=src, arm=a["arm"], L=0, Llabel="", seed=s) for s in range(a["seeds"])]
    for tk in out:
        tk["unit"] = unit["unit"]
        tk["id"] = f"{unit['unit']}__{tk['source']}__{tk['arm']}_s{tk['seed']}"
    return out


def global_tasks(units):
    lists = [tasks_of(u) for u in units]
    out, i = [], 0
    while any(i < len(l) for l in lists):       # round robin over units
        for l in lists:
            if i < len(l):
                out.append(l[i])
        i += 1
    return out


def window_source(unit, source):
    d = np.load(f"{ROOT}/market/{source}.npz")
    t = np.asarray(d["t"], np.int64)
    p = np.asarray(d["price"], float)
    m = (t >= unit["start_ts"]) & (t <= unit["end_ts"])
    return t[m], p[m]


def run_task(unit, task, threads, workdir, outdir, binary=BIN, cfgs=None, write=True):
    """Runs one task; returns (series DataFrame or None, terminal DataFrame, failed dict)."""
    t, price0 = window_source(unit, task["source"])
    price = paths.make_path(price0, task["arm"], task["L"], task["seed"], BASE_SEED)
    n = len(price)
    stride_s = unit["stride_p0_s"] if task["arm"] == "P0" else unit["stride_other_s"]
    stride = max(1, int(stride_s) // STEP_S)
    idx = np.arange(0, n, stride)
    if idx[-1] != n - 1:
        idx = np.concatenate([idx, [n - 1]])
    fam = benchmarks.default_family(price, STEP_S, BENCH_FEE, 1)
    bench = {k: v.value(idx) for k, v in fam.items()}
    cfgs = unit["configs"] if cfgs is None else cfgs
    wd = os.path.join(workdir, task["id"])
    # optional cap on the arbitrageur's trade per 12 s step, as a fraction of the starting pool value (experiments only)
    VOLUME = minisim_io.BIG_VOLUME if "VH_STEP_CAP" not in os.environ else 2 * float(os.environ["VH_STEP_CAP"]) * 2e7 / float(price[0])
    failed, rows = {}, [None] * len(cfgs)
    try:
        rows = list(minisim_io.simulate(t, price, cfgs, stride, wd, threads=min(threads, len(cfgs)), volume=VOLUME, tag="j", binary=binary))
    except Exception:
        first_err = traceback.format_exc()
        shutil.rmtree(wd, ignore_errors=True)
        for k, c in enumerate(cfgs):
            try:
                rows[k] = minisim_io.simulate(t, price, [c], stride, wd, threads=1, volume=VOLUME, tag=f"r{k}", binary=binary)[0]
            except Exception:
                failed[c["cid"]] = traceback.format_exc()[-1500:]
        failed["_first_error"] = first_err[-1500:]
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    rv_total = measures.realized_variance(price)
    x_net = float(np.log(price[-1] / price[0]))
    term_b = {k: float(v.value(np.array([n - 1]))[0]) for k, v in fam.items()}
    best = max(term_b, key=term_b.get)
    ser, term = [], []
    for c, r in zip(cfgs, rows):
        if r is None:
            continue
        assert list(r["i"].values) == list(idx), (task["id"], c["cid"], len(r), len(idx))
        m = measures.compute(r, price, bench, STEP_S, A=c["A"] if c["curve_name"] != "constant_product" else None)
        m.insert(0, "cid", c["cid"])
        m["price_scale"] = r["s"].values
        for k in EXTRA[1:]:
            m[k] = r[k].values if k in r.columns else np.nan
        ser.append(m)
        last = m.iloc[[-1]].copy()
        for k in fam:
            last["nreb_" + k] = fam[k].nreb
        last["best_rule"] = best
        last["lnM5_best"] = last["lnM5_" + best]
        last["lnM5_best_u"] = last["lnM5_best"] / last["rv8_total"]
        term.append(last)
    if not ser:
        return None, None, failed
    ser = pd.concat(ser, ignore_index=True)
    term = pd.concat(term, ignore_index=True)
    for df in (ser, term):
        df.insert(0, "unit", unit["unit"])
        df.insert(1, "source", task["source"])
        df.insert(2, "arm", task["arm"])
        df.insert(3, "L_steps", task["L"])
        df.insert(4, "L_label", task["Llabel"])
        df.insert(5, "seed", task["seed"])
    term["rv_total"] = rv_total
    term["x_net_total"] = x_net
    term["vr_hold"] = x_net ** 2 / rv_total
    term["bench_best_B"] = term_b[best]
    for k, v in term_b.items():
        term["B_" + k] = v
    return ser, term, failed


def one_task(task, threads, workdir):
    unit = json.load(open(f"{RUNS}/units_sched/{task['unit']}.json"))
    outdir = f"{OUT}/{unit['unit']}"
    part = f"{outdir}/parts/{task['id']}"
    os.makedirs(f"{outdir}/parts", exist_ok=True)
    ser, term, failed = run_task(unit, task, threads, workdir, outdir)
    if ser is not None:
        if task["arm"] == "P0":
            ser.to_parquet(part + ".series.parquet", index=False)
        if failed:
            json.dump(failed, open(part + ".failed.json", "w"))
        term.to_parquet(part + ".terminal.parquet", index=False)      # written last: marks the task done
    else:
        json.dump(failed, open(part + ".failed.json", "w"))
        pd.DataFrame({"unit": [unit["unit"]], "source": [task["source"]], "arm": [task["arm"]], "seed": [task["seed"]],
                      "cid": ["ALL_FAILED"]}).to_parquet(part + ".terminal.parquet", index=False)
    return len(failed)


def worker(wid, order, counter, args):
    workdir = f"/dev/shm/mgain-sched-{os.getpid()}"
    ndone, t0 = 0, time.time()
    while True:
        with counter.get_lock():
            j = counter.value
            counter.value += 1
        if j >= len(order):
            break
        tk = order[j]
        outdir = f"{OUT}/{tk['unit']}"
        if os.path.exists(f"{outdir}/parts/{tk['id']}.terminal.parquet"):
            continue
        os.makedirs(f"{outdir}/claims", exist_ok=True)
        try:
            os.mkdir(f"{outdir}/claims/{tk['id']}")
        except FileExistsError:
            continue
        ts = time.time()
        try:
            nf = one_task(tk, args.threads, workdir)
            ndone += 1
            print(f"[w{wid}] done {tk['id']} {time.time()-ts:.0f}s failed_configs={nf} n={ndone} elapsed={time.time()-t0:.0f}s", flush=True)
        except Exception:
            print("TASK ERROR", tk["id"], traceback.format_exc(), flush=True)
            try:
                os.rmdir(f"{outdir}/claims/{tk['id']}")
            except OSError:
                pass
    shutil.rmtree(workdir, ignore_errors=True)
    print(f"[w{wid}] finished, {ndone} tasks", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--procs", type=int, default=0)
    ap.add_argument("--threads", type=int, default=6, help="concurrent single-thread minisim processes per task")
    ap.add_argument("--units", default="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--arms", default="", help="comma list to restrict arms, e.g. P0 (default: all arms of the units)")
    args = ap.parse_args()
    k, N = map(int, args.shard.split("/"))
    tasks = global_tasks(load_units(args.units))
    if args.arms:
        tasks = [tk for tk in tasks if tk["arm"] in args.arms.split(",")]
    order = tasks[k::N] + [tk for i, tk in enumerate(tasks) if i % N != k]
    if args.list:
        print(len(tasks), "tasks", len(tasks[k::N]), "own")
        return
    if args.procs:
        procs = args.procs
    else:
        load = float(open("/proc/loadavg").read().split()[0])
        procs = max(1, int(os.cpu_count() - load - 6) // args.threads)
    print(f"host {platform.node()} shard {args.shard}: {len(tasks)} tasks, procs={procs} threads={args.threads}", flush=True)
    meta = dict(argv=sys.argv, host=platform.node(), time_utc=dt.datetime.now(dt.timezone.utc).isoformat(), shard=args.shard, procs=procs,
                binary=BIN, binary_sha256=hashlib.sha256(open(BIN, "rb").read()).hexdigest(), base_seed=BASE_SEED, n_tasks=len(tasks))
    os.makedirs(f"{RUNS}/logs", exist_ok=True)
    json.dump(meta, open(f"{RUNS}/logs/sched_sweep_meta_shard{k}.json", "w"), indent=1)
    counter = mp.Value("i", 0)
    ps = [mp.get_context("fork").Process(target=worker, args=(i, order, counter, args)) for i in range(procs)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    print("shard finished", flush=True)


if __name__ == "__main__":
    main()
