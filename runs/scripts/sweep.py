#!/usr/bin/env python
"""Stage 2 worker: run every task of every unit (runs/units/*.json) through the patched minisim, with the harness modules
unchanged (sim/harness).  Same measures, arms, seeds and benchmark family as harness/run.py.

Scheduling: global task list (stable order).  Blade k of N first works through tasks k, k+N, ...; afterwards it takes
any task nobody has claimed (claim = mkdir runs/out/<unit>/claims/<task id>, atomic on the shared disk).  A task is done when
its .terminal.parquet exists.  --threads: concurrent single-thread minisim processes per task (minisim --threads 1 always).

A task that raises (crash, non-convergence, empty output) is re-run configuration by configuration; configurations that
still fail are listed in parts/<id>.failed.json with the traceback; the rest of the task is kept.

  ./py ../runs/scripts/sweep.py --shard k/N --procs P --threads 8 [--units glob] [--list]
"""
import argparse, glob, json, os, sys, time, shutil, traceback, hashlib, platform, datetime as dt
import multiprocessing as mp
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, f"{ROOT}/sim/harness")
import benchmarks, measures, minisim_io, paths  # noqa: E402

RUNS = f"{ROOT}/runs"
LABELS = {"5m": 300, "1h": 3600, "1d": 86400, "7d": 7 * 86400}
BASE_SEED = 20261210
BENCH_FEE = 5e-4
VOLUME = minisim_io.BIG_VOLUME
STEP_S = 12
ORDER = {"life": 0, "regime": 1, "legacy_cut": 2, "roll": 3}


def load_units(pattern):
    us = []
    for f in sorted(glob.glob(f"{RUNS}/units/{pattern}.json")):
        u = json.load(open(f))
        us.append(u)
    us.sort(key=lambda u: (ORDER[u["kind"]], u["unit"]))
    return us


