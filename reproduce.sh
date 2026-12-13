#!/bin/sh
# Rebuild the results of the README from the input data.
#   ./reproduce.sh quick [N]   actual price path only: 12 simulator tasks; every table and figure except the grey dots
#                              (64 alternative paths) of the "stability" figure, which keep their stored values
#   ./reproduce.sh full  [N]   also the 64 sign-randomized paths per pool and price series: 780 tasks
# N = parallel processes (default 4). Needs git, make, g++ (C++20), curl, uv.
set -e
MODE=${1:-quick}; N=${2:-4}
cd "$(dirname "$0")"
./sim/build.sh
[ -f market/btc_usd_12s.npz ] || ./data/fetch.sh
cd sim
./py -m pytest harness/tests -q
./py ../runs/scripts/s03_onchain.py --procs "$N"          # on-chain measures of every window
./py ../runs/scripts/s10_sched_units.py                    # configurations: parameter schedule and donation rates from chain data
# finished simulator tasks are kept in runs/out_sched and skipped on a rerun; set them aside when the
# configurations, the price series or the simulator patches have changed
stamp=$(cat ../runs/units_sched/*.json patches/* UPSTREAM_COMMIT | sha256sum | cut -d' ' -f1)
if [ -d ../runs/out_sched ] && [ "$(cat ../runs/out_sched/.inputs 2>/dev/null)" != "$stamp" ]; then
    mv ../runs/out_sched "../runs/out_sched.old.$$"; fi
mkdir -p ../runs/out_sched; echo "$stamp" > ../runs/out_sched/.inputs
if [ "$MODE" = full ]; then ./py ../runs/scripts/s11_sched_sweep.py --procs "$N" --threads 1
else cp ../runs/tables/sim_sched_terminal.parquet ../runs/tables/.stored_terminal.parquet
     ./py ../runs/scripts/s11_sched_sweep.py --procs "$N" --threads 1 --arms P0; fi
./py ../runs/scripts/s12_sched_collect.py                  # simulator tables
[ "$MODE" = full ] || { ./py ../runs/scripts/merge_quick_terminal.py; }
./py ../runs/scripts/s09_terms.py                          # fees, donations, re-peg loss, open loss: chain and simulator
./py ../runs/scripts/s14_variance_ratio.py > /dev/null    # variance ratios of the price series
./py ../runs/scripts/s15_autumn_2026_legacy.py > /dev/null   # legacy pools through autumn 2026 (section 3.3)
./py ../docs/make_figures.py
echo "done: tables in runs/tables, figures in docs"
