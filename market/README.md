# Market price inputs: crvUSD per wrapper token, 12-second slot grid

## How to read this document

**What it is.** The four 12-second price series that drive the simulator in README.md (section 2, Prices), with the facts needed to judge them: how each is assembled, how often it actually changes, gaps, and realized variance by month. Built in December 2026 from primary data that is not part of this repository. It supports README.md section 3.4, which compares fees with the loss to arbitrage measured on BTC/USD and on each wrapper series; the tables here show why the wrapper series carry extra 12-second variance (their legs update at different rates).

| Term | Meaning |
|---|---|
| wrapper | one of the three BTC tokens held by the pools: WBTC, cbBTC or tBTC |
| wrapper series | the price of the wrapper in crvUSD (`wbtc_crvusd` and so on), in crvUSD per token; README.md calls it the wrapper own-price series |
| `btc_usd` | BTC/USD, in US dollars; README.md uses it only in labelled comparisons (its default is the wrapper series) |
| slot, fresh, forward-filled | a slot is one 12-second step of the grid; it is fresh if an Ethereum block exists in it, and forward-filled (the previous price repeated) if not |
| log return | ln(price at the end of a slot / price at its start), a plain fraction (0.01 is 1 point) |
| RV | realized variance: the sum of squared log returns inside a calendar month at the stated sampling interval, annualised (a fraction of variance per year, not a volatility and not a percentage) |
| RV/8 | annualised RV divided by 8, in percent per year; the constant-product loss to arbitrage that README.md uses as its yardstick |

All files here are derived data; built by `scripts/build_series.py` then `scripts/analyze.py` (run in that order, `uv run --no-project --with numpy --with pandas --with pyarrow python scripts/<name>.py`). No primary data was downloaded or written for these files (primary data is not part of this repository).

## Files

| file | contents |
|---|---|
| `wbtc_crvusd_12s.npz` | WBTC/crvUSD |
| `cbbtc_crvusd_12s.npz` | cbBTC/crvUSD |
| `tbtc_crvusd_12s.npz` | tBTC/crvUSD |
| `btc_usd_12s.npz` | BTC/USD (Binance BTCUSDT x Coinbase USDT-USD) |
| `rv_signature_by_month.csv` | realized variance table (long format) |

Schema of every npz: `t` int64 unix seconds, strictly increasing, 12 s apart, every value is 11 mod 12 (Ethereum slot times); `price` float64; `fresh` bool (True: an Ethereum block with this slot timestamp exists in the panel, False: no block in that slot, price forward-filled from the previous slot); `block` int64 (block number of the row used; for forward-filled slots, the last earlier block). `fresh` and `block` are identical across the four files.

## Source and construction

Source: `v2/block_panel.parquet` of the block-level price panel (primary data, not part of this repository; the scripts read it from the directory named by `VH_DATASETS`) (rows with `t_utc_s` >= 2025-09-23 00:00:00 UTC, blocks 23,422,006 to 26,517,182) concatenated with `v2_extension_to_26562877/block_panel.parquet` of the same panel (blocks 26,517,183 to 26,562,877, 2026-11-29 to 2026-12-05). The extension reproduces the earlier extension exactly on shared blocks per the manifest, so `v2_extension_to_26557225` is not used. `v1` is not used (it lacks the quotes of 2025-09-23 00:00 to 22:58). Block numbers are contiguous across the join (asserted). The panel carries no NaN in the used columns.

Formulas, per block row: `wbtc_crvusd = WBTC_USD / crvUSD_USD`, `cbbtc_crvusd = cbBTC_USD / crvUSD_USD`, `tbtc_crvusd = tBTC_USD / crvUSD_USD`, `btc_usd = BTC_USD` (as stored). The panel stamps a block row with the block's own timestamp but uses only observations available strictly before it (Curve quote of the previous block, Binance seconds before the stamp, last completed Coinbase minute), per the README of the panel itself (not part of this repository).