def tasks_of(unit):
    out = []
    for src in unit["sources"]:
        for a in unit["arms"]:
            arm = a["arm"]
            if arm in ("P0", "P5"):
                out.append(dict(source=src, arm=arm, L=0, Llabel="", seed=0))
            elif arm in ("P1", "P2"):
                out += [dict(source=src, arm=arm, L=0, Llabel="", seed=s) for s in range(a["seeds"])]
            else:
                for lab in a["L"]:
                    out += [dict(source=src, arm=arm, L=LABELS[lab] // STEP_S, Llabel=lab, seed=s) for s in range(a["seeds"])]
    for tk in out:
        tk["unit"] = unit["unit"]
        tk["id"] = f"{unit['unit']}__{tk['source']}__{tk['arm']}" + (f"_L{tk['Llabel']}" if tk["Llabel"] else "") + f"_s{tk['seed']}"
    return out


def interleave(lists):
    """Round-robin over units so that heavy and light units are mixed within the first-priority classes."""
    out = []
    i = 0
    while any(i < len(l) for l in lists):
        for l in lists:
            if i < len(l):
                out.append(l[i])
        i += 1
    return out


def global_tasks(units):
    by_kind = {}
    for u in units:
        by_kind.setdefault(u["kind"], []).append(tasks_of(u))
    out = []
    for k in sorted(by_kind, key=lambda k: ORDER[k]):
        out += interleave(by_kind[k])
    return out


_src_cache = {}


def window_source(unit, source):
    key = (unit["unit"], source)
    if key not in _src_cache:
        _src_cache.clear()
        d = np.load(f"{ROOT}/market/{source}.npz")
        t = np.asarray(d["t"], np.int64)
        p = np.asarray(d["price"], float)
        m = (t >= unit["start_ts"]) & (t <= unit["end_ts"])
        _src_cache[key] = (t[m], p[m])
    return _src_cache[key]


_unit_cache = {}


def unit_spec(name):
    if name not in _unit_cache:
        _unit_cache.clear()
        _unit_cache[name] = json.load(open(f"{RUNS}/units/{name}.json"))
    return _unit_cache[name]


def one_task(task, threads, workdir):
    unit = unit_spec(task["unit"])
    outdir = f"{RUNS}/out/{unit['unit']}"
    part = f"{outdir}/parts/{task['id']}"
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
    cfgs = unit["configs"]
    wd = os.path.join(workdir, task["id"])
    failed = {}
    rows = [None] * len(cfgs)
    try:
        res = minisim_io.simulate(t, price, cfgs, stride, wd, threads=min(threads, len(cfgs)), volume=VOLUME, tag="j")
        rows = list(res)
    except Exception:
        first_err = traceback.format_exc()
        shutil.rmtree(wd, ignore_errors=True)
        for k, c in enumerate(cfgs):
            try:
                rows[k] = minisim_io.simulate(t, price, [c], stride, wd, threads=1, volume=VOLUME, tag=f"r{k}")[0]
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
        ser.append(m)
        last = m.iloc[[-1]].copy()
        for k in fam:
            last["nreb_" + k] = fam[k].nreb
        last["best_rule"] = best
        last["lnM5_best"] = last["lnM5_" + best]
        last["lnM5_best_u"] = last["lnM5_best"] / last["rv8_total"]
        term.append(last)
        # whether the pool ever ran out of a coin / produced non-finite values
    os.makedirs(f"{outdir}/parts", exist_ok=True)
    if ser:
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
    workdir = f"/dev/shm/mgain-sweep-{os.getpid()}"
    ndone = 0
    t0 = time.time()
    while True:
        with counter.get_lock():
            j = counter.value
            counter.value += 1
        if j >= len(order):
            break
        tk = order[j]
        outdir = f"{RUNS}/out/{tk['unit']}"
        if os.path.exists(f"{outdir}/parts/{tk['id']}.terminal.parquet"):
            continue
        os.makedirs(f"{outdir}/claims", exist_ok=True)
        try:
            os.mkdir(f"{outdir}/claims/{tk['id']}")
        except FileExistsError:
            continue
        except FileNotFoundError:
            os.makedirs(f"{outdir}/claims", exist_ok=True)
            try:
                os.mkdir(f"{outdir}/claims/{tk['id']}")
            except FileExistsError:
                continue
        os.makedirs(f"{outdir}/parts", exist_ok=True)
        ts = time.time()
        try:
            nf = one_task(tk, args.threads, workdir)
            ndone += 1
            if ndone % 5 == 0 or nf:
                print(f"[w{wid}] done {ndone} last={tk['id']} {time.time()-ts:.0f}s failed_configs={nf} elapsed={time.time()-t0:.0f}s", flush=True)
        except Exception:
            print("TASK ERROR", tk["id"], traceback.format_exc(), flush=True)
            try:
                os.rmdir(f"{outdir}/claims/{tk['id']}")        # release for a retry
            except OSError:
                pass
    shutil.rmtree(workdir, ignore_errors=True)
    print(f"[w{wid}] finished, {ndone} tasks", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--procs", type=int, default=0)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--units", default="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--max-load-frac", type=float, default=1.0)
    args = ap.parse_args()
    k, N = map(int, args.shard.split("/"))
    units = load_units(args.units)
    tasks = global_tasks(units)
    own = tasks[k::N]
    rest = [tk for i, tk in enumerate(tasks) if i % N != k]
    order = own + rest
    if args.list:
        print(len(units), "units", len(tasks), "tasks", len(own), "own")
        return
    if args.procs:
        procs = args.procs
    else:
        load = float(open("/proc/loadavg").read().split()[0])
        free = int(os.cpu_count() * args.max_load_frac - load - 6)
        procs = max(1, free // args.threads)
    print(f"host {platform.node()} shard {args.shard}: {len(tasks)} tasks, {len(own)} own, procs={procs} threads={args.threads}", flush=True)
    meta = dict(argv=sys.argv, host=platform.node(), time_utc=dt.datetime.now(dt.timezone.utc).isoformat(), shard=args.shard, procs=procs,
                binary=minisim_io.PATCHED, binary_sha256=hashlib.sha256(open(minisim_io.PATCHED, "rb").read()).hexdigest(),
                base_seed=BASE_SEED, n_tasks=len(tasks))
    os.makedirs(f"{RUNS}/logs", exist_ok=True)
    json.dump(meta, open(f"{RUNS}/logs/sweep_meta_shard{k}.json", "w"), indent=1)
    counter = mp.Value("i", 0)
    ps = [mp.get_context("fork").Process(target=worker, args=(i, order, counter, args)) for i in range(procs)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    print("shard finished", flush=True)


if __name__ == "__main__":
    main()
