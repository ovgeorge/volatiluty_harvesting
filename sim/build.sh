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
# The patched copies are rebuilt from clean upstream sources whenever the upstream commit or a patch changes.
KEY=$(cat UPSTREAM_COMMIT patches/*.patch | sha256sum | cut -d' ' -f1)
[ -d upstream-minisim ] || cp -r _upstream/minisim upstream-minisim
for d in patched-minisim sched-minisim; do
  if [ "$(cat $d/.patched 2>/dev/null)" != "$KEY" ]; then
    if [ -d $d ]; then mv $d $d.old.$$; fi
    cp -r _upstream/minisim $d
    (cd $d && patch -p1 < ../patches/0001-output-only-skip-precision-diagnostics.patch)
    [ $d = patched-minisim ] || (cd $d && patch -p1 < ../patches/0002-parameter-schedule.patch)
    echo "$KEY" > $d/.patched
  fi
done
for d in upstream-minisim patched-minisim sched-minisim; do make -C $d minisim; done