Coverage: 2025-09-23 00:00:11 to 2026-12-05 08:48:23 UTC, 3,156,242 slots, 3,140,872 fresh, 15,370 forward-filled (0.487 percent). Earliest stored date is 2025-09-23 (panel block grid start); latest stored block is 26,562,877. Nothing is missing from the store for this range.

## How the underlying marks are formed (read this before using 12 s variance)

* WBTC/USD = Binance WBTCUSDT last non-empty second x Coinbase USDT-USD last completed 1-minute candle. WBTCUSDT trades sparsely: the age of the last Binance WBTC trade at a block has the distribution below.
* cbBTC/USD and tBTC/USD = WBTC/USD x a Curve cross (cbBTC/WBTC and tBTC/WBTC `get_dy` of one whole token each way, sqrt of forward/reverse, fee cancelled). No CEX market exists for cbBTC or tBTC, so their USD marks are the WBTC mark times an on-chain cross; their price moves are WBTC (sparse Binance) plus the Curve cross.
* crvUSD/USD = sqrt(q_USDC x USDCUSDT x q_USDT) x USDT/USD from two Curve crvUSD pools, Binance USDCUSDT and Coinbase USDT-USD (a 1-minute candle, so it changes at most once a minute).
* BTC/USD = Binance BTCUSDT last non-empty second x Coinbase USDT-USD 1-minute.
* Each wrapper/crvUSD series therefore mixes legs with different update rates. The table gives the share of consecutive blocks (12 s) on which each component value actually changed (block grid, blocks with consecutive timestamps and gaps alike):

| component | share of consecutive blocks where value changed |
|---|---|
| WBTC/USD (Binance WBTCUSDT x USDT/USD) | 0.4081 |
| Binance WBTCUSDT leg alone (WBTC_USD/usdt_usd) | 0.3242 |
| BTC/USD (Binance BTCUSDT x USDT/USD) | 0.8682 |
| USDT/USD (Coinbase 1-min candle) | 0.1360 |
| Curve cbBTC/WBTC cross | 0.0135 |
| Curve tBTC/WBTC cross | 0.0569 |
| crvUSD/USD (two Curve pools, USDCUSDT, USDT/USD) | 0.6214 |
| qblock cbBTC/WBTC | 1.0000 |
| qblock tBTC/WBTC | 1.0000 |
| qblock crvUSD/USDC | 1.0000 |
| qblock crvUSD/USDT | 1.0000 |

Note: the Curve cbBTC/WBTC and tBTC/WBTC crosses change on only a small share of blocks (table above): these marks move only when a trade or rebalance changes the pool quote, so the wrapper-specific part of cbBTC and tBTC is a step series on a thin venue. The WBTC/USD leg is a Binance trade price that is stale for a median of 24 s. The USDT-USD factor cancels in the ratio wrapper/crvUSD. The crvUSD leg changes on 62 percent of blocks (Curve quotes and Binance USDCUSDT), and its quote noise is part of every wrapper/crvUSD series; at 12 s the wrapper/crvUSD RV exceeds the BTC/USD RV in most months and falls toward it at longer intervals (see tables).


Blocks since the Curve quote was taken (`block_number - qblock`):

| quote | mean | median | 99th | 99.9th | max |
|---|---|---|---|---|---|
| cbbtc_wbtc | 1.000 | 1 | 1 | 1 | 4 |
| tbtc_wbtc | 1.000 | 1 | 1 | 1 | 4 |
| crvusd_usdc | 1.000 | 1 | 1 | 1 | 4 |
| crvusd_usdt | 1.000 | 1 | 1 | 1 | 4 |

Age in seconds of the underlying Binance / Coinbase observation at each block:

