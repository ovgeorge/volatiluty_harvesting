#!/usr/bin/env bash
# End-to-end rebuild of the on-chain tables. Run from anywhere: bash scripts/run_all.sh
# Needs: uv; reads ~/datasets and the earlier decode under ~/yb/revenue/work/btc-pools-data-acquisition-20261207/derived/f1.
# Step 03 reads the archive node once and stores the replies under ~/datasets (refuses to overwrite: re-running is a no-op).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work reconciliation
PY="uv run --no-project --with numpy --with pandas --with pyarrow --with pycryptodome python"
$PY scripts/02a_tx_facts.py      > work/02a.log 2>&1
$PY scripts/02_build_pool_tables.py > work/02.log 2>&1
$PY scripts/03_fetch_policy_reads.py > work/03.log 2>&1
$PY scripts/04_daily.py          > work/04.log 2>&1
$PY scripts/05_pools_doc.py      > work/05.log 2>&1
$PY scripts/06_reconcile.py      > work/06.log 2>&1
$PY scripts/07_readme.py         > work/07.log 2>&1
echo done
