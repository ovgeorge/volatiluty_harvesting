#!/bin/sh
# Fetch the upstream simulator at the pinned commit and build the three binaries used in this study.
#   upstream-minisim  unmodified
#   patched-minisim   + patches/0001 (output only: honours --out-skip, full precision, counters)
#   sched-minisim     + patches/0002 (optional "schedule" key: fee, lp_profit_fraction, adjustment_step, boost_rate change in time)
# Upstream sources are not redistributed here; see their LICENSE.md.
set -e
cd "$(dirname "$0")"
C=$(cat UPSTREAM_COMMIT)
[ -d _upstream ] || git clone https://github.com/Shimuuar/cryptopool-simulator.git _upstream
git -C _upstream checkout -q "$C"
cp -n _upstream/json.hpp .
for d in upstream-minisim patched-minisim sched-minisim; do [ -d $d ] || cp -r _upstream/minisim $d; done
[ -f patched-minisim/.patched ] || { (cd patched-minisim && patch -p1 < ../patches/0001-output-only-skip-precision-diagnostics.patch) && touch patched-minisim/.patched; }
[ -f sched-minisim/.patched ] || { (cd sched-minisim && patch -p1 < ../patches/0001-output-only-skip-precision-diagnostics.patch && patch -p1 < ../patches/0002-parameter-schedule.patch) && touch sched-minisim/.patched; }
for d in upstream-minisim patched-minisim sched-minisim; do make -C $d minisim; done