| source | median | 95th | 99th | 99.9th | max |
|---|---|---|---|---|---|
| age_wbtcusdt | 24.000 | 237.000 | 483.000 | 962.000 | 3078.0 |
| age_btcusdt | 0.000 | 1.000 | 2.000 | 4.000 | 12.0 |
| age_usdt_usd | 35.000 | 59.000 | 71.000 | 3707.000 | 23699.0 |

Measured on the final 12 s series (share of consecutive slots with exactly zero log return; second column restricts to pairs where both slots are fresh):

| series | zero-return share, all slots | both slots fresh | median abs 12 s log return | 99th | 99.9th | 99.99th |
|---|---|---|---|---|---|---|
| wbtc_crvusd | 0.3057 | 0.3028 | 5.00e-06 | 1.31e-03 | 2.75e-03 | 5.69e-03 |
| cbbtc_crvusd | 0.3047 | 0.3018 | 5.00e-06 | 1.31e-03 | 2.75e-03 | 5.73e-03 |
| tbtc_crvusd | 0.3032 | 0.3003 | 5.00e-06 | 1.31e-03 | 2.76e-03 | 5.84e-03 |
| btc_usd | 0.1360 | 0.1322 | 8.01e-05 | 1.04e-03 | 2.20e-03 | 4.66e-03 |

Meaning: where the zero-return share is high, the 12 s grid is carrying a mark that did not move in that slot (trade-less WBTCUSDT second, Coinbase 1-minute USDT-USD) and 12 s realized variance is understated relative to a continuously observed price; compare the RV signature tables below (RV that rises with the sampling interval at short intervals is the footprint of this).

## Gaps (slots with no block; forward-filled)

Identical for all four series. Gap length is the number of consecutive empty slots (a run of k empty slots means a k+1 slot = 12(k+1) s step between blocks).

| missing slots in a row | number of runs | slots |
|---|---|---|
| 1 | 15071 | 15071 |
| 2 | 133 | 266 |
| 3 | 7 | 21 |
| 4 | 3 | 12 |

Total runs 15,214, total missing slots 15,370. Longest runs, one by one:

| first empty slot (UTC) | empty slots | duration s |
|---|---|---|
| 2025-12-04 03:30:35 | 4 | 48 |
| 2025-12-04 03:49:23 | 4 | 48 |
| 2026-03-12 20:38:35 | 4 | 48 |
| 2025-12-04 03:26:23 | 3 | 36 |
| 2025-12-04 03:31:35 | 3 | 36 |
| 2025-12-04 04:30:11 | 3 | 36 |
| 2025-12-04 04:30:59 | 3 | 36 |
| 2025-12-04 04:43:47 | 3 | 36 |
| 2025-12-04 07:07:47 | 3 | 36 |
| 2026-02-03 10:24:23 | 3 | 36 |

No block-grid gap is a data outage: blocks are contiguous (every block number present); empty slots are missed Ethereum proposals only.

## Per-series facts

### wbtc_crvusd (WBTC/crvUSD)

* price range 42067.4 at 2026-12-04 23:09:35 to 126224 at 2025-10-06 18:58:35; first 112755, last 45366.4.
* runs of exactly unchanged price: 598,266 runs, median length 2 slots, 99th pct 6, longest below.
  * unchanged 25 slots (300 s) from 2026-05-22 05:43:11
  * unchanged 23 slots (276 s) from 2026-08-18 22:53:35
  * unchanged 23 slots (276 s) from 2026-11-07 06:45:59
  * unchanged 20 slots (240 s) from 2026-10-07 06:44:35
  * unchanged 19 slots (228 s) from 2026-06-12 21:32:35
