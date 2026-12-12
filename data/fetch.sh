#!/bin/sh
# Download the input data bundle (232 MB) and unpack it into the repository:
#   market/*_12s.npz                      12-second price series (wrapper/crvUSD for WBTC, cbBTC, tBTC; BTC/USD)
#   onchain/<pool>_{events,swaps,donations,liquidity}.parquet   decoded pool tables of the six pools
# Set VH_DATA_TAR to a local copy to skip the download.
set -e
cd "$(dirname "$0")/.."
URL=https://github.com/ovgeorge/volatiluty_harvesting/releases/download/data-v2/vh-data-v2.tar
if [ -n "$VH_DATA_TAR" ]; then tar xf "$VH_DATA_TAR"; else curl -L --fail -o /tmp/vh-data-v2.$$.tar "$URL" && tar xf /tmp/vh-data-v2.$$.tar && rm /tmp/vh-data-v2.$$.tar; fi
rm -f SHA256SUMS
sha256sum -c --quiet data/SHA256SUMS && echo "data bundle unpacked and verified"
