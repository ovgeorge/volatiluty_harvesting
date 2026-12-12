"""Quick mode only: keep the freshly computed actual-path rows and take the 64 alternative-path rows from the stored table."""
import os, sys, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RUNS
new = pd.read_parquet(f"{RUNS}/tables/sim_sched_terminal.parquet")
old = pd.read_parquet(f"{RUNS}/tables/.stored_terminal.parquet")
pd.concat([new[new.arm == "P0"], old[old.arm != "P0"]], ignore_index=True).to_parquet(f"{RUNS}/tables/sim_sched_terminal.parquet", index=False)
os.remove(f"{RUNS}/tables/.stored_terminal.parquet")