* Largest absolute 12 s log returns (listed, not removed; whether any is a data error is your call):

  | slot end (UTC) | block | log return | slot fresh, prev fresh |
  |---|---|---|---|
  | 2026-10-29 20:45:35 | 26300876 | -0.03821 | True, True |
  | 2025-10-10 22:22:11 | 23550277 | -0.03629 | True, True |
  | 2025-10-10 22:22:23 | 23550278 | +0.03180 | True, True |
  | 2026-10-29 21:09:35 | 26300994 | -0.02883 | True, True |
  | 2026-12-04 23:10:11 | 26559991 | +0.02756 | True, True |
  | 2026-10-29 20:49:47 | 26300896 | -0.02139 | True, True |
  | 2025-10-10 21:19:23 | 23549965 | -0.01999 | True, True |
  | 2026-02-05 15:30:35 | 24391533 | +0.01922 | True, True |
  | 2025-10-10 21:20:23 | 23549970 | +0.01913 | True, True |
  | 2026-02-02 03:21:47 | 24366456 | +0.01839 | True, True |

### cbbtc_crvusd (cbBTC/crvUSD)

* price range 42094.4 at 2026-12-04 23:09:35 to 126228 at 2025-10-06 18:58:35; first 112750, last 45484.8.
* runs of exactly unchanged price: 595,172 runs, median length 2 slots, 99th pct 6, longest below.
  * unchanged 25 slots (300 s) from 2026-06-13 02:10:11
  * unchanged 23 slots (276 s) from 2026-08-18 22:53:35
  * unchanged 23 slots (276 s) from 2026-11-07 06:45:59
  * unchanged 22 slots (264 s) from 2026-08-01 05:35:11
  * unchanged 18 slots (216 s) from 2026-05-05 09:42:35
* Largest absolute 12 s log returns (listed, not removed; whether any is a data error is your call):

  | slot end (UTC) | block | log return | slot fresh, prev fresh |
  |---|---|---|---|
  | 2026-10-29 20:45:35 | 26300876 | -0.03821 | True, True |
  | 2025-10-10 22:22:11 | 23550277 | -0.03629 | True, True |
  | 2026-12-03 12:11:11 | 26549528 | -0.03211 | True, True |
  | 2025-10-10 22:22:23 | 23550278 | +0.03180 | True, True |
  | 2026-10-29 21:09:35 | 26300994 | -0.02883 | True, True |
  | 2026-12-04 23:10:11 | 26559991 | +0.02756 | True, True |
  | 2026-10-29 20:49:47 | 26300896 | -0.02139 | True, True |
  | 2025-10-10 21:19:23 | 23549965 | -0.01999 | True, True |
  | 2026-02-05 15:30:35 | 24391533 | +0.01922 | True, True |
  | 2025-10-10 21:20:23 | 23549970 | +0.01913 | True, True |

### tbtc_crvusd (tBTC/crvUSD)

* price range 41798.5 at 2026-12-04 23:09:35 to 125882 at 2025-10-06 18:58:35; first 112503, last 45366.2.
* runs of exactly unchanged price: 593,371 runs, median length 2 slots, 99th pct 6, longest below.
  * unchanged 23 slots (276 s) from 2026-08-18 22:53:35
  * unchanged 18 slots (216 s) from 2026-05-05 09:42:35
  * unchanged 18 slots (216 s) from 2026-05-12 10:10:35
  * unchanged 18 slots (216 s) from 2026-08-11 21:54:59
  * unchanged 18 slots (216 s) from 2026-11-07 01:42:23
* Largest absolute 12 s log returns (listed, not removed; whether any is a data error is your call):

  | slot end (UTC) | block | log return | slot fresh, prev fresh |
  |---|---|---|---|
  | 2026-10-29 20:45:35 | 26300876 | -0.03821 | True, True |
  | 2025-10-10 22:22:11 | 23550277 | -0.03629 | True, True |
  | 2025-10-10 22:22:23 | 23550278 | +0.03180 | True, True |
  | 2026-10-29 21:09:35 | 26300994 | -0.02838 | True, True |
  | 2026-12-04 23:10:11 | 26559991 | +0.02768 | True, True |
  | 2026-11-21 03:32:11 | 26460806 | -0.02268 | True, True |
  | 2026-01-31 18:44:59 | 24356729 | +0.02133 | True, True |
  | 2026-10-29 20:49:47 | 26300896 | -0.02131 | True, True |
  | 2025-10-10 21:19:23 | 23549965 | -0.01999 | True, True |
  | 2026-01-31 18:21:35 | 24356613 | +0.01950 | True, True |

