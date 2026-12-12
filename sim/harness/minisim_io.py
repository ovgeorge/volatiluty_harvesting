"""Write minisim jobs, run the patched binary, parse its rows."""
from __future__ import annotations
import json, os, subprocess, shutil, tempfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PATCHED = os.path.join(HERE, "..", "patched-minisim", "minisim")
UPSTREAM = os.path.join(HERE, "..", "upstream-minisim", "minisim")
BIG_VOLUME = 1e12


def write_series(path, t, price, volume=BIG_VOLUME):
    t = np.asarray(t, np.int64)
    price = np.asarray(price, float)
    parts = ["[%d,%s,%s]" % (a, repr(float(b)), repr(float(volume))) for a, b in zip(t.tolist(), price.tolist())]
    with open(path, "w") as f:
        f.write("[" + ",\n".join(parts) + "]")


def write_job(path, minisim_configs, datafile):
    job = {"configuration": minisim_configs,
           "datafile": [{"source": "time_series", "file": os.path.abspath(datafile)}], "debug": 0}
    with open(path, "w") as f:
        json.dump(job, f)


def _cmd(job, outprefix, skip, binary):
    # --threads 1 ALWAYS: upstream sim-threading.cpp takes its queue lock with an unnamed temporary
    # (`TakenMutex(param->lock_queue);`), which is released at once, so with >1 thread two workers can pop the
    # same task and others never run (empty/truncated output files).  We parallelise over processes instead.
    return [binary, job, "--threads", "1", "--out-json", outprefix, "--out-skip", str(skip)]


def run_minisim(job, outprefix, skip, threads=1, binary=PATCHED, resfile=None, stdout_path=None):
    cmd = _cmd(job, outprefix, skip, binary)
    if resfile:
        cmd += ["-r", resfile]
    with open(stdout_path or os.devnull, "w") as so:
        r = subprocess.run(cmd, stdout=so, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError("minisim failed: " + r.stderr[-2000:])


def read_rows(prefix, k):
    with open(f"{prefix}{k}.json") as f:
        return pd.DataFrame(json.load(f))


def simulate(t, price, configs, skip, workdir, threads=1, volume=BIG_VOLUME, binary=PATCHED, tag="job", keep=False):
    """Run all configs (list of expanded configs from config.expand) on one path, split over `threads` single-thread
    minisim processes.  Returns a list of DataFrames (rows), one per config, in order."""
    os.makedirs(workdir, exist_ok=True)
    data = os.path.join(workdir, f"{tag}.series.json")
    write_series(data, t, price, volume)
    nproc = max(1, min(int(threads), len(configs)))
    chunks = [list(range(k, len(configs), nproc)) for k in range(nproc)]   # interleaved: balances cheap/expensive configs
    procs, files = [], []
    try:
        for k, ch in enumerate(chunks):
            job = os.path.join(workdir, f"{tag}.job{k}.json")
            write_job(job, [configs[c]["minisim"] for c in ch], data)
            pre = os.path.join(workdir, f"{tag}.out{k}_")
            files.append((job, pre, ch))
            procs.append(subprocess.Popen(_cmd(job, pre, skip, binary), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True))
        errs = [p.communicate()[1] for p in procs]
        for p, e in zip(procs, errs):
            if p.returncode != 0:
                raise RuntimeError("minisim failed: " + e[-2000:])
        out = [None] * len(configs)
        for job, pre, ch in files:
            for j, c in enumerate(ch):
                df = read_rows(pre, j)
                if len(df) == 0:
                    raise RuntimeError(f"empty minisim output for config {configs[c]['cid']}")
                out[c] = df
        return out
    finally:
        if not keep:
            for job, pre, ch in files:
                for j in range(len(ch)):
                    try: os.remove(f"{pre}{j}.json")
                    except OSError: pass
                try: os.remove(job)
                except OSError: pass
            try: os.remove(data)
            except OSError: pass
