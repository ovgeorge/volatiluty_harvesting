#!/usr/bin/env python
"""Start sweep.py shards on blades in detached tmux sessions mgain-<name>-<k> (never blade-a1; no other sessions touched).
  python3 launch.py --name sweep [--blades a2,...] [--threads 8] [--units glob]"""
import argparse, os, shlex, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALL = ["a%d" % i for i in range(2, 11)] + ["b%d" % i for i in range(1, 11)]
ap = argparse.ArgumentParser()
ap.add_argument("--name", default="sweep"); ap.add_argument("--blades", default=",".join(ALL))
ap.add_argument("--threads", type=int, default=8); ap.add_argument("--units", default="*")
a = ap.parse_args()
bl = [b for b in a.blades.split(",") if b != "a1"]
N = len(bl)
os.makedirs(f"{ROOT}/runs/logs", exist_ok=True)
for k, b in enumerate(bl):
    cmd = (f"cd {ROOT}/sim && ./py ../runs/scripts/sweep.py --shard {k}/{N} --threads {a.threads} --units {shlex.quote(a.units)} "
           f"> {ROOT}/runs/logs/{a.name}.{k}.log 2>&1; echo $? > {ROOT}/runs/logs/{a.name}.{k}.done")
    subprocess.run(["ssh", "-o", "BatchMode=yes", f"blade-{b}", f"tmux new-session -d -s mgain-{a.name}-{k} {shlex.quote(cmd)}"], check=True)
    print("started", f"mgain-{a.name}-{k}", "on blade-" + b, flush=True)