### btc_usd (BTC/USD (Binance BTCUSDT x Coinbase USDT-USD))

* price range 41944.3 at 2026-12-04 23:09:35 to 126282 at 2025-10-06 18:58:23; first 112698, last 45177.9.
* runs of exactly unchanged price: 322,147 runs, median length 2 slots, 99th pct 5, longest below.
  * unchanged 16 slots (192 s) from 2026-01-01 06:55:23
  * unchanged 16 slots (192 s) from 2026-10-17 17:27:23
  * unchanged 15 slots (180 s) from 2026-09-23 06:39:11
  * unchanged 14 slots (168 s) from 2026-09-06 06:06:59
  * unchanged 13 slots (156 s) from 2025-10-18 23:41:35
* Largest absolute 12 s log returns (listed, not removed; whether any is a data error is your call):

  | slot end (UTC) | block | log return | slot fresh, prev fresh |
  |---|---|---|---|
  | 2025-10-10 21:36:11 | 23550048 | +0.03703 | True, True |
  | 2025-10-10 21:37:11 | 23550053 | -0.03145 | True, True |
  | 2025-10-10 21:39:11 | 23550063 | -0.02329 | True, True |
  | 2026-12-04 23:10:11 | 26559991 | +0.02266 | True, True |
  | 2025-10-10 21:47:11 | 23550103 | +0.02256 | True, True |
  | 2025-10-10 21:19:23 | 23549965 | -0.02113 | True, True |
  | 2025-10-10 21:20:11 | 23549969 | -0.01988 | True, True |
  | 2025-10-10 21:53:11 | 23550133 | +0.01941 | True, True |
  | 2025-10-10 21:38:11 | 23550058 | +0.01839 | True, True |
  | 2025-10-10 21:54:11 | 23550138 | -0.01818 | True, True |

## Realized variance signature by calendar month

Definition: for each series and month, take the slots of that month, sub-sample every k-th slot from the first slot of the month (12 s, 1 min = 5 slots, 5 min = 25, 1 h = 300, 1 d = 7200), sum squared log returns within the month; annualized = sum x (365.25 d / covered seconds), covered seconds = number of returns x interval. RV/8 = annualized RV / 8, in percent per year (annualized variance, so the percent is of variance, not of vol). Sep 2025 starts on the 23rd and Dec 2026 ends on the 5th. Number of returns and zero-return shares are in the CSV (`n_returns`, `frac_zero_returns`). Forward-filled slots enter as zero returns.

### wbtc_crvusd

