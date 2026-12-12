#!/usr/bin/env python
"""Run path arms x pool configurations through the patched minisim and collect measures.

Examples
  # all arms, default configs, README window, 64 seeds, whole machine
  uv run --no-project --with numpy --with pandas --with pyarrow --with scipy python harness/run.py \
      --prices /home/george/tmp/cbbtc-one-block-xcp-replay/btc-market-12s.npz --config harness/configs/default.json \
      --arms P0,P1,P2,P3,P4,P5 --seeds 64 --outdir out/readme --workers 12 --threads-per-job 10
  # collect only (merge parts into terminal.parquet / series_<arm>.parquet)
  ... run.py --outdir out/readme --collect-only
  # shard k of n (for other blades): --shard 3/18

The npz needs `price` and either `t` (unix s) or `first_settlement_utc` + `step_s`.
Window: --start/--end (unix seconds or ISO date, inclusive on both ends).
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, json, os, platform, shutil, sys, time, traceback
import multiprocessing as mp
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import benchmarks, config as cfgmod, measures, minisim_io, paths  # noqa: E402

LABELS = {"1m": 60, "5m": 300, "1h": 3600, "4h": 4 * 3600, "1d": 86400, "7d": 7 * 86400, "30d": 30 * 86400}


def load_npz(fn, key="price"):
    d = np.load(fn)
    price = np.asarray(d[key], float)
    if "t" in d.files:
        t = np.asarray(d["t"], np.int64)
    else:
        t = int(d["first_settlement_utc"]) + int(d["step_s"]) * np.arange(len(price), dtype=np.int64)
    return t, price


def parse_time(s):
    if s is None:
        return None
    try:
        return int(s)
    except ValueError:
        return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())


def window(t, price, start, end):
    m = np.ones(len(t), bool)
    if start is not None:
        m &= t >= start
    if end is not None:
        m &= t <= end
    return t[m], price[m]


def record_indices(n, stride):
    idx = np.arange(0, n, stride)
    if idx[-1] != n - 1:
        idx = np.concatenate([idx, [n - 1]])
    return idx


def make_tasks(sources, arms, seeds, block_steps):
    tasks = []
    for src in sources:
        for arm in arms:
            if arm in ("P0", "P5"):
                tasks.append(dict(source=src, arm=arm, L=0, Llabel="", seed=0))
            elif arm in ("P1", "P2"):
                tasks += [dict(source=src, arm=arm, L=0, Llabel="", seed=s) for s in range(seeds)]
            elif arm in ("P3", "P4"):
                for lab, L in block_steps.items():
                    tasks += [dict(source=src, arm=arm, L=L, Llabel=lab, seed=s) for s in range(seeds)]
            else:
                raise ValueError(arm)
    for tk in tasks:
        tk["id"] = f"{tk['source']}__{tk['arm']}" + (f"_L{tk['Llabel']}" if tk["Llabel"] else "") + f"_s{tk['seed']}"
    return tasks


def run_task(args):
    task, ctx = args
    part = os.path.join(ctx["outdir"], "parts", task["id"])
    if os.path.exists(part + ".terminal.parquet"):
        return task["id"], "skip", 0.0
    t0 = time.time()
    try:
        t, price0 = ctx["sources"][task["source"]]
        price = paths.make_path(price0, task["arm"], task["L"], task["seed"], ctx["base_seed"])
        n = len(price)
        stride_steps = ctx["stride_p0"] if task["arm"] == "P0" else ctx["stride_other"]
        idx = record_indices(n, stride_steps)
        fam = benchmarks.default_family(price, ctx["step_s"], ctx["bench_fee"], ctx["bench_legs"])
        bench = {k: v.value(idx) for k, v in fam.items()}
        cfgs = ctx["configs"]
        wd = os.path.join(ctx["workdir"], task["id"])
        rows = minisim_io.simulate(t, price, cfgs, stride_steps, wd, threads=min(ctx["threads"], len(cfgs)),
                                   volume=ctx["volume"], tag="j")
        shutil.rmtree(wd, ignore_errors=True)
        rv_total = measures.realized_variance(price)
        x_net_total = float(np.log(price[-1] / price[0]))
        # terminal benchmark info (path-level, config independent)
        term_b = {k: float(v.value(np.array([n - 1]))[0]) for k, v in fam.items()}
        best = max(term_b, key=term_b.get)
        ser, term = [], []
        for c, r in zip(cfgs, rows):
            assert list(r["i"].values) == list(idx), (task["id"], c["cid"], len(r), len(idx))
            m = measures.compute(r, price, bench, ctx["step_s"], A=c["A"] if c["curve_name"] != "cp" else None)
            m.insert(0, "cid", c["cid"])
            ser.append(m)
            last = m.iloc[[-1]].copy()
            for k in fam:
                last["nreb_" + k] = fam[k].nreb
            last["best_rule"] = best
            last["lnM5_best"] = last["lnM5_" + best]
            last["lnM5_best_u"] = last["lnM5_best"] / last["rv8_total"]
            term.append(last)
        ser = pd.concat(ser, ignore_index=True)
        term = pd.concat(term, ignore_index=True)
        cfgdf = pd.DataFrame([{k: c[k] for k in ("cid", "curve_name", "A", "fee_bp", "lpf", "boost")} for c in cfgs])
        for df in (ser, term):
            cols = cfgdf.set_index("cid").loc[df["cid"]].reset_index(drop=True)
            for k in ("curve_name", "A", "fee_bp", "lpf", "boost"):
                df.insert(1, k, cols[k].values)
            df.insert(0, "source", task["source"])
            df.insert(1, "arm", task["arm"])
            df.insert(2, "L_steps", task["L"])
            df.insert(3, "L_label", task["Llabel"])
            df.insert(4, "seed", task["seed"])
            df.insert(5, "base_seed", ctx["base_seed"])
        term["rv_total"] = rv_total
        term["x_net_total"] = x_net_total
        term["vr_hold"] = x_net_total ** 2 / rv_total
        term["bench_best_B"] = term_b[best]
        for k, v in term_b.items():
            term["B_" + k] = v
        ser.to_parquet(part + ".series.parquet", index=False)
        pd.DataFrame([{"id": task["id"], **{"B_" + k: float(v) for k, v in term_b.items()}}]).to_parquet(part + ".bench.parquet")
        term.to_parquet(part + ".terminal.parquet", index=False)   # written last: marks the task done
        return task["id"], "ok", time.time() - t0
    except Exception:
        return task["id"], "ERR " + traceback.format_exc(), time.time() - t0


def collect(outdir):
    pd_ = os.path.join(outdir, "parts")
    files = sorted(os.listdir(pd_))
    term = [pd.read_parquet(os.path.join(pd_, f)) for f in files if f.endswith(".terminal.parquet")]
    if not term:
        print("no parts"); return
    term = pd.concat(term, ignore_index=True)
    term.to_parquet(os.path.join(outdir, "terminal.parquet"), index=False)
    by_arm = {}
    for f in files:
        if f.endswith(".series.parquet"):
            arm = f.split("__")[1].split("_")[0]
            by_arm.setdefault(arm, []).append(os.path.join(pd_, f))
    for arm, fs in by_arm.items():
        pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True).to_parquet(os.path.join(outdir, f"series_{arm}.parquet"), index=False)
    print(f"collected {len(term)} terminal rows from {len(by_arm)} arms into {outdir}")


def idle_cores():
    try:
        l1 = float(open("/proc/loadavg").read().split()[0])
        return max(1, os.cpu_count() - int(l1) - 2)
    except Exception:
        return os.cpu_count()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prices", nargs="+", help="npz files (price + t or first_settlement_utc/step_s)")
    ap.add_argument("--price-key", default="price")
    ap.add_argument("--start"); ap.add_argument("--end")
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "configs", "default.json"))
    ap.add_argument("--arms", default="P0,P1,P2,P3,P4,P5")
    ap.add_argument("--seeds", type=int, default=64)
    ap.add_argument("--block-lengths", default="1m,5m,1h,4h,1d,7d,30d")
    ap.add_argument("--base-seed", type=int, default=20261210)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--workers", type=int, default=0, help="parallel minisim jobs (0: from idle cores)")
    ap.add_argument("--threads-per-job", type=int, default=8, help="concurrent single-thread minisim processes per task")
    ap.add_argument("--stride-p0", type=int, default=3600, help="seconds between recorded rows, arm P0")
    ap.add_argument("--stride-other", type=int, default=86400, help="seconds between recorded rows, other arms")
    ap.add_argument("--bench-fee", type=float, default=5e-4)
    ap.add_argument("--bench-legs", type=int, default=1)
    ap.add_argument("--volume", type=float, default=minisim_io.BIG_VOLUME)
    ap.add_argument("--shard", default="0/1", help="k/n: run tasks k, k+n, ...")
    ap.add_argument("--workdir", default=None, help="scratch dir (default /dev/shm/minisim-<pid>)")
    ap.add_argument("--collect-only", action="store_true")
    ap.add_argument("--max-tasks", type=int, default=0)
    a = ap.parse_args(argv)
    os.makedirs(os.path.join(a.outdir, "parts"), exist_ok=True)
    if a.collect_only:
        collect(a.outdir); return
    start, end = parse_time(a.start), parse_time(a.end)
    sources, step_s = {}, None
    for fn in a.prices:
        t, p = load_npz(fn, a.price_key)
        t, p = window(t, p, start, end)
        s = int(np.median(np.diff(t)))
        assert step_s in (None, s), "mixed step sizes"
        step_s = s
        name = os.path.splitext(os.path.basename(fn))[0]
        assert name not in sources, "duplicate source name " + name
        sources[name] = (t, p)
    block_steps = {lab: LABELS[lab] // step_s for lab in a.block_lengths.split(",")}
    arms = a.arms.split(",")
    tasks = make_tasks(list(sources), arms, a.seeds, block_steps)
    k, n = map(int, a.shard.split("/"))
    tasks = tasks[k::n]
    if a.max_tasks:
        tasks = tasks[:a.max_tasks]
    configs = cfgmod.expand(a.config)
    threads = max(1, min(a.threads_per_job, len(configs)))
    workers = a.workers or max(1, idle_cores() // threads)
    workdir = a.workdir or f"/dev/shm/minisim-{os.getpid()}"
    ctx = dict(outdir=a.outdir, sources=sources, configs=configs, step_s=step_s, base_seed=a.base_seed,
               stride_p0=a.stride_p0 // step_s, stride_other=a.stride_other // step_s, bench_fee=a.bench_fee,
               bench_legs=a.bench_legs, volume=a.volume, threads=threads, workdir=workdir)
    if k == 0:
        meta = dict(args=vars(a), argv=sys.argv, host=platform.node(), time_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                    binary=minisim_io.PATCHED, binary_sha256=hashlib.sha256(open(minisim_io.PATCHED, "rb").read()).hexdigest(),
                    n_tasks_total=len(make_tasks(list(sources), arms, a.seeds, block_steps)), n_configs=len(configs),
                    config_ids=[c["cid"] for c in configs],
                    sources={s: dict(n=len(v[0]), t0=int(v[0][0]), t1=int(v[0][-1])) for s, v in sources.items()})
        json.dump(meta, open(os.path.join(a.outdir, "meta.json"), "w"), indent=1, default=str)
    print(f"{len(tasks)} tasks (shard {a.shard}), {len(configs)} configs, {workers} workers x {threads} threads", flush=True)
    t0 = time.time()
    done = 0
    with mp.get_context("fork").Pool(workers) as pool:
        for tid, st, secs in pool.imap_unordered(run_task, [(tk, ctx) for tk in tasks]):
            done += 1
            if st.startswith("ERR"):
                print("ERROR", tid, st, flush=True)
            elif done % 10 == 0 or done == len(tasks):
                print(f"[{done}/{len(tasks)}] {tid} {st} {secs:.0f}s elapsed {time.time()-t0:.0f}s", flush=True)
    shutil.rmtree(workdir, ignore_errors=True)
    if a.shard == "0/1":
        collect(a.outdir)


if __name__ == "__main__":
    main()
