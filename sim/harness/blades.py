#!/usr/bin/env python
"""Fan a run.py command out over blades (shards of the task list), each in its own detached tmux session.

  ./py harness/blades.py --name t1 --blades a2,a3,... -- --prices ... --outdir ... [run.py args]
Every blade runs `run.py <args> --shard k/N`; parts land on the shared disk; afterwards run
`run.py --outdir ... --collect-only`.  Only tmux sessions named mgain-<name>-<k> are created/inspected.
Never uses blade-a1.  --wait blocks until all shards write their .done file.
"""
import argparse, os, shlex, subprocess, sys, time

SIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALL = ["a%d" % i for i in range(2, 11)] + ["b%d" % i for i in range(1, 11)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--blades", default=",".join(ALL))
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("rest", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    rest = a.rest[1:] if a.rest and a.rest[0] == "--" else a.rest
    blades = [b for b in a.blades.split(",") if b != "a1"]
    N = len(blades)
    logdir = os.path.join(SIM, "validation", "logs")
    os.makedirs(logdir, exist_ok=True)
    for k, b in enumerate(blades):
        done = f"{logdir}/{a.name}.{k}.done"
        if os.path.exists(done):
            os.remove(done)
        cmd = (f"cd {shlex.quote(SIM)} && ./py harness/run.py {' '.join(shlex.quote(x) for x in rest)} --shard {k}/{N} "
               f"> {logdir}/{a.name}.{k}.log 2>&1; echo $? > {done}")
        sess = f"mgain-{a.name}-{k}"
        subprocess.run(["ssh", "-o", "BatchMode=yes", f"blade-{b}", f"tmux new-session -d -s {sess} {shlex.quote(cmd)}"], check=True)
        print("started", sess, "on blade-" + b, flush=True)
    if a.wait:
        while not all(os.path.exists(f"{logdir}/{a.name}.{k}.done") for k in range(N)):
            time.sleep(20)
        print("all shards done:", [open(f"{logdir}/{a.name}.{k}.done").read().strip() for k in range(N)])


if __name__ == "__main__":
    main()