| month | RV 12s | RV 1min | RV 5min | RV 1h | RV 1d | RV/8 12s % | RV/8 1min % | RV/8 5min % | RV/8 1h % | RV/8 1d % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-09 | 0.08911 | 0.07791 | 0.07102 | 0.07955 | 0.1317 | 1.114 | 0.9738 | 0.8878 | 0.9944 | 1.647 |
| 2025-10 | 0.3392 | 0.2858 | 0.3107 | 0.1801 | 0.1939 | 4.239 | 3.573 | 3.883 | 2.252 | 2.423 |
| 2025-11 | 0.3098 | 0.2789 | 0.2668 | 0.2439 | 0.2112 | 3.873 | 3.486 | 3.335 | 3.049 | 2.64 |
| 2025-12 | 0.1897 | 0.1935 | 0.188 | 0.2031 | 0.1356 | 2.372 | 2.419 | 2.35 | 2.539 | 1.695 |
| 2026-01 | 0.1717 | 0.1701 | 0.1544 | 0.1428 | 0.1378 | 2.146 | 2.127 | 1.93 | 1.786 | 1.722 |
| 2026-02 | 0.4684 | 0.4708 | 0.4289 | 0.3895 | 0.5956 | 5.854 | 5.885 | 5.361 | 4.869 | 7.445 |
| 2026-03 | 0.2616 | 0.2798 | 0.2874 | 0.2335 | 0.2313 | 3.27 | 3.498 | 3.592 | 2.919 | 2.891 |
| 2026-04 | 0.1809 | 0.1659 | 0.1567 | 0.1378 | 0.1362 | 2.261 | 2.074 | 1.958 | 1.722 | 1.703 |
| 2026-05 | 0.1272 | 0.1119 | 0.1005 | 0.09501 | 0.06751 | 1.59 | 1.398 | 1.257 | 1.188 | 0.8438 |
| 2026-06 | 0.2944 | 0.2796 | 0.2692 | 0.2757 | 0.2036 | 3.68 | 3.496 | 3.365 | 3.446 | 2.545 |
| 2026-07 | 0.1236 | 0.1213 | 0.1132 | 0.1117 | 0.08788 | 1.544 | 1.516 | 1.415 | 1.396 | 1.098 |
| 2026-08 | 0.1459 | 0.1469 | 0.134 | 0.1409 | 0.1889 | 1.824 | 1.836 | 1.675 | 1.761 | 2.361 |
| 2026-09 | 0.1649 | 0.1505 | 0.135 | 0.1224 | 0.1756 | 2.061 | 1.881 | 1.688 | 1.53 | 2.195 |
| 2026-10 | 0.1888 | 0.1452 | 0.1427 | 0.1147 | 0.08103 | 2.36 | 1.815 | 1.783 | 1.433 | 1.013 |
| 2026-11 | 0.4698 | 0.3954 | 0.3502 | 0.3141 | 0.2349 | 5.873 | 4.943 | 4.377 | 3.926 | 2.937 |
| 2026-12 | 2.421 | 1.888 | 1.671 | 1.299 | 3.402 | 30.26 | 23.6 | 20.89 | 16.23 | 42.52 |

### cbbtc_crvusd

| month | RV 12s | RV 1min | RV 5min | RV 1h | RV 1d | RV/8 12s % | RV/8 1min % | RV/8 5min % | RV/8 1h % | RV/8 1d % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-09 | 0.08912 | 0.07793 | 0.0712 | 0.08063 | 0.1351 | 1.114 | 0.9741 | 0.89 | 1.008 | 1.689 |
| 2025-10 | 0.339 | 0.2855 | 0.3113 | 0.1808 | 0.1943 | 4.237 | 3.569 | 3.891 | 2.26 | 2.429 |
| 2025-11 | 0.3098 | 0.2788 | 0.2663 | 0.2431 | 0.2105 | 3.872 | 3.485 | 3.329 | 3.039 | 2.631 |
| 2025-12 | 0.1898 | 0.1935 | 0.188 | 0.2031 | 0.1354 | 2.372 | 2.419 | 2.35 | 2.538 | 1.692 |
| 2026-01 | 0.172 | 0.1701 | 0.1542 | 0.142 | 0.1368 | 2.15 | 2.126 | 1.927 | 1.775 | 1.71 |
| 2026-02 | 0.4683 | 0.4709 | 0.429 | 0.3899 | 0.5932 | 5.854 | 5.887 | 5.363 | 4.874 | 7.414 |
| 2026-03 | 0.2616 | 0.2799 | 0.2875 | 0.2336 | 0.233 | 3.27 | 3.499 | 3.593 | 2.92 | 2.912 |
| 2026-04 | 0.1809 | 0.1659 | 0.1567 | 0.1376 | 0.1364 | 2.262 | 2.074 | 1.959 | 1.72 | 1.705 |
| 2026-05 | 0.1272 | 0.1119 | 0.1005 | 0.09515 | 0.06811 | 1.59 | 1.399 | 1.257 | 1.189 | 0.8514 |
| 2026-06 | 0.2944 | 0.2797 | 0.2693 | 0.275 | 0.2027 | 3.68 | 3.496 | 3.366 | 3.438 | 2.534 |
| 2026-07 | 0.1236 | 0.1213 | 0.1132 | 0.1117 | 0.08746 | 1.545 | 1.516 | 1.415 | 1.396 | 1.093 |
| 2026-08 | 0.1459 | 0.1469 | 0.134 | 0.141 | 0.1896 | 1.824 | 1.836 | 1.675 | 1.763 | 2.37 |
| 2026-09 | 0.1649 | 0.1505 | 0.1351 | 0.1224 | 0.1755 | 2.061 | 1.881 | 1.688 | 1.53 | 2.194 |
| 2026-10 | 0.1891 | 0.1451 | 0.1426 | 0.1154 | 0.08079 | 2.364 | 1.814 | 1.783 | 1.442 | 1.01 |
| 2026-11 | 0.471 | 0.3959 | 0.3497 | 0.3153 | 0.2383 | 5.888 | 4.949 | 4.372 | 3.941 | 2.978 |
| 2026-12 | 2.533 | 1.932 | 1.688 | 1.313 | 3.294 | 31.66 | 24.15 | 21.09 | 16.42 | 41.17 |

### tbtc_crvusd

| month | RV 12s | RV 1min | RV 5min | RV 1h | RV 1d | RV/8 12s % | RV/8 1min % | RV/8 5min % | RV/8 1h % | RV/8 1d % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-09 | 0.08965 | 0.07859 | 0.07143 | 0.07878 | 0.1403 | 1.121 | 0.9824 | 0.8929 | 0.9848 | 1.754 |
| 2025-10 | 0.3407 | 0.2864 | 0.3101 | 0.1783 | 0.1925 | 4.258 | 3.58 | 3.876 | 2.229 | 2.406 |
| 2025-11 | 0.31 | 0.2787 | 0.2631 | 0.2381 | 0.2036 | 3.875 | 3.484 | 3.289 | 2.977 | 2.545 |
| 2025-12 | 0.1899 | 0.1932 | 0.1862 | 0.1965 | 0.1318 | 2.374 | 2.415 | 2.327 | 2.456 | 1.647 |
| 2026-01 | 0.1794 | 0.1749 | 0.1568 | 0.1395 | 0.1366 | 2.242 | 2.186 | 1.96 | 1.743 | 1.707 |
| 2026-02 | 0.4687 | 0.4706 | 0.4278 | 0.3878 | 0.5939 | 5.859 | 5.883 | 5.347 | 4.848 | 7.424 |
| 2026-03 | 0.2616 | 0.2798 | 0.287 | 0.2327 | 0.2291 | 3.27 | 3.497 | 3.588 | 2.908 | 2.863 |
| 2026-04 | 0.1811 | 0.1661 | 0.1567 | 0.1369 | 0.1333 | 2.263 | 2.076 | 1.959 | 1.711 | 1.666 |
| 2026-05 | 0.1281 | 0.1124 | 0.1006 | 0.09513 | 0.06929 | 1.601 | 1.405 | 1.258 | 1.189 | 0.8661 |
| 2026-06 | 0.2944 | 0.2797 | 0.2686 | 0.2726 | 0.2014 | 3.68 | 3.497 | 3.357 | 3.407 | 2.518 |
| 2026-07 | 0.1237 | 0.1214 | 0.1132 | 0.1114 | 0.08688 | 1.547 | 1.517 | 1.415 | 1.393 | 1.086 |
| 2026-08 | 0.1462 | 0.147 | 0.1341 | 0.141 | 0.1902 | 1.828 | 1.838 | 1.676 | 1.762 | 2.377 |
| 2026-09 | 0.1649 | 0.1505 | 0.135 | 0.1222 | 0.1747 | 2.061 | 1.881 | 1.688 | 1.528 | 2.184 |
| 2026-10 | 0.1885 | 0.1453 | 0.1423 | 0.1148 | 0.08009 | 2.356 | 1.816 | 1.779 | 1.435 | 1.001 |
| 2026-11 | 0.4857 | 0.4127 | 0.3669 | 0.3136 | 0.2392 | 6.071 | 5.158 | 4.586 | 3.92 | 2.99 |
| 2026-12 | 2.608 | 2.061 | 1.776 | 1.292 | 3.601 | 32.6 | 25.76 | 22.2 | 16.14 | 45.01 |

### btc_usd

| month | RV 12s | RV 1min | RV 5min | RV 1h | RV 1d | RV/8 12s % | RV/8 1min % | RV/8 5min % | RV/8 1h % | RV/8 1d % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-09 | 0.06391 | 0.06634 | 0.06936 | 0.08452 | 0.1343 | 0.7989 | 0.8293 | 0.867 | 1.056 | 1.679 |
| 2025-10 | 0.3027 | 0.3444 | 0.3393 | 0.19 | 0.1957 | 3.784 | 4.305 | 4.241 | 2.375 | 2.446 |
| 2025-11 | 0.2659 | 0.2677 | 0.27 | 0.2556 | 0.2161 | 3.324 | 3.346 | 3.375 | 3.195 | 2.701 |
| 2025-12 | 0.1809 | 0.1912 | 0.1846 | 0.2105 | 0.1382 | 2.261 | 2.39 | 2.308 | 2.631 | 1.727 |
| 2026-01 | 0.1539 | 0.1597 | 0.1528 | 0.15 | 0.1389 | 1.924 | 1.996 | 1.91 | 1.874 | 1.736 |
| 2026-02 | 0.4699 | 0.479 | 0.4551 | 0.4265 | 0.6826 | 5.874 | 5.988 | 5.688 | 5.332 | 8.533 |
| 2026-03 | 0.2631 | 0.2771 | 0.2837 | 0.2436 | 0.2411 | 3.289 | 3.463 | 3.546 | 3.045 | 3.014 |
| 2026-04 | 0.1405 | 0.153 | 0.1498 | 0.1442 | 0.1404 | 1.756 | 1.913 | 1.873 | 1.802 | 1.755 |
| 2026-05 | 0.08866 | 0.09735 | 0.09743 | 0.1013 | 0.06992 | 1.108 | 1.217 | 1.218 | 1.266 | 0.8739 |
| 2026-06 | 0.256 | 0.2758 | 0.2646 | 0.28 | 0.2035 | 3.199 | 3.448 | 3.308 | 3.5 | 2.544 |
| 2026-07 | 0.1082 | 0.1168 | 0.1139 | 0.113 | 0.09044 | 1.352 | 1.46 | 1.424 | 1.412 | 1.131 |
| 2026-08 | 0.122 | 0.1386 | 0.1258 | 0.1371 | 0.1916 | 1.525 | 1.732 | 1.572 | 1.714 | 2.394 |
| 2026-09 | 0.1154 | 0.131 | 0.1278 | 0.1209 | 0.1719 | 1.442 | 1.638 | 1.597 | 1.511 | 2.149 |
| 2026-10 | 0.09636 | 0.1065 | 0.1077 | 0.1073 | 0.08504 | 1.204 | 1.332 | 1.347 | 1.341 | 1.063 |
| 2026-11 | 0.2895 | 0.2912 | 0.3086 | 0.3235 | 0.2435 | 3.619 | 3.641 | 3.857 | 4.044 | 3.043 |
| 2026-12 | 1.755 | 1.887 | 1.8 | 1.34 | 3.218 | 21.93 | 23.58 | 22.49 | 16.75 | 40.22 |
