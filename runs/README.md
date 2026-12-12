# Pool-lifetime replays of an arbitrage-only AMM simulator against the Yield Basis BTC pool record

## How to read this document

**What it is.** The record of the wide simulator sweep: 26,964 runs of the arbitrage-only simulator (the patched minisim of README.md section 2) on the real BTC price path and on altered paths, set beside the six Yield Basis BTC/crvUSD pools on chain. It was written around 10 December 2026, before the top-level README.md was rewritten, and it uses the project's earlier shorthand, explained below. It supports README.md section 3.3 (spread over alternative paths), section 4 (why shuffling the returns does not measure mean reversion), the benchmark comparison in section 3.1 and the checks in section 6. Where this record and README.md differ, README.md is current. The tables are kept as they were produced; notes marked **Later finding** were added afterwards.

**The simulator here is not README.md's "simulator".** In this file each configuration holds one set of pool parameters and one flat fee fixed over the whole window, and has no donations unless a row says so. README.md's "simulator" is the schedule run described in `runs/sched_README.md`, which changes the parameters on the real dates and feeds in the real donations of each day. The two give different numbers for the same pool; do not mix them.

**Units and signs.** Every result is natural-log growth per LP share over a window. Columns ending `_pct` (or named `pct`) are 100 x log growth, which README.md calls points. Columns ending `_u`, and every table whose heading says units, are that growth divided by RV/8 of the window's driving price (RV is the sum of squared 12-second log returns), so 1.00 means as much as the constant-product loss to arbitrage. A positive number is a gain for the LP, a negative number a loss. A column named `X_minus_Y` is X minus Y. In the flows and reference tables, columns without a unit are plain log-growth fractions (0.185 is 18.5 points); `turnover` is traded volume divided by pool value, a multiple and not a percentage.

**Price series.** Every table exists for two driving prices, named in its heading: `wrapper` is the pool's own wrapper token priced in crvUSD, and `btc_usd` is BTC/USD. README.md uses BTC/USD unless it says otherwise.

| Shorthand here | README.md's words |
|---|---|
| M1 | virtual price growth (log growth of pool value per share, measured at the price scale) |
| M2 | fee counter growth (`xcp_profit`; in the simulator it starts at 1 and adds each trade's growth) |
| M3 | marked gain: pool value at the outside price relative to a fee-less constant-product position, ln V/(V0 sqrt(p/p0)) |
| M4 | LP against the 50/50 hold |
| M5 | LP against rebalancing rules: the starting 50/50 basket rebalanced by a simple rule, paying 0.05% of the amount traded (ten rules, listed under Definitions). `best` is the rule that does best on that path, so it can differ between paths |
| HODL | the 50/50 hold: starting basket half crvUSD, half BTC by value, never rebalanced. The word is kept only in column, file and code names |
| P0 | the real price path |
| P1 | random signs: every 12-second return keeps its size and gets a random sign (64 seeds; 32 in the roll windows) |
| P2 | plain shuffle: the 12-second returns permuted (64 seeds) |
| P3 | block shuffle: returns shuffled in blocks of length L = 5 minutes, 1 hour, 1 day or 7 days (16 seeds) |
| P4 | block sign flip: whole blocks of that length flipped in sign at random (16 seeds) |
| P5 | time reversal (deterministic, one run) |
| v21, v3 | legacy pools (Twocrypto v2.1, first liquidity 24 Sep 2025, A = 9) and May 2026 pools (Twocrypto v3, first liquidity 25 May 2026, A = 5); `May26` also means the May 2026 pools |
| wbtc, cbbtc, tbtc | the pool whose BTC wrapper is WBTC, cbBTC or tBTC |
| L | parameter set of the legacy pools (profit share 0.5, no cap on the re-peg step) |
| R1 to R4 | parameter sets of the four periods of the May 2026 pools, in order: 146/170 bp fee and profit share 0.301 from the start; 128/328 bp and 0.36 from 17 Aug 2026; flat 130 bp and 0.30 from 7 Sep; the oracle-policy period from 21 Nov with 0.4875 (0.45 for cbBTC). That is four periods and three changes. `R1x` is R1 with profit share 0.5 |
| S | the whole-life run of a May 2026 pool whose parameters change on the real dates (`runs/sched_README.md`) |
| life | a pool's window from first liquidity to 5 Dec 2026 08:48 UTC |
| reg1 to reg4 | the four periods R1 to R4 as windows; the legacy pools are cut at the same four dates |
| roll | windows starting on the first of each month inside a pool's life, with horizons of 30 days, 90 days and to the end of the data |
| don, donflat | donations at one constant rate over the window (the window's average rate); two names for the same thing |
| dondaily | donations at the real rate of each UTC day |
| b0 | no donations |
| cid | configuration id: curve, fee, parameter set and donations, joined by vertical bars (explained after this table) |
| `_u` suffix | in units of RV/8 |
| ps | parameter set |
| z | ln(market price / price scale): how far the market is from the pool's scale. README.md's "market minus scale" is 100 z. `z0` is its value at the start of a window and `mean_abs_dev` the time average of its absolute value |
| leak | fees minus depth-weighted RV/8 (negative means fees fell short) |
| lpf, profit share | the share of profit a re-peg must leave in the pool (`lp_profit_fraction`) |
| c | depth: how much deeper the pool is than constant product at a given distance from its scale; 1 + A at the scale |
| kappa | the share of RV/8 that a fee recovers on a random walk, eta/(1+eta) |
| VR_hold | (net log move)^2 / RV of the window |

A configuration id such as `A|real|L|b0` reads: the pool's own curve (`A`; `cp` is constant product), the window's realised flat fee (`real`; `nat` is the pool's native schedule, `g30` to `g200` a flat 30 to 200 basis points), parameter set L, no donations.

Six pools (wbtc/cbbtc/tbtc, legacy v21 with A=9, May26 v3 with A=5), simulator = patched minisim (sim/patched-minisim, sha256 `0eb70213...90f8c1`), harness modules in `sim/harness` unchanged. Everything under `runs/` is derived data; no primary data was downloaded or written for these runs (primary data is not part of this repository). No threshold, gate or verdict is used: numbers, full seed distributions, counts. Units: `_u` = natural-log growth divided by RV/8 of the window's driving price; `pct` = 100 x log growth. "P0 below" = number of P1 seeds whose value is below the P0 value (so P0 sits at that rank of n+1).

Layout: `scripts/` (stages s00..s08, `sweep.py` worker, `launch.py` fan-out over a cluster of machines, `common.py`), `units/` (one JSON per window x pool: configurations, arms), `out/<unit>/parts` (every task's parquet; 26,964 tasks), `tables/` (csv/parquet), `tables/md/` (the markdown fragments used below), `figs/` (PNG + PDF), `logs/`.

## Reproduction (stage by stage; run each command from `sim/`, so `cd sim` first)
```
./py ../runs/scripts/s00_check_A_convention.py                     # A check, seed 20261210
(cd ../runs/scripts/cpp && g++ -O2 -std=c++17 -I../../../sim/upstream-minisim -I../../../sim depth_probe_A5_A9.cpp ../../../sim/upstream-minisim/libminisim.a -o depth_probe_A5_A9 && ./depth_probe_A5_A9 > ../../tables/depth_table_A5_A9.csv)
./py ../runs/scripts/s01_make_units.py                              # windows, parameter sets, configurations -> units/*.json
python3 ../runs/scripts/launch.py --name sweep --threads 8          # 19 cluster machines (a2..a10, b1..b10) sharing one disk, detached tmux session mgain-sweep-<k> on each; sweep.py --shard k/19
./py ../runs/scripts/s03_onchain.py --procs 12                      # on-chain measures
./py ../runs/scripts/s04_collect.py; ./py ../runs/scripts/s05_compare.py; ./py ../runs/scripts/s06_tables_figs.py; ./py ../runs/scripts/s07_readme.py; python3 ../runs/scripts/s08_readme_assemble.py
```
Seeds: path arms `SeedSequence([20261210, arm_code, L_steps, seed_index])` (harness `paths.py`); P1 seeds 0..63, P2 0..63, P3 and P4 16 seeds (0..15) for L in {5 m, 1 h, 1 d, 7 d}, P0 and P5 deterministic; W-roll: P0 and P1 seeds 0..31. The same seed index gives the same transformation for the wrapper and btc_usd path (same grid). minisim always `--threads 1`, processes in parallel. Sizes: 204 windows x pool units, 26,964 tasks, 0 crashed configurations (`tables/sim_failures.csv` is empty), no non-finite measure in any of the 462,744 terminal rows.

## What was run
* **Windows** (`tables/windows.csv`): `life` (first liquidity to 2026-12-05 08:48:23 UTC, the end of the market series), `reg1..reg4` (May26 regimes; the legacy pools cut at the same four dates as the May26 pool of the same wrapper), `roll_<YYYY-MM>_{30d,90d,end}` (first of each month inside the pool life, 174 windows).
* **Configurations per window**: curve = pool A (9 legacy, 5 May26) and constant_product; fee = (a) `real`: flat fee = volume-weighted emitted fee rate of the window, (b) `nat`: native schedule where expressible (`std_fee` 146/170 bp fee_gamma 0.0542 and 128/328 bp fee_gamma 0.03; flat 100 bp legacy and flat 130 bp are identical to grid points `g100` / `g130` and are not run twice), (c) grid g30, g60, g100, g130, g200 bp; one donation arm `...|don` per `real` configuration (boost_rate = realized donation log growth of the window / years); parameter sets: legacy `L` (lp_profit_fraction 0.5, step cap 1e9), May26 `R1` (146/170, lpf 0.3010101009, cap 0.005), `R2` (128/328, 0.36, 0.005), `R3` (130 flat, 0.30, 0.006), `R4` (oracle policy from 2026-11-21, 130 flat as the pool-native fee, lpf 0.4875 wbtc/tbtc and 0.45 cbbtc, 0.006). ma_half_time 600, allowed_extra_profit 1e-10, ext_fee 0, gas 0, volume 1e12, D = 2e7. W-life of a May26 pool runs all four parameter sets over the whole life (labelled `ps`); W-regime k runs `Rk`; reg1 also has `R1x` (lpf 0.5, the value the pool had between deployment and initialisation only).
* **Arms** W-life, W-regime, legacy cut: P0, P1 (64), P2 (64), P3/P4 at 5 m, 1 h, 1 d, 7 d (16 each), P5. W-roll: P0 + P1 (32), configurations `A|real` and `cp|real` of the parameter set in force at window start.
* **Driving prices**: wrapper/crvUSD of the pool's wrapper, and btc_usd; every table exists for both.
* Full tidy table: `tables/tidy_sim_long.parquet` (and `.csv.gz`; pool, window, driver, config, arm, L, seed, measure, value, value_u; 11.6 M rows). Wide per-run terminal rows: `sim_terminal_<kind>.parquet`. Per-config arm summaries (P0, P1/P2 mean, sd, min, deciles, max, count below P0, P5): `sim_arm_summary.parquet`. Block profiles: `sim_block_profiles.csv.gz`. On-chain/simulator join (all measures, all configs): `comparison_long.parquet`.

## Definitions

* **Simulator measures** (harness): M1 xcp_real growth (virtual price), M2 ln xcp_profit, M3 ln V/(V0 sqrt(p/p0)), M4 ln V/(V0 (1+p/p0)/2) (the 50/50 hold = the 50/50 basket of the window start, never rebalanced; written HODL in column and file names), M5 = V/V0 against the rebalanced 50/50 with 5 bp, one leg, ten rules (per1h, per4h, per1d, per1w, per30d, band0.5, band1, band2, band5, band10) and `best` = the rule with the highest benchmark value on that path. Turnover = notional/V at the end. Fee income in the simulator is a proxy: turnover x time-average fee.
* **On-chain measures, same windows, marked with the same price series** at the 12 s slot of the block timestamp (the panel price of a block uses information strictly before the block, the same alignment as the simulator step). State at t = end state of the last event block with timestamp <= t; flows = events with t0 < timestamp <= t1. Value per LP share V(t) = (bal_crvusd + bal_asset P(t)) / S(t).
* **Which supply S** (primary): S_eff = lp_supply - donation_unlocked_shares(t), where unlocked(t) = min(ds, ds (t-last_release)/duration) (1 - clip((expiry-t)/period, 0, 1)) (reproduces the stored column to 1e-13). `lp_supply` (totalSupply) contains the shares the pool minted to itself for donations; they are burned linearly over 7 days, so the claim of the holders on pool value rises as they unlock; S_eff counts the part already released, and it is the supply the contract itself uses in the re-peg profit test. Variants in `onchain_measures.csv`: `_all` (divide by lp_supply; the stored virtual_price; donations enter only on release and burn) and `_exall` (divide by lp_supply - donation_shares; donations count at once and the locked claim is ignored). M1 = ln(xcp/S at t1 over t0) (xcp = stored virtual_price x lp_supply); M2 = ln(1 + (xcp_profit(t1) - xcp_profit(t0))/vp(t0)) (the simulator's xcp_profit starts at 1 and adds increments relative to the initial xcp; `lnM2_ratio` = ln(xp1/xp0) also stored); M3, M4, M5 from V as above; M5 benchmarks computed on the window's price path with the harness family.
* Donations = sum ln(1 + donation value / pool value before) (pool value at price_scale); fee income = sum fee_crvusd / pool value before the swap; turnover = sum volume_crvusd / pool value before the swap (per-swap normalisation, so LP deposits and withdrawals do not enter); swap count; price_scale moves from swaps (count and sum |log|; `n_moves_blocks` from event-row changes also in the csv); time-average |ln(P/price_scale)| on the 12 s grid; RV = sum of squared 12 s log returns of the driving price, RV/8.
* **Realized fee** of a window = sum(emitted fee rate x crvUSD volume)/sum(volume). The pools.md "volume-weighted fee" (103.5 bp for the legacy pools although every swap is charged 100 bp) is fee income valued at price_scale over crvUSD volume; it is listed as `fee_income_over_volume_bp` in `windows.csv` and is not used as a fee rate.
* Reference estimates: kappa = eta/(1+eta), eta = sqrt(2) f / sigma_step (harness), kappa x RV/8 for c = 1; c-weighted = (mean depth c(|ln(P/s)|) over hourly rows) x kappa; the harness depth table has no A = 9, so `runs/tables/depth_table_A5_A9.csv` was produced with the unmodified libminisim (`scripts/cpp`; c(0) = 10.000 for A = 9, 6.000 for A = 5).


## Stage 0: is minisim's A the on-chain A?

Port of newton_D_2 / newton_y / Stableswap::computeD / computeY to Python Decimal (60 digits), same iterations and stopping rules. 300 swaps per pool (30 in each volume decile, random with seed 20261210) that are the only state-changing operation of their block, so the pre-swap state is a stored state (balances, price_scale); real input amount; output before fee = emitted tokens_bought + fee. Two variants: D recomputed from the balances (what minisim does) and the D stored on chain. Relative difference |sim - real|/real:

| pool | A_value | D_variant | n | abs_rel_q000 | abs_rel_q050 | abs_rel_q095 | abs_rel_q099 | abs_rel_q100 |
|---|---|---|---|---|---|---|---|---|
| cbbtc_v21 | 9.000 | D_recomputed | 300 | 5.74e-26 | 1.6e-22 | 2.26e-07 | 6.1e-06 | 0.014 |
| cbbtc_v21 | 9.000 | D_stored | 300 | 2.01e-24 | 3.26e-22 | 2.26e-07 | 6.1e-06 | 0.014 |
| cbbtc_v3 | 5.000 | D_recomputed | 300 | 1.33e-25 | 8.26e-23 | 2.95e-08 | 3.66e-06 | 0.000183 |
| cbbtc_v3 | 5.000 | D_stored | 300 | 9.65e-25 | 1.45e-22 | 2.19e-08 | 3.66e-06 | 0.000183 |
| tbtc_v21 | 9.000 | D_recomputed | 300 | 1.98e-25 | 9.97e-22 | 2.81e-17 | 1.96e-16 | 2.9e-15 |
| tbtc_v21 | 9.000 | D_stored | 300 | 1.66e-24 | 1.69e-21 | 3.4e-17 | 1.96e-16 | 7.44e-15 |
| tbtc_v3 | 5.000 | D_recomputed | 300 | 2.35e-25 | 2.48e-22 | 1e-17 | 3.73e-17 | 2.77e-14 |
| tbtc_v3 | 5.000 | D_stored | 300 | 9.02e-24 | 3.63e-22 | 1e-17 | 3.73e-17 | 2.77e-14 |
| wbtc_v21 | 9.000 | D_recomputed | 300 | 1.07e-25 | 2.51e-22 | 3.9e-07 | 6.81e-05 | 0.003 |
| wbtc_v21 | 9.000 | D_stored | 300 | 6.24e-24 | 6.97e-22 | 4.08e-07 | 6.81e-05 | 0.003 |
| wbtc_v3 | 5.000 | D_recomputed | 300 | 3.43e-25 | 2.34e-22 | 5e-08 | 0.006 | 0.110 |
| wbtc_v3 | 5.000 | D_stored | 300 | 2.27e-24 | 2.43e-22 | 3.66e-08 | 0.006 | 0.110 |

With the **on-chain A (9 legacy, 5 May26) minisim's A is the on-chain A**: median relative difference 1e-22 (the integer granularity of the emitted amounts), and with the stored D the absolute difference is at most 2.5 wei in every sampled swap of all six pools. The larger quantiles in the table are the dust swaps (outputs of a few wei, relative difference of 1 wei) and, with D recomputed, the Newton stopping rule (|dD| <= 1e-6 absolute) which matters only for trades of size comparable to 1e-6 crvUSD x pool scale ratio; by volume decile in `tables/A_convention_by_size_decile.csv`, all samples in `A_convention_samples.csv`. Median |relative difference| with other A values (D recomputed):

| A_label | abs_rel_q050 |
|---|---|
| A_chain | 2.41e-22 |
| A_chain*2 | 0.033 |
| A_chain+1 | 0.008 |
| A_chain-1 | 0.011 |
| A_chain/2 | 0.051 |

So minisim A = A_stored/1e4 (Ann = 2A in the contract and in `newton_D_2`, which multiplies A by N). Depth at balance c = 1 + A confirmed with the unmodified probe (A=9: 9.99999996, A=5: 5.99999999).


## Windows

`tables/windows.csv` (roll windows in the csv). Columns: `unit` is the window and pool (`life__wbtc_v21`); `days` its length; `realized_fee_bp` the volume-weighted fee actually charged, in basis points; `fee_income_over_volume_bp` fee income valued at the price scale over crvUSD volume (a valuation artefact, not a fee rate: it is 103.5 bp for legacy pools that charge 100 bp); `n_donations` the number of donation events; `donation_rate_per_year` the window's donation log growth per year (0.035 is 3.5% a year); `n_configs` the number of simulator configurations run on the window.

| unit | start_utc | end_utc | days | n_swaps | realized_fee_bp | fee_income_over_volume_bp | n_donations | donation_rate_per_year | n_configs |
|---|---|---|---|---|---|---|---|---|---|
| life__wbtc_v21 | 2025-09-24T14:38:47+00:00 | 2026-12-05T08:48:23+00:00 | 436.757 | 32726 | 100.000 | 103.458 | 23017 | 0.035 | 14 |
| reg1__wbtc_v21 | 2026-05-25T07:53:23+00:00 | 2026-08-17T18:50:35+00:00 | 84.456 | 3907 | 100.000 | 100.301 | 2958 | 0.035 | 14 |
| reg2__wbtc_v21 | 2026-08-17T18:50:35+00:00 | 2026-09-07T22:03:47+00:00 | 21.134 | 721 | 100.000 | 96.214 | 232 | 0.031 | 14 |
| reg3__wbtc_v21 | 2026-09-07T22:03:47+00:00 | 2026-11-21T18:26:11+00:00 | 74.849 | 1908 | 99.999 | 97.062 | 803 | 0.036 | 14 |
| reg4__wbtc_v21 | 2026-11-21T18:26:11+00:00 | 2026-12-05T08:48:23+00:00 | 13.599 | 592 | 99.998 | 118.565 | 121 | 0.036 | 14 |
| life__cbbtc_v21 | 2025-09-24T14:39:11+00:00 | 2026-12-05T08:48:23+00:00 | 436.756 | 39790 | 100.000 | 103.060 | 21369 | 0.035 | 14 |
| reg1__cbbtc_v21 | 2026-05-25T07:54:23+00:00 | 2026-08-29T11:57:59+00:00 | 96.169 | 4302 | 100.000 | 99.696 | 3367 | 0.035 | 14 |
| reg2__cbbtc_v21 | 2026-08-29T11:57:59+00:00 | 2026-09-07T22:03:47+00:00 | 9.421 | 280 | 100.000 | 94.622 | 36 | 0.035 | 14 |
| reg3__cbbtc_v21 | 2026-09-07T22:03:47+00:00 | 2026-11-21T18:26:11+00:00 | 74.849 | 2572 | 100.000 | 98.796 | 1046 | 0.034 | 14 |
| reg4__cbbtc_v21 | 2026-11-21T18:26:11+00:00 | 2026-12-05T08:48:23+00:00 | 13.599 | 1044 | 100.000 | 122.149 | 1263 | 0.035 | 14 |
| life__tbtc_v21 | 2025-09-24T14:39:47+00:00 | 2026-12-05T08:48:23+00:00 | 436.756 | 39872 | 100.000 | 103.444 | 20085 | 0.035 | 14 |
| reg1__tbtc_v21 | 2026-05-25T07:57:23+00:00 | 2026-08-29T11:57:59+00:00 | 96.167 | 4036 | 100.000 | 99.638 | 2837 | 0.035 | 14 |
| reg2__tbtc_v21 | 2026-08-29T11:57:59+00:00 | 2026-09-07T22:03:47+00:00 | 9.421 | 206 | 100.000 | 92.234 | 38 | 0.033 | 14 |
| reg3__tbtc_v21 | 2026-09-07T22:03:47+00:00 | 2026-11-21T18:26:11+00:00 | 74.849 | 2117 | 100.000 | 95.908 | 680 | 0.034 | 14 |
| reg4__tbtc_v21 | 2026-11-21T18:26:11+00:00 | 2026-12-05T08:48:23+00:00 | 13.599 | 779 | 100.000 | 102.572 | 373 | 0.034 | 14 |
| life__wbtc_v3 | 2026-05-25T07:53:23+00:00 | 2026-12-05T08:48:23+00:00 | 194.038 | 8142 | 114.657 | 116.161 | 6305 | 0.007 | 60 |
| reg1__wbtc_v3 | 2026-05-25T07:53:23+00:00 | 2026-08-17T18:50:35+00:00 | 84.456 | 2412 | 152.978 | 156.995 | 2210 | 0.004 | 18 |
| reg2__wbtc_v3 | 2026-08-17T18:50:35+00:00 | 2026-09-07T22:03:47+00:00 | 21.134 | 653 | 225.544 | 208.463 | 314 | 0.013 | 16 |
| reg3__wbtc_v3 | 2026-09-07T22:03:47+00:00 | 2026-11-21T18:26:11+00:00 | 74.849 | 3033 | 130.000 | 125.558 | 3410 | 0.009 | 14 |
| reg4__wbtc_v3 | 2026-11-21T18:26:11+00:00 | 2026-12-05T08:48:23+00:00 | 13.599 | 2044 | 61.114 | 68.455 | 371 | 0.009 | 14 |
| life__cbbtc_v3 | 2026-05-25T07:54:23+00:00 | 2026-12-05T08:48:23+00:00 | 194.037 | 9653 | 119.185 | 123.832 | 7679 | 0.007 | 60 |
| reg1__cbbtc_v3 | 2026-05-25T07:54:23+00:00 | 2026-08-29T11:57:59+00:00 | 96.169 | 2601 | 154.097 | 156.819 | 2256 | 0.004 | 18 |
| reg2__cbbtc_v3 | 2026-08-29T11:57:59+00:00 | 2026-09-07T22:03:47+00:00 | 9.421 | 342 | 230.215 | 225.006 | 97 | 0.013 | 16 |
| reg3__cbbtc_v3 | 2026-09-07T22:03:47+00:00 | 2026-11-21T18:26:11+00:00 | 74.849 | 4424 | 130.000 | 131.505 | 5075 | 0.009 | 14 |
| reg4__cbbtc_v3 | 2026-11-21T18:26:11+00:00 | 2026-12-05T08:48:23+00:00 | 13.599 | 2286 | 58.394 | 69.398 | 251 | 0.006 | 14 |
| life__tbtc_v3 | 2026-05-25T07:57:23+00:00 | 2026-12-05T08:48:23+00:00 | 194.035 | 7979 | 133.111 | 135.705 | 4075 | 0.007 | 60 |
| reg1__tbtc_v3 | 2026-05-25T07:57:23+00:00 | 2026-08-29T11:57:59+00:00 | 96.167 | 2730 | 155.234 | 157.657 | 1858 | 0.004 | 18 |
| reg2__tbtc_v3 | 2026-08-29T11:57:59+00:00 | 2026-09-07T22:03:47+00:00 | 9.421 | 225 | 293.635 | 254.400 | 14 | 0.012 | 16 |
| reg3__tbtc_v3 | 2026-09-07T22:03:47+00:00 | 2026-11-21T18:26:11+00:00 | 74.849 | 3254 | 130.000 | 127.010 | 1926 | 0.009 | 14 |
| reg4__tbtc_v3 | 2026-11-21T18:26:11+00:00 | 2026-12-05T08:48:23+00:00 | 13.599 | 1770 | 96.813 | 108.290 | 277 | 0.008 | 14 |

Window-start state (z = ln(P/price_scale) at the start of every window, for both prices, as a plain log fraction, so -0.0028 is -0.28 points; `asset_share_of_value` is the share of pool value held in the BTC wrapper; `pool_value` is in crvUSD; `tables/onchain_window_start_state.csv`). The real May26 pools were not balanced at the regime starts:

| pool | window | start_utc | z0_wrapper | z0_btc_usd | asset_share_of_value | pool_value |
|---|---|---|---|---|---|---|
| wbtc_v3 | reg1 | 2026-05-25T07:53:23+00:00 | -0.0028 | -0.0001673 | 0.5000 | 154.4700 |
| wbtc_v3 | reg2 | 2026-08-17T18:50:35+00:00 | 0.0169 | 0.0162 | 0.4933 | 55049597.6648 |
| wbtc_v3 | reg3 | 2026-09-07T22:03:47+00:00 | 0.1460 | 0.1474 | 0.3130 | 63400028.5550 |
| wbtc_v3 | reg4 | 2026-11-21T18:26:11+00:00 | -0.1350 | -0.1399 | 0.6707 | 43063222.0560 |
| cbbtc_v3 | reg1 | 2026-05-25T07:54:23+00:00 | 2.415e-05 | -0.0001115 | 0.5000 | 154.4700 |
| cbbtc_v3 | reg2 | 2026-08-29T11:57:59+00:00 | 0.0550 | 0.0548 | 0.4117 | 93255297.5397 |
| cbbtc_v3 | reg3 | 2026-09-07T22:03:47+00:00 | 0.0434 | 0.0435 | 0.4152 | 68170126.2496 |
| cbbtc_v3 | reg4 | 2026-11-21T18:26:11+00:00 | -0.2415 | -0.2442 | 0.7446 | 72111413.4617 |
| tbtc_v3 | reg1 | 2026-05-25T07:57:23+00:00 | 0.0007836 | 0.0003023 | 0.5000 | 154.4700 |
| tbtc_v3 | reg2 | 2026-08-29T11:57:59+00:00 | 0.1289 | 0.1292 | 0.3283 | 35344500.6234 |
| tbtc_v3 | reg3 | 2026-09-07T22:03:47+00:00 | 0.1417 | 0.1420 | 0.3162 | 35526667.9596 |
| tbtc_v3 | reg4 | 2026-11-21T18:26:11+00:00 | -0.1444 | -0.1449 | 0.6799 | 28062378.7559 |

## W-life: on chain against simulator (A curve, realized fee, no donations)

Columns: `chain_pct` and `P0_pct` (the chain and the simulator on the real path P0) in points, then `chain_u` and `P0_u` in units of RV/8; `P1_mean_u`, `P1_min`, `P1_p10`, `P1_p50`, `P1_p90`, `P1_max` are the mean and the distribution over the 64 random-sign paths P1, in units; `P0_below` is the number of P1 seeds below the P0 value, out of 64; `P0_minus_P1` and `P0_minus_P2` are the simulator on the real path minus the mean of the random-sign paths (P1) or of the plain-shuffle paths (P2), in units; `P1_sd`, `P2_mean`, `P2_sd` are the seed spread and the plain-shuffle mean and spread; `chain_minus_P0` is chain minus simulator on the real path, in units; `P5` is the time-reversed path, in units. Rows with ps R1..R4 are the four parameter sets run over the whole May26 life. Simulator rows are the configuration `A|real|<ps>|b0` (the pool's own curve, the window's realised flat fee, no donations); the chain rows include the donations the pool received. **Later finding (README.md sections 3.2 and 4):** `P0_minus_P1` and `P0_minus_P2` compare the real path with two kinds of altered path. They do not measure mean reversion. For the legacy pools the two have opposite signs (in the M3 tables for `btc_usd`, P0 lies below the P1 mean and above the P2 mean), and most of each difference is the open loss still carried at the end date (README.md section 4 gives 5.8 of 7.5 and 6.8 of 7.0 points for the legacy WBTC pool). Also, the chain columns include donations while the simulator rows here have none, and donations cannot simply be subtracted from the chain figures: README.md section 3.2 shows that giving the simulator the real donations changes how often it re-pegs and how much it earns in fees.

### M1 virtual price growth, driving price wrapper/crvUSD

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 10.97 | 2.79 | 7.05 | 1.79 | 2.55 | 0.65 | 1.19 | 2.65 | 3.64 | 4.24 | 16/64 | -0.76 | 0.95 | 2.04 | 0.87 | -0.25 | 1.00 | 1.06 |
| cbbtc_v21 | L | 10.84 | 2.75 | 7.09 | 1.80 | 2.44 | 0.68 | 1.16 | 2.59 | 3.53 | 3.76 | 16/64 | -0.65 | 0.88 | 2.03 | 0.86 | -0.24 | 0.95 | 1.07 |
| tbtc_v21 | L | 11.26 | 2.82 | 7.09 | 1.78 | 2.49 | 0.82 | 1.34 | 2.49 | 3.68 | 4.23 | 15/64 | -0.71 | 0.86 | 1.85 | 0.76 | -0.08 | 1.05 | 1.00 |
| wbtc_v3 | R1 | 2.17 | 1.19 | 1.53 | 0.84 | 1.42 | 0.77 | 1.15 | 1.49 | 1.59 | 1.75 | 1/64 | -0.58 | 0.19 | 1.25 | 0.28 | -0.41 | 0.35 | 0.65 |
| wbtc_v3 | R2 | 2.17 | 1.19 | 1.93 | 1.05 | 1.64 | 0.69 | 1.20 | 1.75 | 1.88 | 2.10 | 5/64 | -0.58 | 0.30 | 1.46 | 0.37 | -0.41 | 0.13 | 0.73 |
| wbtc_v3 | R3 | 2.17 | 1.19 | 1.62 | 0.89 | 1.43 | 0.88 | 1.15 | 1.49 | 1.60 | 1.74 | 1/64 | -0.55 | 0.18 | 1.25 | 0.28 | -0.37 | 0.30 | 0.70 |
| wbtc_v3 | R4 | 2.17 | 1.19 | 2.30 | 1.26 | 2.13 | 0.90 | 1.40 | 2.22 | 2.64 | 2.95 | 5/64 | -0.87 | 0.48 | 1.81 | 0.55 | -0.55 | -0.07 | 0.92 |
| cbbtc_v3 | R1 | 2.26 | 1.23 | 1.53 | 0.83 | 1.38 | 0.62 | 0.98 | 1.45 | 1.60 | 1.72 | 4/64 | -0.55 | 0.25 | 1.38 | 0.18 | -0.55 | 0.40 | 0.78 |
| cbbtc_v3 | R2 | 2.26 | 1.23 | 1.86 | 1.01 | 1.58 | 0.60 | 0.98 | 1.71 | 1.91 | 2.03 | 7/64 | -0.58 | 0.35 | 1.56 | 0.28 | -0.55 | 0.22 | 0.73 |
| cbbtc_v3 | R3 | 2.26 | 1.23 | 1.63 | 0.89 | 1.38 | 0.69 | 0.99 | 1.43 | 1.61 | 1.73 | 5/64 | -0.50 | 0.24 | 1.39 | 0.18 | -0.50 | 0.34 | 0.68 |
| cbbtc_v3 | R4 | 2.26 | 1.23 | 2.21 | 1.20 | 1.96 | 0.77 | 1.10 | 2.06 | 2.45 | 2.62 | 7/64 | -0.76 | 0.47 | 1.91 | 0.39 | -0.71 | 0.03 | 0.80 |
| tbtc_v3 | R1 | 1.96 | 1.05 | 1.86 | 0.99 | 1.37 | 0.62 | 1.05 | 1.43 | 1.55 | 1.70 | 5/64 | -0.38 | 0.21 | 1.25 | 0.28 | -0.25 | 0.05 | 0.61 |
| tbtc_v3 | R2 | 1.96 | 1.05 | 1.76 | 0.94 | 1.62 | 0.78 | 1.18 | 1.70 | 1.85 | 2.01 | 3/64 | -0.68 | 0.28 | 1.45 | 0.37 | -0.51 | 0.11 | 0.68 |
| tbtc_v3 | R3 | 1.96 | 1.05 | 1.91 | 1.02 | 1.36 | 0.63 | 1.03 | 1.42 | 1.54 | 1.70 | 6/64 | -0.34 | 0.22 | 1.26 | 0.26 | -0.24 | 0.02 | 0.59 |
| tbtc_v3 | R4 | 1.96 | 1.05 | 2.28 | 1.22 | 2.20 | 0.98 | 1.72 | 2.34 | 2.60 | 2.69 | 3/64 | -0.99 | 0.42 | 1.85 | 0.51 | -0.64 | -0.17 | 0.84 |

### M1 virtual price growth, driving price btc_usd

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 10.97 | 3.41 | 7.10 | 2.21 | 2.74 | 0.79 | 1.45 | 2.84 | 3.87 | 4.49 | 15/64 | -0.53 | 0.83 | 2.15 | 0.74 | 0.06 | 1.20 | 1.32 |
| cbbtc_v21 | L | 10.84 | 3.37 | 7.18 | 2.23 | 2.58 | 0.94 | 1.46 | 2.63 | 3.64 | 4.14 | 23/64 | -0.35 | 0.85 | 2.03 | 0.71 | 0.20 | 1.14 | 1.32 |
| tbtc_v21 | L | 11.26 | 3.50 | 7.16 | 2.23 | 2.73 | 1.02 | 1.57 | 2.89 | 3.87 | 4.30 | 20/64 | -0.50 | 0.87 | 1.98 | 0.81 | 0.24 | 1.27 | 1.32 |
| wbtc_v3 | R1 | 2.17 | 1.66 | 1.85 | 1.41 | 1.39 | 0.90 | 1.30 | 1.41 | 1.53 | 1.67 | 33/64 | 0.02 | 0.14 | 1.24 | 0.16 | 0.18 | 0.25 | 0.91 |
| wbtc_v3 | R2 | 2.17 | 1.66 | 1.77 | 1.35 | 1.70 | 1.07 | 1.57 | 1.72 | 1.89 | 2.02 | 3/64 | -0.35 | 0.17 | 1.51 | 0.24 | -0.15 | 0.31 | 1.05 |
| wbtc_v3 | R3 | 2.17 | 1.66 | 1.91 | 1.47 | 1.39 | 0.91 | 1.29 | 1.39 | 1.53 | 1.67 | 47/64 | 0.07 | 0.14 | 1.24 | 0.16 | 0.23 | 0.20 | 0.91 |
| wbtc_v3 | R4 | 2.17 | 1.66 | 2.26 | 1.73 | 2.28 | 1.22 | 1.76 | 2.45 | 2.63 | 2.76 | 7/64 | -0.55 | 0.40 | 1.93 | 0.49 | -0.20 | -0.07 | 1.20 |
| cbbtc_v3 | R1 | 2.26 | 1.73 | 1.90 | 1.45 | 1.32 | 0.66 | 1.12 | 1.37 | 1.47 | 1.60 | 55/64 | 0.13 | 0.18 | 1.22 | 0.13 | 0.23 | 0.28 | 0.91 |
| cbbtc_v3 | R2 | 2.26 | 1.73 | 1.87 | 1.43 | 1.57 | 0.77 | 1.17 | 1.64 | 1.82 | 1.91 | 13/64 | -0.13 | 0.26 | 1.49 | 0.19 | -0.06 | 0.30 | 1.05 |
| cbbtc_v3 | R3 | 2.26 | 1.73 | 1.91 | 1.46 | 1.33 | 0.67 | 1.16 | 1.36 | 1.48 | 1.59 | 55/64 | 0.13 | 0.17 | 1.22 | 0.13 | 0.24 | 0.27 | 0.90 |
| cbbtc_v3 | R4 | 2.26 | 1.73 | 2.18 | 1.67 | 1.93 | 0.91 | 1.21 | 2.06 | 2.39 | 2.56 | 15/64 | -0.26 | 0.45 | 1.86 | 0.36 | -0.19 | 0.06 | 1.21 |
| tbtc_v3 | R1 | 1.96 | 1.50 | 1.85 | 1.41 | 1.32 | 0.76 | 1.15 | 1.34 | 1.50 | 1.63 | 47/64 | 0.09 | 0.16 | 1.15 | 0.15 | 0.26 | 0.09 | 1.02 |
| tbtc_v3 | R2 | 1.96 | 1.50 | 1.90 | 1.45 | 1.57 | 0.85 | 1.25 | 1.63 | 1.82 | 1.92 | 13/64 | -0.11 | 0.24 | 1.43 | 0.22 | 0.02 | 0.05 | 1.06 |
| tbtc_v3 | R3 | 1.96 | 1.50 | 1.86 | 1.42 | 1.32 | 0.79 | 1.15 | 1.34 | 1.51 | 1.63 | 47/64 | 0.10 | 0.16 | 1.15 | 0.15 | 0.28 | 0.08 | 1.10 |
| tbtc_v3 | R4 | 1.96 | 1.50 | 2.28 | 1.75 | 2.15 | 1.11 | 1.42 | 2.26 | 2.55 | 2.68 | 12/64 | -0.40 | 0.41 | 1.84 | 0.47 | -0.09 | -0.25 | 1.25 |

### M2 xcp_profit growth, driving price wrapper/crvUSD

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 19.06 | 4.85 | 12.70 | 3.23 | 4.61 | 1.10 | 1.73 | 4.95 | 6.81 | 7.66 | 15/64 | -1.38 | 1.90 | 3.35 | 1.78 | -0.12 | 1.62 | 1.16 |
| cbbtc_v21 | L | 18.71 | 4.74 | 12.76 | 3.23 | 4.38 | 0.94 | 1.73 | 4.58 | 6.60 | 6.92 | 15/64 | -1.14 | 1.79 | 3.37 | 1.75 | -0.13 | 1.51 | 1.17 |
| tbtc_v21 | L | 20.84 | 5.23 | 12.75 | 3.20 | 4.45 | 0.93 | 2.36 | 4.61 | 6.85 | 7.83 | 17/64 | -1.25 | 1.74 | 3.02 | 1.58 | 0.18 | 2.03 | 1.11 |
| wbtc_v3 | R1 | 6.05 | 3.31 | 4.99 | 2.73 | 4.47 | 2.34 | 3.71 | 4.70 | 4.94 | 5.36 | 2/64 | -1.75 | 0.60 | 3.97 | 0.92 | -1.24 | 0.58 | 2.08 |
| wbtc_v3 | R2 | 6.05 | 3.31 | 5.02 | 2.75 | 4.36 | 1.75 | 3.14 | 4.69 | 5.03 | 5.52 | 5/64 | -1.61 | 0.80 | 3.92 | 1.02 | -1.17 | 0.56 | 1.89 |
| wbtc_v3 | R3 | 6.05 | 3.31 | 4.89 | 2.67 | 4.51 | 2.66 | 3.71 | 4.73 | 4.97 | 5.37 | 1/64 | -1.84 | 0.55 | 4.00 | 0.92 | -1.33 | 0.63 | 2.05 |
| wbtc_v3 | R4 | 6.05 | 3.31 | 4.60 | 2.51 | 4.22 | 1.66 | 2.77 | 4.39 | 5.27 | 5.87 | 6/64 | -1.71 | 0.98 | 3.58 | 1.11 | -1.06 | 0.79 | 1.73 |
| cbbtc_v3 | R1 | 6.64 | 3.59 | 4.94 | 2.67 | 4.32 | 1.96 | 3.05 | 4.56 | 4.91 | 5.36 | 4/64 | -1.65 | 0.76 | 4.38 | 0.58 | -1.71 | 0.92 | 2.36 |
| cbbtc_v3 | R2 | 6.64 | 3.59 | 4.97 | 2.69 | 4.21 | 1.61 | 2.60 | 4.56 | 5.08 | 5.40 | 7/64 | -1.51 | 0.92 | 4.16 | 0.77 | -1.47 | 0.90 | 1.92 |
| cbbtc_v3 | R3 | 6.64 | 3.59 | 4.91 | 2.66 | 4.33 | 2.00 | 3.05 | 4.56 | 4.93 | 5.40 | 4/64 | -1.67 | 0.76 | 4.42 | 0.59 | -1.75 | 0.93 | 2.17 |
| cbbtc_v3 | R4 | 6.64 | 3.59 | 4.66 | 2.52 | 4.20 | 1.58 | 2.30 | 4.47 | 5.24 | 5.65 | 7/64 | -1.67 | 1.02 | 4.09 | 0.86 | -1.56 | 1.07 | 1.77 |
| tbtc_v3 | R1 | 5.45 | 2.91 | 6.04 | 3.22 | 4.31 | 2.04 | 3.36 | 4.54 | 4.85 | 5.02 | 5/64 | -1.09 | 0.65 | 3.96 | 0.92 | -0.74 | -0.31 | 1.81 |
| tbtc_v3 | R2 | 5.45 | 2.91 | 4.56 | 2.43 | 4.30 | 2.01 | 3.12 | 4.56 | 4.93 | 5.07 | 3/64 | -1.86 | 0.74 | 3.87 | 1.00 | -1.44 | 0.48 | 1.74 |
| tbtc_v3 | R3 | 5.45 | 2.91 | 6.11 | 3.26 | 4.29 | 2.02 | 3.29 | 4.53 | 4.85 | 5.01 | 5/64 | -1.02 | 0.66 | 4.02 | 0.87 | -0.76 | -0.35 | 1.82 |
| tbtc_v3 | R4 | 5.45 | 2.91 | 4.55 | 2.43 | 4.37 | 1.88 | 3.38 | 4.67 | 5.16 | 5.29 | 3/64 | -1.94 | 0.84 | 3.66 | 1.02 | -1.23 | 0.48 | 1.63 |

### M2 xcp_profit growth, driving price btc_usd

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 19.06 | 5.92 | 12.76 | 3.96 | 4.92 | 0.80 | 2.09 | 5.15 | 7.27 | 8.41 | 17/64 | -0.96 | 1.74 | 3.49 | 1.55 | 0.48 | 1.96 | 1.43 |
| cbbtc_v21 | L | 18.71 | 5.81 | 12.92 | 4.01 | 4.62 | 1.08 | 1.88 | 4.53 | 6.82 | 7.76 | 24/64 | -0.60 | 1.76 | 3.29 | 1.45 | 0.73 | 1.80 | 1.43 |
| tbtc_v21 | L | 20.84 | 6.48 | 12.88 | 4.00 | 4.91 | 1.06 | 2.42 | 5.28 | 7.26 | 7.88 | 22/64 | -0.91 | 1.83 | 3.17 | 1.72 | 0.83 | 2.47 | 1.43 |
| wbtc_v3 | R1 | 6.05 | 4.63 | 5.90 | 4.52 | 4.38 | 2.92 | 4.13 | 4.42 | 4.80 | 5.27 | 41/64 | 0.13 | 0.41 | 3.95 | 0.54 | 0.57 | 0.11 | 2.89 |
| wbtc_v3 | R2 | 6.05 | 4.63 | 4.82 | 3.69 | 4.54 | 2.92 | 4.12 | 4.60 | 4.99 | 5.18 | 5/64 | -0.85 | 0.44 | 4.04 | 0.68 | -0.36 | 0.94 | 2.68 |
| wbtc_v3 | R3 | 6.05 | 4.63 | 6.09 | 4.66 | 4.38 | 2.87 | 4.16 | 4.39 | 4.80 | 5.29 | 53/64 | 0.28 | 0.40 | 3.97 | 0.56 | 0.69 | -0.03 | 2.93 |
| wbtc_v3 | R4 | 6.05 | 4.63 | 4.50 | 3.44 | 4.55 | 2.30 | 3.51 | 4.90 | 5.27 | 5.51 | 6/64 | -1.11 | 0.82 | 3.82 | 0.98 | -0.38 | 1.18 | 2.43 |
| cbbtc_v3 | R1 | 6.64 | 5.08 | 6.12 | 4.68 | 4.16 | 2.11 | 3.56 | 4.34 | 4.58 | 4.97 | 61/64 | 0.52 | 0.55 | 3.90 | 0.42 | 0.78 | 0.40 | 2.90 |
| cbbtc_v3 | R2 | 6.64 | 5.08 | 4.80 | 3.68 | 4.19 | 2.05 | 3.15 | 4.37 | 4.83 | 5.11 | 12/64 | -0.52 | 0.70 | 4.01 | 0.54 | -0.33 | 1.40 | 2.67 |
| cbbtc_v3 | R3 | 6.64 | 5.08 | 6.20 | 4.75 | 4.17 | 2.09 | 3.55 | 4.34 | 4.62 | 4.96 | 62/64 | 0.58 | 0.55 | 3.90 | 0.44 | 0.85 | 0.33 | 2.92 |
| cbbtc_v3 | R4 | 6.64 | 5.08 | 4.56 | 3.49 | 4.15 | 1.96 | 2.56 | 4.47 | 5.13 | 5.51 | 15/64 | -0.66 | 0.98 | 3.98 | 0.81 | -0.50 | 1.59 | 2.49 |
| tbtc_v3 | R1 | 5.45 | 4.17 | 5.95 | 4.55 | 4.11 | 2.39 | 3.64 | 4.18 | 4.59 | 5.01 | 56/64 | 0.44 | 0.48 | 3.66 | 0.51 | 0.89 | -0.38 | 3.29 |
| tbtc_v3 | R2 | 5.45 | 4.17 | 5.09 | 3.89 | 4.17 | 2.24 | 3.28 | 4.33 | 4.77 | 5.20 | 12/64 | -0.27 | 0.63 | 3.83 | 0.64 | 0.06 | 0.28 | 2.77 |
| tbtc_v3 | R3 | 5.45 | 4.17 | 6.04 | 4.62 | 4.13 | 2.38 | 3.71 | 4.19 | 4.60 | 5.01 | 58/64 | 0.49 | 0.46 | 3.65 | 0.52 | 0.97 | -0.45 | 3.41 |
| tbtc_v3 | R4 | 5.45 | 4.17 | 4.53 | 3.47 | 4.27 | 2.08 | 2.85 | 4.51 | 5.10 | 5.33 | 12/64 | -0.80 | 0.84 | 3.65 | 0.96 | -0.18 | 0.71 | 2.46 |

### M3 value per share against sqrt(p), driving price wrapper/crvUSD

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -1.82 | -0.46 | -6.02 | -1.53 | 0.07 | -11.48 | -5.40 | 1.45 | 3.47 | 3.92 | 18/64 | -1.60 | 3.55 | -3.15 | 2.38 | 1.62 | 1.07 | -5.19 |
| cbbtc_v21 | L | -2.42 | -0.61 | -5.92 | -1.50 | 0.05 | -9.48 | -4.38 | 1.18 | 3.26 | 3.62 | 16/64 | -1.55 | 3.24 | -2.57 | 2.72 | 1.07 | 0.89 | -5.15 |
| tbtc_v21 | L | 7.03 | 1.76 | -5.96 | -1.49 | 0.20 | -11.46 | -3.65 | 1.36 | 3.44 | 4.23 | 16/64 | -1.69 | 3.36 | -3.01 | 1.93 | 1.52 | 3.26 | -5.30 |
| wbtc_v3 | R1 | -3.59 | -1.96 | -3.67 | -2.01 | 0.81 | -7.22 | -0.05 | 1.34 | 1.59 | 1.74 | 3/64 | -2.81 | 1.43 | -0.17 | 2.22 | -1.84 | 0.04 | -2.08 |
| wbtc_v3 | R2 | -3.59 | -1.96 | -7.23 | -3.95 | 0.50 | -11.27 | -1.83 | 1.37 | 1.88 | 2.09 | 3/64 | -4.46 | 2.44 | -0.13 | 2.15 | -3.82 | 1.99 | -2.71 |
| wbtc_v3 | R3 | -3.59 | -1.96 | -4.47 | -2.45 | 0.88 | -7.21 | 0.08 | 1.37 | 1.59 | 1.74 | 1/64 | -3.32 | 1.31 | -0.14 | 2.21 | -2.31 | 0.48 | -2.21 |
| wbtc_v3 | R4 | -3.59 | -1.96 | -7.12 | -3.89 | 0.25 | -11.96 | -3.02 | 1.19 | 2.62 | 2.94 | 5/64 | -4.15 | 3.11 | -0.83 | 2.12 | -3.06 | 1.93 | -3.24 |
| cbbtc_v3 | R1 | -6.45 | -3.49 | -4.16 | -2.25 | 0.47 | -6.56 | -1.72 | 1.36 | 1.56 | 1.73 | 6/64 | -2.73 | 1.72 | 0.58 | 1.48 | -2.83 | -1.24 | -1.14 |
| cbbtc_v3 | R2 | -6.45 | -3.49 | -7.26 | -3.93 | 0.27 | -6.92 | -2.78 | 1.38 | 1.82 | 1.99 | 4/64 | -4.20 | 2.24 | 0.21 | 1.77 | -4.14 | 0.43 | -2.58 |
| cbbtc_v3 | R3 | -6.45 | -3.49 | -4.05 | -2.19 | 0.48 | -6.55 | -1.70 | 1.36 | 1.56 | 1.73 | 6/64 | -2.67 | 1.71 | 0.60 | 1.46 | -2.79 | -1.30 | -1.86 |
| cbbtc_v3 | R4 | -6.45 | -3.49 | -6.73 | -3.64 | 0.27 | -8.34 | -3.26 | 1.71 | 2.33 | 2.58 | 5/64 | -3.91 | 2.67 | -0.00 | 1.96 | -3.64 | 0.15 | -3.12 |
| tbtc_v3 | R1 | -4.18 | -2.23 | 1.69 | 0.90 | 0.62 | -8.76 | -1.17 | 1.29 | 1.53 | 1.71 | 16/64 | 0.28 | 1.77 | -0.02 | 1.97 | 0.92 | -3.13 | -2.94 |
| tbtc_v3 | R2 | -4.18 | -2.23 | -7.42 | -3.96 | 0.80 | -8.83 | -1.19 | 1.56 | 1.83 | 2.01 | 4/64 | -4.76 | 1.96 | -0.43 | 2.44 | -3.54 | 1.73 | -3.19 |
| tbtc_v3 | R3 | -4.18 | -2.23 | 1.69 | 0.90 | 0.61 | -8.87 | -1.12 | 1.27 | 1.53 | 1.70 | 17/64 | 0.29 | 1.78 | 0.14 | 1.91 | 0.76 | -3.13 | -2.95 |
| tbtc_v3 | R4 | -4.18 | -2.23 | -7.33 | -3.91 | 1.10 | -8.79 | -1.17 | 1.99 | 2.51 | 2.67 | 3/64 | -5.01 | 2.35 | -0.86 | 2.14 | -3.05 | 1.68 | -3.61 |

### M3 value per share against sqrt(p), driving price btc_usd

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -1.96 | -0.61 | -6.35 | -1.97 | 0.36 | -12.13 | -4.26 | 1.66 | 3.60 | 4.47 | 15/64 | -2.34 | 3.39 | -4.15 | 1.85 | 2.18 | 1.36 | -6.37 |
| cbbtc_v21 | L | -2.63 | -0.82 | -6.24 | -1.94 | -0.15 | -8.41 | -4.80 | 0.64 | 3.19 | 4.13 | 19/64 | -1.79 | 3.17 | -4.28 | 2.21 | 2.34 | 1.12 | -6.37 |
| tbtc_v21 | L | 6.92 | 2.15 | -6.28 | -1.95 | 0.54 | -8.84 | -5.10 | 1.70 | 3.54 | 4.19 | 12/64 | -2.49 | 3.40 | -4.29 | 2.61 | 2.34 | 4.10 | -6.37 |
| wbtc_v3 | R1 | -3.69 | -2.82 | 0.39 | 0.30 | 1.03 | -5.24 | 0.06 | 1.35 | 1.51 | 1.67 | 7/64 | -0.73 | 1.07 | 0.24 | 1.91 | 0.06 | -3.13 | -3.11 |
| wbtc_v3 | R2 | -3.69 | -2.82 | -7.37 | -5.64 | 1.22 | -5.92 | -0.01 | 1.65 | 1.84 | 2.01 | 1/64 | -6.85 | 1.25 | -0.10 | 2.50 | -5.54 | 2.81 | -3.79 |
| wbtc_v3 | R3 | -3.69 | -2.82 | 1.69 | 1.29 | 1.02 | -5.31 | -0.37 | 1.34 | 1.52 | 1.67 | 22/64 | 0.27 | 1.06 | 0.31 | 1.88 | 0.98 | -4.11 | -3.08 |
| wbtc_v3 | R4 | -3.69 | -2.82 | -7.35 | -5.63 | 1.30 | -5.91 | -1.47 | 2.18 | 2.54 | 2.75 | 1/64 | -6.93 | 1.89 | -1.65 | 2.73 | -3.98 | 2.80 | -4.63 |
| cbbtc_v3 | R1 | -6.63 | -5.07 | 1.76 | 1.35 | 0.60 | -12.44 | -0.30 | 1.29 | 1.46 | 1.59 | 40/64 | 0.74 | 1.98 | 0.46 | 1.72 | 0.89 | -6.42 | -3.12 |
| cbbtc_v3 | R2 | -6.63 | -5.07 | -7.45 | -5.70 | 0.45 | -12.65 | -2.31 | 1.37 | 1.75 | 1.90 | 2/64 | -6.15 | 2.54 | 0.08 | 2.23 | -5.78 | 0.63 | -3.80 |
| cbbtc_v3 | R3 | -6.63 | -5.07 | 1.73 | 1.32 | 0.59 | -12.38 | -0.35 | 1.28 | 1.46 | 1.58 | 35/64 | 0.73 | 1.98 | 0.44 | 1.76 | 0.89 | -6.40 | -3.10 |
| cbbtc_v3 | R4 | -6.63 | -5.07 | -7.45 | -5.70 | 0.09 | -12.94 | -4.30 | 1.40 | 2.28 | 2.48 | 6/64 | -5.79 | 3.19 | -0.94 | 2.96 | -4.75 | 0.62 | -4.43 |
| tbtc_v3 | R1 | -4.28 | -3.28 | 1.73 | 1.32 | 0.47 | -7.61 | -1.48 | 1.26 | 1.49 | 1.63 | 41/64 | 0.85 | 1.90 | 0.37 | 1.85 | 0.95 | -4.60 | -1.78 |
| tbtc_v3 | R2 | -4.28 | -3.28 | -3.56 | -2.73 | 0.32 | -8.33 | -3.62 | 1.43 | 1.80 | 1.90 | 8/64 | -3.04 | 2.39 | 0.13 | 2.20 | -2.86 | -0.55 | -3.54 |
| tbtc_v3 | R3 | -4.28 | -3.28 | 1.78 | 1.36 | 0.53 | -7.60 | -1.44 | 1.26 | 1.50 | 1.63 | 46/64 | 0.84 | 1.81 | 0.29 | 1.94 | 1.08 | -4.64 | -1.41 |
| tbtc_v3 | R4 | -4.28 | -3.28 | -7.29 | -5.58 | 0.37 | -10.76 | -3.28 | 1.23 | 2.49 | 2.68 | 3/64 | -5.95 | 2.72 | -1.60 | 3.00 | -3.98 | 2.30 | -4.53 |

### M4 LP against the 50/50 hold, driving price wrapper/crvUSD

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -11.94 | -3.04 | -16.13 | -4.10 | -1.31 | -19.64 | -9.07 | 0.56 | 3.23 | 3.67 | 16/64 | -2.79 | 5.03 | -5.72 | 2.38 | 1.62 | 1.07 | -7.76 |
| cbbtc_v21 | L | -12.48 | -3.16 | -15.98 | -4.05 | -1.13 | -15.37 | -7.10 | 0.69 | 3.18 | 3.60 | 14/64 | -2.92 | 4.73 | -5.12 | 2.72 | 1.07 | 0.89 | -7.70 |
| tbtc_v21 | L | -3.05 | -0.76 | -16.03 | -4.02 | -0.88 | -18.75 | -6.07 | 1.03 | 2.96 | 3.77 | 13/64 | -3.15 | 4.82 | -5.54 | 1.93 | 1.52 | 3.26 | -7.83 |
| wbtc_v3 | R1 | -7.05 | -3.86 | -7.13 | -3.90 | -0.37 | -14.49 | -2.36 | 0.65 | 1.41 | 1.57 | 6/64 | -3.53 | 2.75 | -2.06 | 2.22 | -1.84 | 0.04 | -3.97 |
| wbtc_v3 | R2 | -7.05 | -3.86 | -10.69 | -5.85 | -0.67 | -20.04 | -4.66 | 0.78 | 1.69 | 1.88 | 4/64 | -5.18 | 3.90 | -2.03 | 2.15 | -3.82 | 1.99 | -4.60 |
| wbtc_v3 | R3 | -7.05 | -3.86 | -7.93 | -4.34 | -0.29 | -14.48 | -2.28 | 0.63 | 1.42 | 1.57 | 5/64 | -4.04 | 2.66 | -2.03 | 2.21 | -2.31 | 0.48 | -4.10 |
| wbtc_v3 | R4 | -7.05 | -3.86 | -10.58 | -5.79 | -0.92 | -20.72 | -5.79 | 0.53 | 2.46 | 2.64 | 7/64 | -4.87 | 4.66 | -2.73 | 2.12 | -3.06 | 1.93 | -5.14 |
| cbbtc_v3 | R1 | -9.92 | -5.37 | -7.63 | -4.13 | -0.61 | -12.00 | -4.24 | 0.54 | 1.44 | 1.72 | 7/64 | -3.52 | 2.77 | -1.30 | 1.48 | -2.83 | -1.24 | -3.02 |
| cbbtc_v3 | R2 | -9.92 | -5.37 | -10.72 | -5.80 | -0.82 | -12.36 | -5.13 | 0.73 | 1.69 | 1.99 | 6/64 | -4.99 | 3.39 | -1.67 | 1.77 | -4.14 | 0.43 | -4.46 |
| cbbtc_v3 | R3 | -9.92 | -5.37 | -7.51 | -4.07 | -0.61 | -11.99 | -4.25 | 0.54 | 1.42 | 1.72 | 8/64 | -3.46 | 2.77 | -1.27 | 1.46 | -2.79 | -1.30 | -3.73 |
| cbbtc_v3 | R4 | -9.92 | -5.37 | -10.19 | -5.52 | -0.82 | -12.76 | -6.05 | 0.87 | 2.12 | 2.51 | 8/64 | -4.70 | 3.82 | -1.88 | 1.96 | -3.64 | 0.15 | -4.99 |
| tbtc_v3 | R1 | -7.69 | -4.11 | -1.82 | -0.97 | -0.12 | -11.73 | -2.43 | 0.87 | 1.46 | 1.57 | 14/64 | -0.85 | 2.45 | -1.89 | 1.97 | 0.92 | -3.13 | -4.81 |
| tbtc_v3 | R2 | -7.69 | -4.11 | -10.93 | -5.83 | 0.06 | -11.80 | -1.77 | 1.12 | 1.74 | 1.87 | 4/64 | -5.89 | 2.83 | -2.30 | 2.44 | -3.54 | 1.73 | -5.07 |
| tbtc_v3 | R3 | -7.69 | -4.11 | -1.82 | -0.97 | -0.13 | -11.84 | -2.43 | 0.85 | 1.43 | 1.57 | 14/64 | -0.84 | 2.46 | -1.74 | 1.91 | 0.76 | -3.13 | -4.82 |
| tbtc_v3 | R4 | -7.69 | -4.11 | -10.84 | -5.78 | 0.36 | -15.59 | -1.83 | 1.59 | 2.39 | 2.54 | 3/64 | -6.15 | 3.28 | -2.73 | 2.14 | -3.05 | 1.68 | -5.48 |

### M4 LP against the 50/50 hold, driving price btc_usd

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -12.16 | -3.78 | -16.55 | -5.14 | -0.70 | -19.59 | -6.09 | 1.03 | 3.32 | 4.00 | 11/64 | -4.44 | 4.75 | -7.32 | 1.85 | 2.18 | 1.36 | -9.54 |
| cbbtc_v21 | L | -12.84 | -3.99 | -16.45 | -5.11 | -1.37 | -13.16 | -8.22 | -0.07 | 2.95 | 3.87 | 12/64 | -3.74 | 4.33 | -7.45 | 2.21 | 2.34 | 1.12 | -9.54 |
| tbtc_v21 | L | -3.29 | -1.02 | -16.49 | -5.12 | -0.40 | -13.89 | -8.15 | 1.35 | 3.46 | 4.17 | 9/64 | -4.73 | 4.56 | -7.46 | 2.61 | 2.34 | 4.10 | -9.54 |
| wbtc_v3 | R1 | -7.24 | -5.54 | -3.16 | -2.41 | 0.27 | -7.66 | -1.35 | 0.93 | 1.38 | 1.59 | 4/64 | -2.69 | 1.62 | -2.48 | 1.91 | 0.06 | -3.13 | -5.83 |
| wbtc_v3 | R2 | -7.24 | -5.54 | -10.92 | -8.35 | 0.46 | -8.34 | -1.01 | 1.10 | 1.67 | 1.89 | 0/64 | -8.82 | 1.77 | -2.82 | 2.50 | -5.54 | 2.81 | -6.50 |
| wbtc_v3 | R3 | -7.24 | -5.54 | -1.86 | -1.43 | 0.26 | -7.74 | -1.36 | 0.93 | 1.37 | 1.61 | 6/64 | -1.69 | 1.59 | -2.41 | 1.88 | 0.98 | -4.11 | -5.80 |
| wbtc_v3 | R4 | -7.24 | -5.54 | -10.91 | -8.34 | 0.54 | -8.33 | -3.14 | 1.46 | 2.42 | 2.61 | 0/64 | -8.89 | 2.50 | -4.36 | 2.73 | -3.98 | 2.80 | -7.35 |
| cbbtc_v3 | R1 | -10.18 | -7.79 | -1.79 | -1.37 | -0.80 | -20.00 | -4.10 | 0.27 | 1.32 | 1.55 | 18/64 | -0.57 | 3.17 | -2.26 | 1.72 | 0.89 | -6.42 | -5.83 |
| cbbtc_v3 | R2 | -10.18 | -7.79 | -11.00 | -8.42 | -0.95 | -20.21 | -5.03 | 0.56 | 1.57 | 1.87 | 2/64 | -7.46 | 3.89 | -2.64 | 2.23 | -5.78 | 0.63 | -6.51 |
| cbbtc_v3 | R3 | -10.18 | -7.79 | -1.82 | -1.39 | -0.81 | -19.94 | -4.13 | 0.28 | 1.31 | 1.54 | 18/64 | -0.58 | 3.17 | -2.28 | 1.76 | 0.89 | -6.40 | -5.82 |
| cbbtc_v3 | R4 | -10.18 | -7.79 | -11.00 | -8.41 | -1.31 | -20.50 | -8.28 | 0.48 | 2.00 | 2.44 | 7/64 | -7.11 | 4.69 | -3.66 | 2.96 | -4.75 | 0.62 | -7.15 |
| tbtc_v3 | R1 | -7.84 | -6.00 | -1.83 | -1.40 | -0.58 | -14.39 | -4.06 | 0.38 | 1.35 | 1.49 | 12/64 | -0.82 | 2.89 | -2.35 | 1.85 | 0.95 | -4.60 | -4.50 |
| tbtc_v3 | R2 | -7.84 | -6.00 | -7.12 | -5.45 | -0.74 | -15.11 | -6.27 | 0.49 | 1.64 | 1.74 | 8/64 | -4.71 | 3.46 | -2.59 | 2.20 | -2.86 | -0.55 | -6.26 |
| tbtc_v3 | R3 | -7.84 | -6.00 | -1.77 | -1.36 | -0.53 | -14.37 | -3.49 | 0.38 | 1.35 | 1.50 | 12/64 | -0.83 | 2.80 | -2.43 | 1.94 | 1.08 | -4.64 | -4.13 |
| tbtc_v3 | R4 | -7.84 | -6.00 | -10.85 | -8.30 | -0.69 | -17.54 | -5.91 | 0.51 | 2.37 | 2.60 | 4/64 | -7.61 | 3.86 | -4.32 | 3.00 | -3.98 | 2.30 | -7.25 |

### M5 against the best rebalancing rule, driving price wrapper/crvUSD

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -6.49 | -1.65 | -10.68 | -2.72 | -1.25 | -13.57 | -6.58 | 0.39 | 2.35 | 2.95 | 22/64 | -1.47 | 3.74 | -4.56 | 2.40 | 1.84 | 1.07 | -6.87 |
| cbbtc_v21 | L | -7.06 | -1.79 | -10.56 | -2.67 | -1.32 | -11.64 | -6.40 | -0.09 | 2.25 | 2.66 | 19/64 | -1.36 | 3.48 | -3.99 | 2.81 | 1.31 | 0.89 | -6.82 |
| tbtc_v21 | L | 2.36 | 0.59 | -10.62 | -2.66 | -1.24 | -13.45 | -5.51 | -0.04 | 2.16 | 3.19 | 18/64 | -1.43 | 3.58 | -4.41 | 2.03 | 1.75 | 3.26 | -6.96 |
| wbtc_v3 | R1 | -6.85 | -3.75 | -6.93 | -3.79 | -0.72 | -10.13 | -2.26 | -0.29 | 0.47 | 0.67 | 3/64 | -3.07 | 1.69 | -1.80 | 2.50 | -1.99 | 0.04 | -4.92 |
| wbtc_v3 | R2 | -6.85 | -3.75 | -10.49 | -5.74 | -1.02 | -14.64 | -3.43 | -0.27 | 0.80 | 0.96 | 3/64 | -4.72 | 2.77 | -1.77 | 2.35 | -3.97 | 1.99 | -5.56 |
| wbtc_v3 | R3 | -6.85 | -3.75 | -7.73 | -4.23 | -0.65 | -10.11 | -1.97 | -0.16 | 0.47 | 0.67 | 2/64 | -3.58 | 1.60 | -1.77 | 2.49 | -2.46 | 0.48 | -5.06 |
| wbtc_v3 | R4 | -6.85 | -3.75 | -10.38 | -5.68 | -1.27 | -15.32 | -4.43 | -0.21 | 1.54 | 1.71 | 4/64 | -4.41 | 3.46 | -2.47 | 2.28 | -3.21 | 1.93 | -6.09 |
| cbbtc_v3 | R1 | -9.73 | -5.27 | -7.44 | -4.03 | -0.98 | -8.84 | -3.70 | -0.17 | 0.48 | 0.76 | 6/64 | -3.05 | 2.00 | -0.89 | 1.51 | -3.14 | -1.24 | -3.95 |
| cbbtc_v3 | R2 | -9.73 | -5.27 | -10.53 | -5.70 | -1.18 | -9.20 | -4.44 | -0.04 | 0.74 | 1.03 | 4/64 | -4.52 | 2.55 | -1.26 | 1.78 | -4.44 | 0.43 | -5.39 |
| cbbtc_v3 | R3 | -9.73 | -5.27 | -7.32 | -3.96 | -0.98 | -8.84 | -3.70 | -0.19 | 0.48 | 0.76 | 6/64 | -2.99 | 2.00 | -0.87 | 1.50 | -3.10 | -1.30 | -4.67 |
| cbbtc_v3 | R4 | -9.73 | -5.27 | -10.00 | -5.41 | -1.19 | -10.58 | -4.74 | 0.11 | 1.26 | 1.56 | 6/64 | -4.23 | 2.96 | -1.47 | 2.00 | -3.94 | 0.15 | -5.93 |
| tbtc_v3 | R1 | -7.47 | -3.99 | -1.60 | -0.85 | -0.83 | -12.50 | -3.35 | -0.10 | 0.45 | 0.64 | 19/64 | -0.02 | 2.13 | -1.55 | 2.21 | 0.70 | -3.13 | -5.72 |
| tbtc_v3 | R2 | -7.47 | -3.99 | -10.71 | -5.71 | -0.65 | -12.57 | -3.05 | 0.20 | 0.75 | 0.95 | 4/64 | -5.07 | 2.33 | -1.96 | 2.74 | -3.76 | 1.73 | -5.98 |
| tbtc_v3 | R3 | -7.47 | -3.99 | -1.60 | -0.85 | -0.83 | -12.61 | -3.38 | -0.11 | 0.45 | 0.64 | 18/64 | -0.02 | 2.14 | -1.39 | 2.14 | 0.54 | -3.13 | -5.73 |
| tbtc_v3 | R4 | -7.47 | -3.99 | -10.61 | -5.66 | -0.35 | -12.38 | -3.23 | 0.55 | 1.47 | 1.68 | 3/64 | -5.32 | 2.74 | -2.39 | 2.38 | -3.28 | 1.68 | -6.39 |

### M5 against the best rebalancing rule, driving price btc_usd

| pool | ps | chain_pct | chain_u | P0_pct | P0_u | P1_mean_u | P1_min | P1_p10 | P1_p50 | P1_p90 | P1_max | P0_below | P0_minus_P1 | P1_sd | P2_mean | P2_sd | P0_minus_P2 | chain_minus_P0 | P5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -6.64 | -2.06 | -11.04 | -3.43 | -0.98 | -14.38 | -5.56 | 0.27 | 2.54 | 3.46 | 13/64 | -2.45 | 3.54 | -5.65 | 1.95 | 2.22 | 1.36 | -8.45 |
| cbbtc_v21 | L | -7.33 | -2.28 | -10.94 | -3.40 | -1.63 | -10.08 | -6.72 | -0.65 | 2.19 | 3.14 | 19/64 | -1.77 | 3.35 | -5.80 | 2.27 | 2.40 | 1.12 | -8.45 |
| tbtc_v21 | L | 2.22 | 0.69 | -10.98 | -3.41 | -0.75 | -10.64 | -6.67 | 0.43 | 2.41 | 3.21 | 11/64 | -2.67 | 3.53 | -5.92 | 2.68 | 2.50 | 4.10 | -8.45 |
| wbtc_v3 | R1 | -7.01 | -5.37 | -2.93 | -2.24 | -0.35 | -8.08 | -1.21 | 0.00 | 0.46 | 0.54 | 3/64 | -1.89 | 1.29 | -1.58 | 2.01 | -0.66 | -3.13 | -7.18 |
| wbtc_v3 | R2 | -7.01 | -5.37 | -10.69 | -8.18 | -0.16 | -8.77 | -1.05 | 0.21 | 0.71 | 0.86 | 1/64 | -8.02 | 1.45 | -1.92 | 2.55 | -6.27 | 2.81 | -7.85 |
| wbtc_v3 | R3 | -7.01 | -5.37 | -1.64 | -1.25 | -0.36 | -8.16 | -1.56 | -0.02 | 0.45 | 0.54 | 8/64 | -0.90 | 1.29 | -1.51 | 1.97 | 0.26 | -4.11 | -7.14 |
| wbtc_v3 | R4 | -7.01 | -5.37 | -10.68 | -8.17 | -0.08 | -8.76 | -2.81 | 0.73 | 1.46 | 1.64 | 1/64 | -8.10 | 2.10 | -3.46 | 2.79 | -4.71 | 2.80 | -8.69 |
| cbbtc_v3 | R1 | -9.95 | -7.62 | -1.57 | -1.20 | -1.05 | -15.65 | -2.57 | -0.45 | 0.30 | 0.42 | 18/64 | -0.15 | 2.23 | -1.38 | 1.74 | 0.19 | -6.42 | -7.18 |
| cbbtc_v3 | R2 | -9.95 | -7.62 | -10.77 | -8.24 | -1.20 | -15.86 | -3.65 | -0.31 | 0.55 | 0.77 | 2/64 | -7.04 | 2.85 | -1.76 | 2.29 | -6.48 | 0.63 | -7.86 |
| cbbtc_v3 | R3 | -9.95 | -7.62 | -1.60 | -1.22 | -1.06 | -15.59 | -2.60 | -0.49 | 0.29 | 0.42 | 18/64 | -0.16 | 2.23 | -1.40 | 1.79 | 0.18 | -6.40 | -7.17 |
| cbbtc_v3 | R4 | -9.95 | -7.62 | -10.77 | -8.24 | -1.55 | -16.16 | -6.67 | -0.25 | 1.09 | 1.42 | 4/64 | -6.69 | 3.53 | -2.79 | 3.04 | -5.46 | 0.62 | -8.49 |
| tbtc_v3 | R1 | -7.60 | -5.81 | -1.59 | -1.21 | -1.17 | -10.76 | -3.47 | -0.34 | 0.31 | 0.56 | 16/64 | -0.04 | 2.19 | -1.44 | 1.94 | 0.23 | -4.60 | -5.84 |
| tbtc_v3 | R2 | -7.60 | -5.81 | -6.88 | -5.26 | -1.33 | -11.48 | -5.47 | -0.07 | 0.61 | 0.88 | 7/64 | -3.94 | 2.83 | -1.68 | 2.30 | -3.58 | -0.55 | -7.60 |
| tbtc_v3 | R3 | -7.60 | -5.81 | -1.53 | -1.17 | -1.11 | -10.75 | -3.37 | -0.34 | 0.31 | 0.57 | 16/64 | -0.06 | 2.11 | -1.52 | 2.03 | 0.35 | -4.64 | -5.48 |
| tbtc_v3 | R4 | -7.60 | -5.81 | -10.61 | -8.12 | -1.27 | -13.91 | -5.76 | -0.39 | 1.34 | 1.63 | 3/64 | -6.84 | 3.10 | -3.41 | 3.10 | -4.71 | 2.30 | -8.60 |

## W-life: all ten M5 rules (units; chain and simulator P0)

wrapper:

| pool | ps | per1h chain | per1h P0 | per4h chain | per4h P0 | per1d chain | per1d P0 | per1w chain | per1w P0 | per30d chain | per30d P0 | band0.5 chain | band0.5 P0 | band1 chain | band1 P0 | band2 chain | band2 P0 | band5 chain | band5 P0 | band10 chain | band10 P0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -1.13 | -2.19 | -1.19 | -2.26 | -1.19 | -2.26 | -1.45 | -2.52 | -1.65 | -2.72 | -1.30 | -2.37 | -1.24 | -2.30 | -1.45 | -2.52 | -1.52 | -2.59 | -1.54 | -2.61 |
| cbbtc_v21 | L | -1.26 | -2.15 | -1.33 | -2.22 | -1.33 | -2.22 | -1.60 | -2.48 | -1.79 | -2.67 | -1.41 | -2.30 | -1.36 | -2.25 | -1.59 | -2.48 | -1.67 | -2.56 | -1.68 | -2.56 |
| tbtc_v21 | L | 1.12 | -2.14 | 1.06 | -2.20 | 1.06 | -2.20 | 0.79 | -2.47 | 0.59 | -2.66 | 0.96 | -2.30 | 0.97 | -2.29 | 0.88 | -2.38 | 0.72 | -2.54 | 0.71 | -2.55 |
| wbtc_v3 | R3 | -2.61 | -3.09 | -2.65 | -3.13 | -2.67 | -3.15 | -3.19 | -3.67 | -3.75 | -4.23 | -2.69 | -3.17 | -2.74 | -3.22 | -2.83 | -3.31 | -3.17 | -3.65 | -3.18 | -3.66 |
| cbbtc_v3 | R3 | -4.13 | -2.83 | -4.18 | -2.88 | -4.19 | -2.89 | -4.71 | -3.40 | -5.27 | -3.96 | -4.23 | -2.93 | -4.24 | -2.94 | -4.27 | -2.97 | -4.70 | -3.40 | -4.71 | -3.41 |
| tbtc_v3 | R3 | -2.85 | 0.29 | -2.89 | 0.24 | -2.92 | 0.21 | -3.43 | -0.29 | -3.99 | -0.85 | -2.98 | 0.15 | -3.05 | 0.08 | -3.00 | 0.13 | -3.65 | -0.52 | -3.46 | -0.32 |

btc_usd:

| pool | ps | per1h chain | per1h P0 | per4h chain | per4h P0 | per1d chain | per1d P0 | per1w chain | per1w P0 | per30d chain | per30d P0 | band0.5 chain | band0.5 P0 | band1 chain | band1 P0 | band2 chain | band2 P0 | band5 chain | band5 P0 | band10 chain | band10 P0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | -1.43 | -2.79 | -1.53 | -2.89 | -1.52 | -2.88 | -1.83 | -3.20 | -2.06 | -3.43 | -1.65 | -3.02 | -1.59 | -2.96 | -1.71 | -3.08 | -1.91 | -3.27 | -1.92 | -3.28 |
| cbbtc_v21 | L | -1.64 | -2.76 | -1.73 | -2.85 | -1.73 | -2.85 | -2.05 | -3.17 | -2.28 | -3.40 | -1.86 | -2.98 | -1.80 | -2.92 | -1.92 | -3.04 | -2.12 | -3.24 | -2.13 | -3.25 |
| tbtc_v21 | L | 1.32 | -2.78 | 1.23 | -2.87 | 1.25 | -2.86 | 0.93 | -3.17 | 0.69 | -3.41 | 1.10 | -3.00 | 1.16 | -2.94 | 1.04 | -3.06 | 0.85 | -3.25 | 0.84 | -3.27 |
| wbtc_v3 | R3 | -3.74 | 0.37 | -3.82 | 0.30 | -3.84 | 0.27 | -4.56 | -0.45 | -5.37 | -1.25 | -3.91 | 0.21 | -3.84 | 0.27 | -4.03 | 0.08 | -4.82 | -0.71 | -4.56 | -0.45 |
| cbbtc_v3 | R3 | -5.99 | 0.41 | -6.06 | 0.34 | -6.09 | 0.30 | -6.81 | -0.42 | -7.62 | -1.22 | -6.15 | 0.24 | -6.09 | 0.31 | -6.28 | 0.12 | -7.07 | -0.67 | -6.81 | -0.41 |
| tbtc_v3 | R3 | -4.18 | 0.47 | -4.24 | 0.41 | -4.30 | 0.35 | -5.01 | -0.37 | -5.81 | -1.17 | -4.36 | 0.28 | -4.19 | 0.45 | -4.49 | 0.16 | -5.28 | -0.64 | -5.02 | -0.38 |

## W-life: flows, turnover, fee income, donations, moves, references

Chain: donations (log growth), fee income, turnover, swap count, price_scale moves (swaps), sum |log| of moves, time-average |ln(P/price_scale)|. Simulator P0: turnover, fee income proxy, trades, moves, mean |ln(p/s)|. The differences chain minus simulator for turnover and fee income are `chain_turnover - sim_turnover` and `chain_fee_income - sim_fee_proxy` in these columns (and in `comparison_long`). Units: `rv`, `rv8` (RV/8) and `x_net` (the log price change over the window) are plain log quantities; `VR_hold` is a ratio; turnover is volume divided by pool value, summed over the window; fee income and donations are fractions of pool value (0.185 is 18.5 points); `*_n_moves` count price-scale moves; `*_abs_move` is the sum of the absolute log changes of the price scale; `*_mean_abs_dev` is the time average of |z| (a fraction, 0.080 is 8.0 points); `chain_z0` is z at the window start.

wrapper:

| pool | ps | rv | rv8 | x_net | VR_hold | chain_turnover | sim_turnover | chain_fee_income | sim_fee_proxy | chain_donations | chain_n_swaps | sim_n_trades | chain_n_moves | sim_n_moves | chain_abs_move | sim_abs_move | chain_mean_abs_dev | sim_mean_abs_dev | chain_z0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 0.314 | 0.039 | -0.915 | 2.661 | 18.101 | 19.388 | 0.185 | 0.194 | 0.042 | 32726 | 27041.000 | 8183.000 | 3504.000 | 3.360 | 1.852 | 0.080 | 0.171 | 0.002 |
| cbbtc_v21 | L | 0.316 | 0.039 | -0.912 | 2.634 | 18.038 | 19.455 | 0.184 | 0.195 | 0.042 | 39790 | 27240.000 | 9894.000 | 3542.000 | 3.711 | 1.873 | 0.077 | 0.170 | 0.002 |
| tbtc_v21 | L | 0.319 | 0.040 | -0.913 | 2.612 | 18.959 | 19.443 | 0.192 | 0.194 | 0.042 | 39872 | 27027.000 | 8300.000 | 3697.000 | 3.471 | 1.909 | 0.075 | 0.170 | 0.00019 |
| wbtc_v3 | R1 | 0.146 | 0.018 | -0.529 | 1.915 | 4.787 | 5.502 | 0.055 | 0.063 | 0.004 | 8142 | 9534.000 | 1055.000 | 182.000 | 0.672 | 0.424 | 0.088 | 0.119 | -0.003 |
| wbtc_v3 | R2 | 0.146 | 0.018 | -0.529 | 1.915 | 4.787 | 5.877 | 0.055 | 0.067 | 0.004 | 8142 | 9182.000 | 1055.000 | 2567.000 | 0.672 | 1.377 | 0.088 | 0.086 | -0.003 |
| wbtc_v3 | R3 | 0.146 | 0.018 | -0.529 | 1.915 | 4.787 | 5.443 | 0.055 | 0.062 | 0.004 | 8142 | 9631.000 | 1055.000 | 265.000 | 0.672 | 0.425 | 0.088 | 0.122 | -0.003 |
| wbtc_v3 | R4 | 0.146 | 0.018 | -0.529 | 1.915 | 4.787 | 5.323 | 0.055 | 0.061 | 0.004 | 8142 | 9729.000 | 1055.000 | 592.000 | 0.672 | 0.447 | 0.088 | 0.127 | -0.003 |
| cbbtc_v3 | R1 | 0.148 | 0.018 | -0.529 | 1.898 | 4.992 | 5.256 | 0.062 | 0.063 | 0.003 | 9653 | 9300.000 | 1087.000 | 190.000 | 0.984 | 0.408 | 0.058 | 0.121 | 2.41e-05 |
| cbbtc_v3 | R2 | 0.148 | 0.018 | -0.529 | 1.898 | 4.992 | 5.580 | 0.062 | 0.066 | 0.003 | 9653 | 8870.000 | 1087.000 | 1899.000 | 0.984 | 1.128 | 0.058 | 0.091 | 2.41e-05 |
| cbbtc_v3 | R3 | 0.148 | 0.018 | -0.529 | 1.898 | 4.992 | 5.222 | 0.062 | 0.062 | 0.003 | 9653 | 9223.000 | 1087.000 | 163.000 | 0.984 | 0.397 | 0.058 | 0.123 | 2.41e-05 |
| cbbtc_v3 | R4 | 0.148 | 0.018 | -0.529 | 1.898 | 4.992 | 5.160 | 0.062 | 0.061 | 0.003 | 9653 | 9339.000 | 1087.000 | 613.000 | 0.984 | 0.465 | 0.058 | 0.123 | 2.41e-05 |
| tbtc_v3 | R1 | 0.150 | 0.019 | -0.533 | 1.895 | 3.837 | 5.385 | 0.051 | 0.072 | 0.004 | 7979 | 7567.000 | 806.000 | 1425.000 | 0.585 | 1.361 | 0.095 | 0.106 | 0.000784 |
| tbtc_v3 | R2 | 0.150 | 0.019 | -0.533 | 1.895 | 3.837 | 4.523 | 0.051 | 0.060 | 0.004 | 7979 | 7906.000 | 806.000 | 442.000 | 0.585 | 0.488 | 0.095 | 0.118 | 0.000784 |
| tbtc_v3 | R3 | 0.150 | 0.019 | -0.533 | 1.895 | 3.837 | 5.440 | 0.051 | 0.072 | 0.004 | 7979 | 7727.000 | 806.000 | 1390.000 | 0.585 | 1.350 | 0.095 | 0.109 | 0.000784 |
| tbtc_v3 | R4 | 0.150 | 0.019 | -0.533 | 1.895 | 3.837 | 4.534 | 0.051 | 0.060 | 0.004 | 7979 | 8067.000 | 806.000 | 521.000 | 0.585 | 0.425 | 0.095 | 0.128 | 0.000784 |

btc_usd:

| pool | ps | rv | rv8 | x_net | VR_hold | chain_turnover | sim_turnover | chain_fee_income | sim_fee_proxy | chain_donations | chain_n_swaps | sim_n_trades | chain_n_moves | sim_n_moves | chain_abs_move | sim_abs_move | chain_mean_abs_dev | sim_mean_abs_dev | chain_z0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 0.257 | 0.032 | -0.919 | 3.280 | 18.101 | 19.654 | 0.185 | 0.197 | 0.042 | 32726 | 28259.000 | 8183.000 | 3669.000 | 3.360 | 1.924 | 0.080 | 0.173 | 0.002 |
| cbbtc_v21 | L | 0.257 | 0.032 | -0.919 | 3.282 | 18.038 | 19.926 | 0.184 | 0.199 | 0.042 | 39790 | 28478.000 | 9894.000 | 3794.000 | 3.711 | 2.000 | 0.078 | 0.173 | 0.002 |
| tbtc_v21 | L | 0.257 | 0.032 | -0.919 | 3.281 | 18.959 | 19.870 | 0.192 | 0.199 | 0.042 | 39872 | 28457.000 | 8300.000 | 3842.000 | 3.471 | 1.992 | 0.075 | 0.173 | 0.002 |
| wbtc_v3 | R1 | 0.105 | 0.013 | -0.536 | 2.749 | 4.787 | 6.216 | 0.055 | 0.071 | 0.004 | 8142 | 9817.000 | 1055.000 | 1303.000 | 0.672 | 1.180 | 0.089 | 0.109 | -0.000167 |
| wbtc_v3 | R2 | 0.105 | 0.013 | -0.536 | 2.749 | 4.787 | 5.617 | 0.055 | 0.064 | 0.004 | 8142 | 9578.000 | 1055.000 | 1407.000 | 0.672 | 0.923 | 0.089 | 0.093 | -0.000167 |
| wbtc_v3 | R3 | 0.105 | 0.013 | -0.536 | 2.749 | 4.787 | 6.304 | 0.055 | 0.072 | 0.004 | 8142 | 9718.000 | 1055.000 | 1625.000 | 0.672 | 1.452 | 0.089 | 0.111 | -0.000167 |
| wbtc_v3 | R4 | 0.105 | 0.013 | -0.536 | 2.749 | 4.787 | 5.216 | 0.055 | 0.060 | 0.004 | 8142 | 9914.000 | 1055.000 | 407.000 | 0.672 | 0.359 | 0.089 | 0.128 | -0.000167 |
| cbbtc_v3 | R1 | 0.105 | 0.013 | -0.536 | 2.750 | 4.992 | 6.086 | 0.062 | 0.073 | 0.003 | 9653 | 9303.000 | 1087.000 | 1800.000 | 0.984 | 1.546 | 0.058 | 0.109 | -0.000111 |
| cbbtc_v3 | R2 | 0.105 | 0.013 | -0.536 | 2.750 | 4.992 | 5.392 | 0.062 | 0.064 | 0.003 | 9653 | 9240.000 | 1087.000 | 1518.000 | 0.984 | 0.943 | 0.058 | 0.093 | -0.000111 |
| cbbtc_v3 | R3 | 0.105 | 0.013 | -0.536 | 2.750 | 4.992 | 6.175 | 0.062 | 0.074 | 0.003 | 9653 | 9461.000 | 1087.000 | 1795.000 | 0.984 | 1.543 | 0.058 | 0.110 | -0.000111 |
| cbbtc_v3 | R4 | 0.105 | 0.013 | -0.536 | 2.750 | 4.992 | 5.087 | 0.062 | 0.061 | 0.003 | 9653 | 9556.000 | 1087.000 | 541.000 | 0.984 | 0.420 | 0.058 | 0.123 | -0.000111 |
| tbtc_v3 | R1 | 0.105 | 0.013 | -0.537 | 2.754 | 3.837 | 5.298 | 0.051 | 0.071 | 0.004 | 7979 | 7781.000 | 806.000 | 1574.000 | 0.585 | 1.412 | 0.095 | 0.106 | 0.000302 |
| tbtc_v3 | R2 | 0.105 | 0.013 | -0.537 | 2.754 | 3.837 | 4.829 | 0.051 | 0.064 | 0.004 | 7979 | 8214.000 | 806.000 | 265.000 | 0.585 | 0.445 | 0.095 | 0.117 | 0.000302 |
| tbtc_v3 | R3 | 0.105 | 0.013 | -0.537 | 2.754 | 3.837 | 5.375 | 0.051 | 0.072 | 0.004 | 7979 | 7902.000 | 806.000 | 1582.000 | 0.585 | 1.419 | 0.095 | 0.109 | 0.000302 |
| tbtc_v3 | R4 | 0.105 | 0.013 | -0.537 | 2.754 | 3.837 | 4.508 | 0.051 | 0.060 | 0.004 | 7979 | 8267.000 | 806.000 | 227.000 | 0.585 | 0.317 | 0.095 | 0.127 | 0.000302 |

Reference estimates: `RV8` is RV/8 of the window as a log fraction; `kappa_*` is the share of RV/8 that a fee recovers on a random walk (a share, not units); `c_kappa_*` is the mean depth over the window times kappa, that is the multiple of RV/8 a concentrated pool would earn on a random walk; the columns `M2_*_u` and `M1_*_u` (gross fee-counter growth and virtual price growth, units of RV/8) are beside them for comparison:

wrapper:

| pool | ps | RV8 | kappa_chain | kappa_sim | c_kappa_chain | c_kappa_sim | M2_chain_u | M2_sim_u | M1_chain_u | M1_sim_u |
|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 0.039 | 0.978 | 0.978 | 6.941 | 4.679 | 4.850 | 3.232 | 2.791 | 1.794 |
| cbbtc_v21 | L | 0.039 | 0.978 | 0.978 | 7.081 | 4.676 | 4.738 | 3.232 | 2.746 | 1.795 |
| tbtc_v21 | L | 0.040 | 0.978 | 0.978 | 7.004 | 4.676 | 5.228 | 3.199 | 2.824 | 1.779 |
| wbtc_v3 | R1 | 0.018 | 0.980 | 0.980 | 4.600 | 4.131 | 3.306 | 2.729 | 1.187 | 0.838 |
| wbtc_v3 | R2 | 0.018 | 0.980 | 0.980 | 4.600 | 4.695 | 3.306 | 2.747 | 1.187 | 1.055 |
| wbtc_v3 | R3 | 0.018 | 0.980 | 0.980 | 4.600 | 4.070 | 3.306 | 2.674 | 1.187 | 0.886 |
| wbtc_v3 | R4 | 0.018 | 0.980 | 0.980 | 4.600 | 4.024 | 3.306 | 2.515 | 1.187 | 1.258 |
| cbbtc_v3 | R1 | 0.018 | 0.981 | 0.981 | 5.155 | 4.106 | 3.593 | 2.673 | 1.225 | 0.830 |
| cbbtc_v3 | R2 | 0.018 | 0.981 | 0.981 | 5.155 | 4.635 | 3.593 | 2.691 | 1.225 | 1.009 |
| cbbtc_v3 | R3 | 0.018 | 0.981 | 0.981 | 5.155 | 4.057 | 3.593 | 2.660 | 1.225 | 0.885 |
| cbbtc_v3 | R4 | 0.018 | 0.981 | 0.981 | 5.155 | 4.087 | 3.593 | 2.524 | 1.225 | 1.196 |
| tbtc_v3 | R1 | 0.019 | 0.983 | 0.983 | 4.512 | 4.339 | 2.910 | 3.225 | 1.046 | 0.995 |
| tbtc_v3 | R2 | 0.019 | 0.983 | 0.983 | 4.512 | 4.181 | 2.910 | 2.432 | 1.046 | 0.940 |
| tbtc_v3 | R3 | 0.019 | 0.983 | 0.983 | 4.512 | 4.297 | 2.910 | 3.263 | 1.046 | 1.022 |
| tbtc_v3 | R4 | 0.019 | 0.983 | 0.983 | 4.512 | 4.021 | 2.910 | 2.430 | 1.046 | 1.217 |

btc_usd:

| pool | ps | RV8 | kappa_chain | kappa_sim | c_kappa_chain | c_kappa_sim | M2_chain_u | M2_sim_u | M1_chain_u | M1_sim_u |
|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | 0.032 | 0.980 | 0.980 | 6.958 | 4.656 | 5.923 | 3.964 | 3.408 | 2.205 |
| cbbtc_v21 | L | 0.032 | 0.980 | 0.980 | 7.088 | 4.642 | 5.813 | 4.014 | 3.369 | 2.232 |
| tbtc_v21 | L | 0.032 | 0.980 | 0.980 | 7.023 | 4.642 | 6.475 | 4.002 | 3.498 | 2.225 |
| wbtc_v3 | R1 | 0.013 | 0.983 | 0.983 | 4.604 | 4.293 | 4.626 | 4.516 | 1.661 | 1.413 |
| wbtc_v3 | R2 | 0.013 | 0.983 | 0.983 | 4.604 | 4.620 | 4.626 | 3.688 | 1.661 | 1.352 |
| wbtc_v3 | R3 | 0.013 | 0.983 | 0.983 | 4.604 | 4.261 | 4.626 | 4.659 | 1.661 | 1.465 |
| wbtc_v3 | R4 | 0.013 | 0.983 | 0.983 | 4.604 | 4.029 | 4.626 | 3.444 | 1.661 | 1.729 |
| cbbtc_v3 | R1 | 0.013 | 0.984 | 0.984 | 5.161 | 4.308 | 5.078 | 4.681 | 1.731 | 1.452 |
| cbbtc_v3 | R2 | 0.013 | 0.984 | 0.984 | 5.161 | 4.622 | 5.078 | 3.675 | 1.731 | 1.433 |
| cbbtc_v3 | R3 | 0.013 | 0.984 | 0.984 | 5.161 | 4.281 | 5.078 | 4.747 | 1.731 | 1.461 |
| cbbtc_v3 | R4 | 0.013 | 0.984 | 0.984 | 5.161 | 4.118 | 5.078 | 3.489 | 1.731 | 1.672 |
| tbtc_v3 | R1 | 0.013 | 0.986 | 0.986 | 4.522 | 4.360 | 4.172 | 4.552 | 1.500 | 1.414 |
| tbtc_v3 | R2 | 0.013 | 0.986 | 0.986 | 4.522 | 4.178 | 4.172 | 3.893 | 1.500 | 1.453 |
| tbtc_v3 | R3 | 0.013 | 0.986 | 0.986 | 4.522 | 4.315 | 4.172 | 4.620 | 1.500 | 1.423 |
| tbtc_v3 | R4 | 0.013 | 0.986 | 0.986 | 4.522 | 4.056 | 4.172 | 3.467 | 1.500 | 1.748 |

## W-life: constant-product reference (c = 1, same realized fee)

A constant-product pool (no concentration) at the same realised fee, for parameter sets L and R1, one row per measure (`measure` is lnM1 to lnM5_best, that is M1 to M5 with the best rebalancing rule). All values are in units of RV/8; `cp_P0_below` is the number of P1 seeds below P0, out of 64; `cp_P0_minus_P1` is real path minus the mean of the random-sign paths. `chain_u` is the chain value for comparison.

wrapper:

| pool | ps | measure | chain_u | cp_P0_u | cp_P1_mean_u | cp_P1_sd_u | cp_P0_below | cp_P0_minus_P1 | cp_P2_mean_u |
|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | lnM1 | 2.79 | 0.77 | 0.93 | 0.02 | 0/64 | -0.16 | 0.94 |
| cbbtc_v21 | L | lnM1 | 2.75 | 0.77 | 0.92 | 0.02 | 0/64 | -0.15 | 0.94 |
| tbtc_v21 | L | lnM1 | 2.82 | 0.76 | 0.92 | 0.02 | 0/64 | -0.17 | 0.94 |
| wbtc_v3 | R1 | lnM1 | 1.19 | 0.72 | 0.93 | 0.03 | 0/64 | -0.21 | 0.93 |
| cbbtc_v3 | R1 | lnM1 | 1.23 | 0.72 | 0.92 | 0.04 | 0/64 | -0.21 | 0.95 |
| tbtc_v3 | R1 | lnM1 | 1.05 | 0.71 | 0.93 | 0.04 | 0/64 | -0.22 | 0.94 |
| wbtc_v21 | L | lnM2 | 4.85 | 0.77 | 0.93 | 0.02 | 0/64 | -0.16 | 0.94 |
| cbbtc_v21 | L | lnM2 | 4.74 | 0.77 | 0.92 | 0.02 | 0/64 | -0.15 | 0.94 |
| tbtc_v21 | L | lnM2 | 5.23 | 0.76 | 0.92 | 0.02 | 0/64 | -0.17 | 0.94 |
| wbtc_v3 | R1 | lnM2 | 3.31 | 0.72 | 0.93 | 0.03 | 0/64 | -0.21 | 0.93 |
| cbbtc_v3 | R1 | lnM2 | 3.59 | 0.72 | 0.92 | 0.04 | 0/64 | -0.21 | 0.95 |
| tbtc_v3 | R1 | lnM2 | 2.91 | 0.71 | 0.93 | 0.04 | 0/64 | -0.22 | 0.94 |
| wbtc_v21 | L | lnM3 | -0.46 | 0.77 | 0.93 | 0.02 | 0/64 | -0.16 | 0.94 |
| cbbtc_v21 | L | lnM3 | -0.61 | 0.77 | 0.92 | 0.02 | 0/64 | -0.15 | 0.94 |
| tbtc_v21 | L | lnM3 | 1.76 | 0.76 | 0.92 | 0.02 | 0/64 | -0.17 | 0.94 |
| wbtc_v3 | R1 | lnM3 | -1.96 | 0.72 | 0.93 | 0.03 | 0/64 | -0.21 | 0.93 |
| cbbtc_v3 | R1 | lnM3 | -3.49 | 0.72 | 0.92 | 0.04 | 0/64 | -0.21 | 0.95 |
| tbtc_v3 | R1 | lnM3 | -2.23 | 0.71 | 0.93 | 0.04 | 0/64 | -0.21 | 0.95 |
| wbtc_v21 | L | lnM4 | -3.04 | -1.80 | -0.46 | 1.67 | 14/64 | -1.35 | -1.64 |
| cbbtc_v21 | L | lnM4 | -3.16 | -1.78 | -0.26 | 1.69 | 7/64 | -1.52 | -1.61 |
| tbtc_v21 | L | lnM4 | -0.76 | -1.77 | -0.15 | 1.66 | 5/64 | -1.62 | -1.59 |
| wbtc_v3 | R1 | lnM4 | -3.86 | -1.18 | -0.25 | 1.71 | 12/64 | -0.93 | -0.96 |
| cbbtc_v3 | R1 | lnM4 | -5.37 | -1.16 | -0.16 | 1.33 | 11/64 | -1.00 | -0.93 |
| tbtc_v3 | R1 | lnM4 | -4.11 | -1.16 | 0.19 | 1.12 | 4/64 | -1.35 | -0.93 |
| wbtc_v21 | L | lnM5_best | -1.65 | -0.42 | -0.39 | 0.29 | 26/64 | -0.03 | -0.47 |
| cbbtc_v21 | L | lnM5_best | -1.79 | -0.41 | -0.44 | 0.42 | 26/64 | 0.04 | -0.47 |
| tbtc_v21 | L | lnM5_best | 0.59 | -0.41 | -0.51 | 0.45 | 28/64 | 0.09 | -0.46 |
| wbtc_v3 | R1 | lnM5_best | -3.75 | -1.07 | -0.60 | 0.55 | 11/64 | -0.47 | -0.70 |
| cbbtc_v3 | R1 | lnM5_best | -5.27 | -1.05 | -0.53 | 0.50 | 10/64 | -0.53 | -0.52 |
| tbtc_v3 | R1 | lnM5_best | -3.99 | -1.04 | -0.52 | 0.52 | 8/64 | -0.52 | -0.59 |

btc_usd:

| pool | ps | measure | chain_u | cp_P0_u | cp_P1_mean_u | cp_P1_sd_u | cp_P0_below | cp_P0_minus_P1 | cp_P2_mean_u |
|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | lnM1 | 3.41 | 0.97 | 0.94 | 0.02 | 61/64 | 0.03 | 0.95 |
| cbbtc_v21 | L | lnM1 | 3.37 | 0.97 | 0.94 | 0.02 | 58/64 | 0.03 | 0.96 |
| tbtc_v21 | L | lnM1 | 3.50 | 0.97 | 0.94 | 0.02 | 56/64 | 0.03 | 0.95 |
| wbtc_v3 | R1 | lnM1 | 1.66 | 1.01 | 0.95 | 0.04 | 61/64 | 0.06 | 0.97 |
| cbbtc_v3 | R1 | lnM1 | 1.73 | 1.01 | 0.96 | 0.04 | 58/64 | 0.06 | 0.97 |
| tbtc_v3 | R1 | lnM1 | 1.50 | 1.01 | 0.96 | 0.05 | 54/64 | 0.05 | 0.98 |
| wbtc_v21 | L | lnM2 | 5.92 | 0.97 | 0.94 | 0.02 | 61/64 | 0.03 | 0.95 |
| cbbtc_v21 | L | lnM2 | 5.81 | 0.97 | 0.94 | 0.02 | 58/64 | 0.03 | 0.96 |
| tbtc_v21 | L | lnM2 | 6.48 | 0.97 | 0.94 | 0.02 | 56/64 | 0.03 | 0.95 |
| wbtc_v3 | R1 | lnM2 | 4.63 | 1.01 | 0.95 | 0.04 | 61/64 | 0.06 | 0.97 |
| cbbtc_v3 | R1 | lnM2 | 5.08 | 1.01 | 0.96 | 0.04 | 58/64 | 0.06 | 0.97 |
| tbtc_v3 | R1 | lnM2 | 4.17 | 1.01 | 0.96 | 0.05 | 54/64 | 0.05 | 0.98 |
| wbtc_v21 | L | lnM3 | -0.61 | 0.97 | 0.94 | 0.02 | 61/64 | 0.03 | 0.95 |
| cbbtc_v21 | L | lnM3 | -0.82 | 0.97 | 0.94 | 0.02 | 58/64 | 0.03 | 0.96 |
| tbtc_v21 | L | lnM3 | 2.15 | 0.97 | 0.94 | 0.02 | 56/64 | 0.03 | 0.96 |
| wbtc_v3 | R1 | lnM3 | -2.82 | 1.01 | 0.95 | 0.04 | 61/64 | 0.06 | 0.97 |
| cbbtc_v3 | R1 | lnM3 | -5.07 | 1.01 | 0.96 | 0.04 | 58/64 | 0.06 | 0.97 |
| tbtc_v3 | R1 | lnM3 | -3.28 | 1.01 | 0.96 | 0.05 | 54/64 | 0.05 | 0.98 |
| wbtc_v21 | L | lnM4 | -3.78 | -2.20 | -0.13 | 1.54 | 4/64 | -2.07 | -2.22 |
| cbbtc_v21 | L | lnM4 | -3.99 | -2.20 | -0.28 | 1.48 | 8/64 | -1.93 | -2.21 |
| tbtc_v21 | L | lnM4 | -1.02 | -2.20 | 0.01 | 1.26 | 6/64 | -2.21 | -2.22 |
| wbtc_v3 | R1 | lnM4 | -5.54 | -1.71 | 0.20 | 0.86 | 3/64 | -1.90 | -1.74 |
| cbbtc_v3 | R1 | lnM4 | -7.79 | -1.71 | -0.45 | 1.76 | 13/64 | -1.26 | -1.75 |
| tbtc_v3 | R1 | lnM4 | -6.00 | -1.71 | -0.09 | 1.29 | 7/64 | -1.62 | -1.74 |
| wbtc_v21 | L | lnM5_best | -2.06 | -0.48 | -0.40 | 0.34 | 21/64 | -0.08 | -0.56 |
| cbbtc_v21 | L | lnM5_best | -2.28 | -0.49 | -0.54 | 0.42 | 27/64 | 0.05 | -0.56 |
| tbtc_v21 | L | lnM5_best | 0.69 | -0.49 | -0.34 | 0.29 | 17/64 | -0.15 | -0.67 |
| wbtc_v3 | R1 | lnM5_best | -5.37 | -1.53 | -0.42 | 0.38 | 1/64 | -1.11 | -0.84 |
| cbbtc_v3 | R1 | lnM5_best | -7.62 | -1.53 | -0.69 | 0.53 | 4/64 | -0.84 | -0.87 |
| tbtc_v3 | R1 | lnM5_best | -5.81 | -1.52 | -0.68 | 0.61 | 4/64 | -0.84 | -0.83 |

## W-life: P3 and P4 block-length profiles (mean over 16 seeds of arm minus P0, units; A, realized fee; ps L or R3)

Columns 5m, 1h, 1d and 7d are the block length L. P3 is the block shuffle and P4 the block sign flip. Each cell is the mean over 16 seeds of (altered path minus the real path P0), in units of RV/8, for the pool's own curve at its realised fee (parameter set L, or R3 for the May 2026 pools); positive means the altered path ends above the real one. These profiles do not measure mean reversion (README.md section 4).

M3, wrapper:

| pool | arm | 5m | 1h | 1d | 7d |
|---|---|---|---|---|---|
| cbbtc_v21 | P3 | -1.58 | -1.59 | -1.48 | -2.20 |
| cbbtc_v21 | P4 | 1.79 | 1.94 | 2.49 | 1.39 |
| cbbtc_v3 | P3 | 2.65 | 2.29 | 2.00 | 1.79 |
| cbbtc_v3 | P4 | 2.51 | 3.00 | 3.04 | 1.70 |
| tbtc_v21 | P3 | -1.97 | -1.71 | -1.48 | -2.14 |
| tbtc_v21 | P4 | 1.52 | 1.71 | 2.34 | 1.36 |
| tbtc_v3 | P3 | -0.35 | -0.56 | -1.00 | -1.30 |
| tbtc_v3 | P4 | 0.15 | -0.64 | 0.10 | -1.05 |
| wbtc_v21 | P3 | -1.94 | -1.95 | -1.09 | -2.11 |
| wbtc_v21 | P4 | 1.27 | 1.46 | 2.54 | 1.35 |
| wbtc_v3 | P3 | 2.84 | 2.18 | 2.23 | 1.95 |
| wbtc_v3 | P4 | 3.19 | 2.40 | 3.25 | 1.92 |

M4, wrapper:

| pool | arm | 5m | 1h | 1d | 7d |
|---|---|---|---|---|---|
| cbbtc_v21 | P3 | -1.58 | -1.59 | -1.48 | -2.20 |
| cbbtc_v21 | P4 | 3.42 | 3.45 | 4.27 | 3.06 |
| cbbtc_v3 | P3 | 2.65 | 2.29 | 2.00 | 1.79 |
| cbbtc_v3 | P4 | 3.67 | 4.10 | 4.44 | 2.23 |
| tbtc_v21 | P3 | -1.97 | -1.71 | -1.48 | -2.14 |
| tbtc_v21 | P4 | 2.95 | 3.28 | 4.09 | 3.03 |
| tbtc_v3 | P3 | -0.35 | -0.56 | -1.00 | -1.30 |
| tbtc_v3 | P4 | 1.66 | 0.49 | 1.50 | -0.49 |
| wbtc_v21 | P3 | -1.94 | -1.95 | -1.09 | -2.11 |
| wbtc_v21 | P4 | 2.50 | 2.94 | 4.31 | 3.04 |
| wbtc_v3 | P3 | 2.84 | 2.18 | 2.23 | 1.95 |
| wbtc_v3 | P4 | 4.56 | 3.41 | 4.66 | 2.45 |

M3, btc_usd:

| pool | arm | 5m | 1h | 1d | 7d |
|---|---|---|---|---|---|
| cbbtc_v21 | P3 | -2.12 | -1.59 | -1.95 | -2.47 |
| cbbtc_v21 | P4 | 2.91 | 2.44 | 2.89 | 1.37 |
| cbbtc_v3 | P3 | -1.93 | -1.82 | -1.60 | -2.14 |
| cbbtc_v3 | P4 | -1.21 | -0.51 | -0.70 | -2.06 |
| tbtc_v21 | P3 | -1.87 | -2.04 | -1.99 | -2.40 |
| tbtc_v21 | P4 | 2.26 | 2.35 | 2.92 | 1.76 |
| tbtc_v3 | P3 | -0.90 | -0.70 | -2.00 | -1.75 |
| tbtc_v3 | P4 | -0.08 | -1.21 | -0.52 | -2.44 |
| wbtc_v21 | P3 | -2.80 | -2.17 | -1.79 | -2.58 |
| wbtc_v21 | P4 | 2.25 | 2.16 | 2.93 | 1.51 |
| wbtc_v3 | P3 | -0.83 | -0.77 | -1.74 | -2.26 |
| wbtc_v3 | P4 | -0.75 | -0.59 | -0.68 | -2.36 |

M4, btc_usd:

| pool | arm | 5m | 1h | 1d | 7d |
|---|---|---|---|---|---|
| cbbtc_v21 | P3 | -2.12 | -1.59 | -1.95 | -2.47 |
| cbbtc_v21 | P4 | 4.74 | 4.38 | 5.06 | 3.44 |
| cbbtc_v3 | P3 | -1.93 | -1.82 | -1.60 | -2.14 |
| cbbtc_v3 | P4 | 0.53 | 1.14 | 1.32 | -1.27 |
| tbtc_v21 | P3 | -1.87 | -2.04 | -1.99 | -2.40 |
| tbtc_v21 | P4 | 4.29 | 4.31 | 5.09 | 3.83 |
| tbtc_v3 | P3 | -0.90 | -0.70 | -2.00 | -1.75 |
| tbtc_v3 | P4 | 2.17 | 0.48 | 1.51 | -1.64 |
| wbtc_v21 | P3 | -2.80 | -2.17 | -1.79 | -2.58 |
| wbtc_v21 | P4 | 3.91 | 4.05 | 5.07 | 3.58 |
| wbtc_v3 | P3 | -0.83 | -0.77 | -1.74 | -2.26 |
| wbtc_v3 | P4 | 1.16 | 0.89 | 1.36 | -1.57 |

Seed sd of (arm - P0), M3 wrapper:

| pool | arm | 5m | 1h | 1d | 7d |
|---|---|---|---|---|---|
| cbbtc_v21 | P3 | 2.50 | 2.19 | 1.72 | 1.60 |
| cbbtc_v21 | P4 | 2.11 | 4.01 | 2.83 | 2.34 |
| cbbtc_v3 | P3 | 1.22 | 1.64 | 1.69 | 1.58 |
| cbbtc_v3 | P4 | 0.93 | 1.08 | 0.50 | 2.93 |
| tbtc_v21 | P3 | 2.15 | 2.14 | 1.71 | 1.71 |
| tbtc_v21 | P4 | 3.10 | 3.93 | 2.76 | 2.34 |
| tbtc_v3 | P3 | 1.39 | 1.29 | 1.62 | 1.67 |
| tbtc_v3 | P4 | 0.44 | 1.89 | 0.09 | 2.71 |
| wbtc_v21 | P3 | 1.78 | 2.22 | 2.24 | 1.82 |
| wbtc_v21 | P4 | 2.84 | 3.79 | 2.77 | 2.45 |
| wbtc_v3 | P3 | 1.75 | 1.63 | 1.71 | 1.73 |
| wbtc_v3 | P4 | 0.92 | 2.02 | 0.52 | 2.95 |

All measures, parameter sets, L = 5 m/1 h/1 d/7 d: `tables/sim_block_profiles.csv.gz`.

## W-life: donation arm (boost_rate = realized donation rate; separate from the base rows)

Excess = (with donations) - (without), same path, in units of RV/8 (`boost_rate` is the donation rate used, annual log growth of pool value; `P0_excess_u` is on the real path, `P1mean_excess_u` is the mean over the P1 paths; measures M1, M3, M4); legacy rate about 3.5 %/yr, May26 0.7 %/yr over the life (`windows.csv`). In the May26 rows the P0 excess is large and of either sign while the P1 mean excess is small: the P0 path is sensitive to the extra boost. **Later finding (README.md section 3.2):** this arm already shows that donations are not additive: a small donation changes the re-peg budget and through it the later trades. README.md's simulator therefore uses the real donations of each UTC day (the `dondaily` configuration of `runs/sched_README.md`), and its row without donations is the `b0` configuration.

| pool | paramset | driver | measure | boost_rate | P0_u_base | P0_u_don | P1_mean_u_base | P1_mean_u_don | P0_excess_u | P1mean_excess_u |
|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | L | btc_usd | lnM1 | 0.035 | 2.205 | 3.098 | 2.737 | 3.059 | 0.893 | 0.322 |
| wbtc_v21 | L | btc_usd | lnM3 | 0.035 | -1.972 | -0.149 | 0.363 | 1.441 | 1.823 | 1.077 |
| wbtc_v21 | L | btc_usd | lnM4 | 0.035 | -5.143 | -3.320 | -0.702 | 0.376 | 1.823 | 1.077 |
| wbtc_v21 | L | wrapper | lnM1 | 0.035 | 1.794 | 2.412 | 2.554 | 2.921 | 0.617 | 0.366 |
| wbtc_v21 | L | wrapper | lnM3 | 0.035 | -1.531 | -0.000812 | 0.069 | 0.845 | 1.530 | 0.776 |
| wbtc_v21 | L | wrapper | lnM4 | 0.035 | -4.105 | -2.574 | -1.314 | -0.538 | 1.530 | 0.776 |
| cbbtc_v21 | L | btc_usd | lnM1 | 0.035 | 2.232 | 3.133 | 2.582 | 3.166 | 0.901 | 0.584 |
| cbbtc_v21 | L | btc_usd | lnM3 | 0.035 | -1.937 | -0.114 | -0.148 | 1.603 | 1.824 | 1.751 |
| cbbtc_v21 | L | btc_usd | lnM4 | 0.035 | -5.110 | -3.286 | -1.368 | 0.383 | 1.824 | 1.751 |
| cbbtc_v21 | L | wrapper | lnM1 | 0.035 | 1.795 | 2.425 | 2.441 | 2.891 | 0.630 | 0.450 |
| cbbtc_v21 | L | wrapper | lnM3 | 0.035 | -1.500 | 0.061 | 0.051 | 1.015 | 1.561 | 0.964 |
| cbbtc_v21 | L | wrapper | lnM4 | 0.035 | -4.047 | -2.486 | -1.129 | -0.165 | 1.561 | 0.964 |
| tbtc_v21 | L | btc_usd | lnM1 | 0.035 | 2.225 | 3.128 | 2.726 | 3.143 | 0.903 | 0.417 |
| tbtc_v21 | L | btc_usd | lnM3 | 0.035 | -1.952 | -0.119 | 0.537 | 1.749 | 1.833 | 1.212 |
| tbtc_v21 | L | btc_usd | lnM4 | 0.035 | -5.123 | -3.290 | -0.396 | 0.816 | 1.833 | 1.212 |
| tbtc_v21 | L | wrapper | lnM1 | 0.035 | 1.779 | 2.393 | 2.488 | 2.937 | 0.615 | 0.449 |
| tbtc_v21 | L | wrapper | lnM3 | 0.035 | -1.495 | -0.316 | 0.197 | 1.240 | 1.179 | 1.043 |
| tbtc_v21 | L | wrapper | lnM4 | 0.035 | -4.021 | -2.842 | -0.876 | 0.167 | 1.179 | 1.043 |
| wbtc_v3 | R1 | btc_usd | lnM1 | 0.007 | 1.413 | 1.309 | 1.394 | 1.382 | -0.104 | -0.012 |
| wbtc_v3 | R1 | btc_usd | lnM3 | 0.007 | 0.302 | -5.229 | 1.028 | 1.251 | -5.531 | 0.223 |
| wbtc_v3 | R1 | btc_usd | lnM4 | 0.007 | -2.414 | -7.946 | 0.272 | 0.496 | -5.531 | 0.223 |
| wbtc_v3 | R1 | wrapper | lnM1 | 0.007 | 0.838 | 1.168 | 1.420 | 1.432 | 0.330 | 0.011 |
| wbtc_v3 | R1 | wrapper | lnM3 | 0.007 | -2.005 | 1.065 | 0.806 | 0.799 | 3.071 | -0.006 |
| wbtc_v3 | R1 | wrapper | lnM4 | 0.007 | -3.898 | -0.828 | -0.368 | -0.374 | 3.071 | -0.006 |
| wbtc_v3 | R2 | btc_usd | lnM1 | 0.007 | 1.352 | 1.494 | 1.700 | 1.646 | 0.142 | -0.054 |
| wbtc_v3 | R2 | btc_usd | lnM3 | 0.007 | -5.638 | -3.007 | 1.217 | 1.378 | 2.631 | 0.161 |
| wbtc_v3 | R2 | btc_usd | lnM4 | 0.007 | -8.354 | -5.724 | 0.461 | 0.622 | 2.631 | 0.161 |
| wbtc_v3 | R2 | wrapper | lnM1 | 0.007 | 1.055 | 1.300 | 1.637 | 1.652 | 0.245 | 0.015 |
| wbtc_v3 | R2 | wrapper | lnM3 | 0.007 | -3.954 | 1.082 | 0.502 | 0.850 | 5.036 | 0.348 |
| wbtc_v3 | R2 | wrapper | lnM4 | 0.007 | -5.847 | -0.811 | -0.671 | -0.323 | 5.036 | 0.348 |
| wbtc_v3 | R3 | btc_usd | lnM1 | 0.007 | 1.465 | 1.318 | 1.391 | 1.380 | -0.148 | -0.011 |
| wbtc_v3 | R3 | btc_usd | lnM3 | 0.007 | 1.289 | -5.338 | 1.017 | 1.247 | -6.627 | 0.230 |
| wbtc_v3 | R3 | btc_usd | lnM4 | 0.007 | -1.427 | -8.055 | 0.261 | 0.491 | -6.627 | 0.230 |
| wbtc_v3 | R3 | wrapper | lnM1 | 0.007 | 0.886 | 1.163 | 1.433 | 1.432 | 0.277 | -0.000678 |
| wbtc_v3 | R3 | wrapper | lnM3 | 0.007 | -2.445 | 1.065 | 0.879 | 0.808 | 3.510 | -0.071 |
| wbtc_v3 | R3 | wrapper | lnM4 | 0.007 | -4.338 | -0.828 | -0.294 | -0.365 | 3.510 | -0.071 |
| wbtc_v3 | R4 | btc_usd | lnM1 | 0.007 | 1.729 | 2.082 | 2.283 | 2.280 | 0.353 | -0.003 |
| wbtc_v3 | R4 | btc_usd | lnM3 | 0.007 | -5.628 | -0.815 | 1.298 | 1.519 | 4.813 | 0.221 |
| wbtc_v3 | R4 | btc_usd | lnM4 | 0.007 | -8.345 | -3.532 | 0.543 | 0.764 | 4.813 | 0.221 |
| wbtc_v3 | R4 | wrapper | lnM1 | 0.007 | 1.258 | 1.552 | 2.132 | 2.108 | 0.294 | -0.024 |
| wbtc_v3 | R4 | wrapper | lnM3 | 0.007 | -3.893 | 0.150 | 0.254 | 0.404 | 4.043 | 0.150 |
| wbtc_v3 | R4 | wrapper | lnM4 | 0.007 | -5.786 | -1.743 | -0.919 | -0.769 | 4.043 | 0.150 |
| cbbtc_v3 | R1 | btc_usd | lnM1 | 0.007 | 1.452 | 1.237 | 1.323 | 1.340 | -0.214 | 0.018 |
| cbbtc_v3 | R1 | btc_usd | lnM3 | 0.007 | 1.347 | -5.451 | 0.602 | 0.847 | -6.798 | 0.245 |
| cbbtc_v3 | R1 | btc_usd | lnM4 | 0.007 | -1.370 | -8.168 | -0.800 | -0.555 | -6.798 | 0.245 |
| cbbtc_v3 | R1 | wrapper | lnM1 | 0.007 | 0.830 | 1.178 | 1.378 | 1.378 | 0.348 | 5.53e-05 |
| cbbtc_v3 | R1 | wrapper | lnM3 | 0.007 | -2.254 | 1.101 | 0.473 | 0.628 | 3.355 | 0.155 |
| cbbtc_v3 | R1 | wrapper | lnM4 | 0.007 | -4.130 | -0.775 | -0.615 | -0.460 | 3.355 | 0.155 |
| cbbtc_v3 | R2 | btc_usd | lnM1 | 0.007 | 1.433 | 1.768 | 1.566 | 1.551 | 0.335 | -0.015 |
| cbbtc_v3 | R2 | btc_usd | lnM3 | 0.007 | -5.699 | 0.405 | 0.449 | 0.832 | 6.104 | 0.383 |
| cbbtc_v3 | R2 | btc_usd | lnM4 | 0.007 | -8.416 | -2.312 | -0.953 | -0.570 | 6.104 | 0.383 |
| cbbtc_v3 | R2 | wrapper | lnM1 | 0.007 | 1.009 | 1.388 | 1.585 | 1.637 | 0.379 | 0.052 |
| cbbtc_v3 | R2 | wrapper | lnM3 | 0.007 | -3.929 | 1.230 | 0.268 | 0.658 | 5.159 | 0.390 |
| cbbtc_v3 | R2 | wrapper | lnM4 | 0.007 | -5.805 | -0.646 | -0.819 | -0.429 | 5.159 | 0.390 |
| cbbtc_v3 | R3 | btc_usd | lnM1 | 0.007 | 1.461 | 1.199 | 1.327 | 1.340 | -0.262 | 0.013 |
| cbbtc_v3 | R3 | btc_usd | lnM3 | 0.007 | 1.324 | -5.286 | 0.592 | 0.859 | -6.611 | 0.267 |
| cbbtc_v3 | R3 | btc_usd | lnM4 | 0.007 | -1.393 | -8.004 | -0.810 | -0.543 | -6.611 | 0.267 |
| cbbtc_v3 | R3 | wrapper | lnM1 | 0.007 | 0.885 | 1.177 | 1.380 | 1.378 | 0.291 | -0.002 |
| cbbtc_v3 | R3 | wrapper | lnM3 | 0.007 | -2.192 | 1.083 | 0.475 | 0.621 | 3.275 | 0.146 |
| cbbtc_v3 | R3 | wrapper | lnM4 | 0.007 | -4.068 | -0.793 | -0.612 | -0.466 | 3.275 | 0.146 |
| cbbtc_v3 | R4 | btc_usd | lnM1 | 0.007 | 1.672 | 1.794 | 1.934 | 1.892 | 0.122 | -0.042 |
| cbbtc_v3 | R4 | btc_usd | lnM3 | 0.007 | -5.697 | -2.826 | 0.094 | 0.458 | 2.871 | 0.364 |
| cbbtc_v3 | R4 | btc_usd | lnM4 | 0.007 | -8.414 | -5.543 | -1.308 | -0.944 | 2.871 | 0.364 |
| cbbtc_v3 | R4 | wrapper | lnM1 | 0.007 | 1.196 | 1.440 | 1.960 | 1.956 | 0.243 | -0.003 |
| cbbtc_v3 | R4 | wrapper | lnM3 | 0.007 | -3.643 | 0.116 | 0.266 | 0.424 | 3.759 | 0.158 |
| cbbtc_v3 | R4 | wrapper | lnM4 | 0.007 | -5.518 | -1.760 | -0.822 | -0.664 | 3.759 | 0.158 |
| tbtc_v3 | R1 | btc_usd | lnM1 | 0.007 | 1.414 | 1.250 | 1.319 | 1.340 | -0.163 | 0.021 |
| tbtc_v3 | R1 | btc_usd | lnM3 | 0.007 | 1.323 | -5.079 | 0.471 | 1.194 | -6.401 | 0.724 |
| tbtc_v3 | R1 | btc_usd | lnM4 | 0.007 | -1.399 | -7.800 | -0.583 | 0.140 | -6.401 | 0.724 |
| tbtc_v3 | R1 | wrapper | lnM1 | 0.007 | 0.995 | 1.122 | 1.371 | 1.378 | 0.127 | 0.007 |
| tbtc_v3 | R1 | wrapper | lnM3 | 0.007 | 0.900 | 1.031 | 0.616 | 0.878 | 0.131 | 0.261 |
| tbtc_v3 | R1 | wrapper | lnM4 | 0.007 | -0.972 | -0.842 | -0.123 | 0.138 | 0.131 | 0.261 |
| tbtc_v3 | R2 | btc_usd | lnM1 | 0.007 | 1.453 | 1.499 | 1.568 | 1.550 | 0.046 | -0.017 |
| tbtc_v3 | R2 | btc_usd | lnM3 | 0.007 | -2.727 | -2.486 | 0.315 | 0.786 | 0.241 | 0.471 |
| tbtc_v3 | R2 | btc_usd | lnM4 | 0.007 | -5.448 | -5.207 | -0.739 | -0.268 | 0.241 | 0.471 |
| tbtc_v3 | R2 | wrapper | lnM1 | 0.007 | 0.940 | 1.029 | 1.618 | 1.628 | 0.089 | 0.010 |
| tbtc_v3 | R2 | wrapper | lnM3 | 0.007 | -3.961 | -1.798 | 0.799 | 0.914 | 2.163 | 0.114 |
| tbtc_v3 | R2 | wrapper | lnM4 | 0.007 | -5.834 | -3.671 | 0.059 | 0.174 | 2.163 | 0.114 |
| tbtc_v3 | R3 | btc_usd | lnM1 | 0.007 | 1.423 | 1.178 | 1.324 | 1.336 | -0.245 | 0.012 |
| tbtc_v3 | R3 | btc_usd | lnM3 | 0.007 | 1.365 | -5.041 | 0.528 | 1.188 | -6.406 | 0.660 |
| tbtc_v3 | R3 | btc_usd | lnM4 | 0.007 | -1.356 | -7.762 | -0.526 | 0.134 | -6.406 | 0.660 |
| tbtc_v3 | R3 | wrapper | lnM1 | 0.007 | 1.022 | 0.830 | 1.361 | 1.376 | -0.192 | 0.015 |
| tbtc_v3 | R3 | wrapper | lnM3 | 0.007 | 0.901 | -3.420 | 0.612 | 0.857 | -4.321 | 0.245 |
| tbtc_v3 | R3 | wrapper | lnM4 | 0.007 | -0.972 | -5.293 | -0.128 | 0.117 | -4.321 | 0.245 |
| tbtc_v3 | R4 | btc_usd | lnM1 | 0.007 | 1.748 | 2.018 | 2.149 | 2.122 | 0.270 | -0.028 |
| tbtc_v3 | R4 | btc_usd | lnM3 | 0.007 | -5.579 | -2.127 | 0.368 | 0.537 | 3.452 | 0.169 |
| tbtc_v3 | R4 | btc_usd | lnM4 | 0.007 | -8.301 | -4.848 | -0.686 | -0.517 | 3.452 | 0.169 |
| tbtc_v3 | R4 | wrapper | lnM1 | 0.007 | 1.217 | 1.322 | 2.203 | 2.174 | 0.105 | -0.029 |
| tbtc_v3 | R4 | wrapper | lnM3 | 0.007 | -3.911 | -2.186 | 1.101 | 1.077 | 1.726 | -0.024 |
| tbtc_v3 | R4 | wrapper | lnM4 | 0.007 | -5.784 | -4.058 | 0.361 | 0.337 | 1.726 | -0.024 |

## W-life: fee-grid sensitivity (units; A curve, wrapper; ps L for legacy, R3 for May26)

P0:

| pool | measure | g100 | g130 | g200 | g30 | g60 | real |
|---|---|---|---|---|---|---|---|
| cbbtc_v21 | lnM1 | 1.80 | 1.81 | 2.12 | 1.17 | 1.75 | 1.80 |
| cbbtc_v21 | lnM3 | -1.50 | -1.51 | -1.23 | -3.80 | -1.66 | -1.50 |
| cbbtc_v21 | lnM4 | -4.05 | -4.06 | -3.78 | -6.35 | -4.21 | -4.05 |
| cbbtc_v3 | lnM1 | 0.89 | 1.02 | 1.03 | 0.72 | 1.04 | 0.89 |
| cbbtc_v3 | lnM3 | -3.81 | 0.95 | 1.04 | -3.86 | 0.05 | -2.19 |
| cbbtc_v3 | lnM4 | -5.69 | -0.92 | -0.83 | -5.73 | -1.82 | -4.07 |
| tbtc_v21 | lnM1 | 1.78 | 1.78 | 1.89 | 1.16 | 1.83 | 1.78 |
| tbtc_v21 | lnM3 | -1.49 | -1.52 | -1.41 | -3.76 | -1.55 | -1.49 |
| tbtc_v21 | lnM4 | -4.02 | -4.04 | -3.94 | -6.29 | -4.08 | -4.02 |
| tbtc_v3 | lnM1 | 0.90 | 1.01 | 0.99 | 0.75 | 1.02 | 1.02 |
| tbtc_v3 | lnM3 | -3.75 | 0.90 | 0.48 | -4.04 | 0.04 | 0.90 |
| tbtc_v3 | lnM4 | -5.63 | -0.97 | -1.39 | -5.91 | -1.84 | -0.97 |
| wbtc_v21 | lnM1 | 1.79 | 1.84 | 2.13 | 1.22 | 1.84 | 1.79 |
| wbtc_v21 | lnM3 | -1.53 | -1.51 | -1.23 | -3.68 | -1.61 | -1.53 |
| wbtc_v21 | lnM4 | -4.10 | -4.08 | -3.80 | -6.25 | -4.18 | -4.10 |
| wbtc_v3 | lnM1 | 0.87 | 1.01 | 1.02 | 0.77 | 0.88 | 0.89 |
| wbtc_v3 | lnM3 | -3.90 | 0.91 | 1.01 | -3.88 | -2.85 | -2.45 |
| wbtc_v3 | lnM4 | -5.80 | -0.98 | -0.89 | -5.78 | -4.74 | -4.34 |

P1 mean:

| pool | measure | g100 | g130 | g200 | g30 | g60 | real |
|---|---|---|---|---|---|---|---|
| cbbtc_v21 | lnM1 | 2.44 | 2.51 | 2.55 | 2.01 | 2.30 | 2.44 |
| cbbtc_v21 | lnM3 | 0.05 | 0.24 | 0.38 | -0.66 | -0.21 | 0.05 |
| cbbtc_v21 | lnM4 | -1.13 | -0.94 | -0.80 | -1.85 | -1.39 | -1.13 |
| cbbtc_v3 | lnM1 | 1.39 | 1.36 | 1.25 | 1.23 | 1.37 | 1.38 |
| cbbtc_v3 | lnM3 | 0.34 | 0.49 | 0.46 | -0.38 | -0.13 | 0.48 |
| cbbtc_v3 | lnM4 | -0.74 | -0.59 | -0.62 | -1.46 | -1.21 | -0.61 |
| tbtc_v21 | lnM1 | 2.49 | 2.53 | 2.60 | 2.05 | 2.35 | 2.49 |
| tbtc_v21 | lnM3 | 0.20 | 0.29 | 0.52 | -0.26 | 0.05 | 0.20 |
| tbtc_v21 | lnM4 | -0.88 | -0.78 | -0.55 | -1.33 | -1.03 | -0.88 |
| tbtc_v3 | lnM1 | 1.38 | 1.38 | 1.27 | 1.28 | 1.40 | 1.36 |
| tbtc_v3 | lnM3 | 0.53 | 0.71 | 0.68 | 0.11 | 0.46 | 0.61 |
| tbtc_v3 | lnM4 | -0.21 | -0.03 | -0.06 | -0.63 | -0.28 | -0.13 |
| wbtc_v21 | lnM1 | 2.55 | 2.58 | 2.63 | 2.06 | 2.39 | 2.55 |
| wbtc_v21 | lnM3 | 0.07 | 0.11 | 0.25 | -0.73 | -0.21 | 0.07 |
| wbtc_v21 | lnM4 | -1.31 | -1.27 | -1.13 | -2.11 | -1.60 | -1.31 |
| wbtc_v3 | lnM1 | 1.42 | 1.39 | 1.27 | 1.24 | 1.38 | 1.43 |
| wbtc_v3 | lnM3 | 0.66 | 0.62 | 0.65 | -0.30 | 0.20 | 0.88 |
| wbtc_v3 | lnM4 | -0.52 | -0.55 | -0.52 | -1.47 | -0.98 | -0.29 |

btc_usd P0:

| pool | measure | g100 | g130 | g200 | g30 | g60 | real |
|---|---|---|---|---|---|---|---|
| cbbtc_v21 | lnM1 | 2.23 | 2.26 | 2.24 | 1.83 | 2.20 | 2.23 |
| cbbtc_v21 | lnM3 | -1.94 | -1.86 | -1.91 | -2.40 | -1.99 | -1.94 |
| cbbtc_v21 | lnM4 | -5.11 | -5.04 | -5.08 | -5.57 | -5.16 | -5.11 |
| cbbtc_v3 | lnM1 | 1.27 | 1.44 | 1.48 | 1.05 | 1.20 | 1.46 |
| cbbtc_v3 | lnM3 | -2.78 | 1.34 | 1.48 | -6.02 | -5.44 | 1.32 |
| cbbtc_v3 | lnM4 | -5.50 | -1.38 | -1.24 | -8.74 | -8.16 | -1.39 |
| tbtc_v21 | lnM1 | 2.23 | 2.29 | 2.24 | 1.84 | 2.20 | 2.23 |
| tbtc_v21 | lnM3 | -1.95 | -1.84 | -1.80 | -2.40 | -1.99 | -1.95 |
| tbtc_v21 | lnM4 | -5.12 | -5.01 | -4.97 | -5.57 | -5.16 | -5.12 |
| tbtc_v3 | lnM1 | 1.25 | 1.44 | 1.45 | 1.05 | 1.19 | 1.42 |
| tbtc_v3 | lnM3 | -2.98 | 1.33 | 1.47 | -6.02 | -5.45 | 1.36 |
| tbtc_v3 | lnM4 | -5.70 | -1.39 | -1.25 | -8.74 | -8.17 | -1.36 |
| wbtc_v21 | lnM1 | 2.21 | 2.30 | 1.42 | 1.84 | 2.23 | 2.21 |
| wbtc_v21 | lnM3 | -1.97 | -1.84 | -5.12 | -2.40 | -1.96 | -1.97 |
| wbtc_v21 | lnM4 | -5.14 | -5.01 | -8.29 | -5.57 | -5.13 | -5.14 |
| wbtc_v3 | lnM1 | 1.37 | 1.44 | 1.48 | 1.05 | 1.20 | 1.47 |
| wbtc_v3 | lnM3 | -0.01 | 1.34 | 1.48 | -6.02 | -5.43 | 1.29 |
| wbtc_v3 | lnM4 | -2.73 | -1.38 | -1.24 | -8.74 | -8.15 | -1.43 |

btc_usd P1 mean:

| pool | measure | g100 | g130 | g200 | g30 | g60 | real |
|---|---|---|---|---|---|---|---|
| cbbtc_v21 | lnM1 | 2.58 | 2.66 | 2.66 | 2.27 | 2.51 | 2.58 |
| cbbtc_v21 | lnM3 | -0.15 | 0.10 | 0.07 | -0.58 | -0.28 | -0.15 |
| cbbtc_v21 | lnM4 | -1.37 | -1.12 | -1.15 | -1.80 | -1.50 | -1.37 |
| cbbtc_v3 | lnM1 | 1.38 | 1.30 | 1.16 | 1.35 | 1.40 | 1.33 |
| cbbtc_v3 | lnM3 | 0.53 | 0.60 | 0.58 | -0.21 | -0.02 | 0.59 |
| cbbtc_v3 | lnM4 | -0.87 | -0.80 | -0.82 | -1.61 | -1.43 | -0.81 |
| tbtc_v21 | lnM1 | 2.73 | 2.83 | 2.75 | 2.39 | 2.65 | 2.73 |
| tbtc_v21 | lnM3 | 0.54 | 0.91 | 0.65 | 0.10 | 0.54 | 0.54 |
| tbtc_v21 | lnM4 | -0.40 | -0.02 | -0.28 | -0.84 | -0.40 | -0.40 |
| tbtc_v3 | lnM1 | 1.40 | 1.33 | 1.18 | 1.43 | 1.50 | 1.32 |
| tbtc_v3 | lnM3 | 0.64 | 0.57 | 0.68 | 0.17 | 0.36 | 0.53 |
| tbtc_v3 | lnM4 | -0.41 | -0.48 | -0.37 | -0.89 | -0.69 | -0.53 |
| wbtc_v21 | lnM1 | 2.74 | 2.74 | 2.71 | 2.47 | 2.66 | 2.74 |
| wbtc_v21 | lnM3 | 0.36 | 0.30 | 0.41 | -0.18 | 0.16 | 0.36 |
| wbtc_v21 | lnM4 | -0.71 | -0.77 | -0.66 | -1.24 | -0.91 | -0.70 |
| wbtc_v3 | lnM1 | 1.42 | 1.35 | 1.20 | 1.44 | 1.50 | 1.39 |
| wbtc_v3 | lnM3 | 0.92 | 1.04 | 1.10 | 0.58 | 0.84 | 1.02 |
| wbtc_v3 | lnM4 | 0.17 | 0.28 | 0.35 | -0.18 | 0.09 | 0.26 |

In these four tables the columns `g30` to `g200` are runs with a flat fee of 30 to 200 basis points and `real` is the window's realised fee; values are units of RV/8 for the measure named, on the real path P0 or as the mean over P1 paths. The first two tables use the wrapper price and the last two BTC/USD. Complete grid with P1 spread, P2, chain for every window and parameter set: `tables/fee_grid_sensitivity.csv`.

## Swap facts of W-life (chain; no label is attached)

Turnover and fee income by facts attached to each swap; shares are of the pool's window total. Other facts, buyer addresses (top 5 and rest) and size bands for every window: `tables/onchain_swap_facts.csv`. Units: `volume_crvusd` in crvUSD; `turnover` is volume divided by pool value before each swap, summed; `fee_income` is the same for fees (a fraction of pool value, 0.18 is 18 points); `share_*` are fractions of the pool's total; `n_price_scale_moves` counts re-pegs made by these swaps and `sum_abs_log_move` is the sum of their absolute log sizes (a fraction). A fact such as `tx_has_other_venue_swap_event` means the transaction also contains a swap on another venue; the facts describe the swap and are not labels.

| pool | fact | n_swaps | volume_crvusd | turnover | fee_income | share_of_turnover | share_of_fee_income | n_price_scale_moves | sum_abs_log_move |
|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | all | 32726 | 952873619.0721 | 18.1009 | 0.1846 | 1.0000 | 1.0000 | 8183 | 3.3602 |
| wbtc_v21 | tx_has_other_venue_swap_event | 23830 | 651826441.0926 | 10.7123 | 0.1094 | 0.5918 | 0.5928 | 5413 | 2.2102 |
| wbtc_v21 | tx_has_cow_trade | 821 | 24152602.9392 | 0.3279 | 0.0034 | 0.0181 | 0.0182 | 303 | 0.1093 |
| wbtc_v21 | tx_has_yb_lt_or_levamm_log | 2378 | 32183258.8964 | 0.4595 | 0.0047 | 0.0254 | 0.0255 | 238 | 0.2828 |
| wbtc_v21 | more_than_one_pool_swap_in_tx | 8564 | 210673781.4515 | 4.3917 | 0.0448 | 0.2426 | 0.2429 | 1546 | 0.8550 |
| wbtc_v21 | buyer_is_tx_from | 46 | 33954.6546 | 0.0154 | 0.0001544 | 0.0008528 | 0.0008367 | 7 | 0.0015 |
| wbtc_v21 | buyer_is_tx_to | 17873 | 461173371.1210 | 10.1678 | 0.1040 | 0.5617 | 0.5637 | 4336 | 1.8848 |
| wbtc_v21 | zero_fee | 39 | 1.3618 | 1.507e-07 | 0.0000 | 8.328e-09 | 0.0000 | 8 | 0.0024 |
| wbtc_v21 | sold_crvusd | 17685 | 468571396.6034 | 8.8868 | 0.0924 | 0.4910 | 0.5008 | 3957 | 1.7674 |
| cbbtc_v21 | all | 39790 | 1578460548.7525 | 18.0384 | 0.1835 | 1.0000 | 1.0000 | 9894 | 3.7110 |
| cbbtc_v21 | tx_has_other_venue_swap_event | 29595 | 957043324.5028 | 10.4367 | 0.1062 | 0.5786 | 0.5788 | 7065 | 2.4918 |
| cbbtc_v21 | tx_has_cow_trade | 583 | 28455065.3609 | 0.2907 | 0.0029 | 0.0161 | 0.0160 | 252 | 0.1103 |
| cbbtc_v21 | tx_has_yb_lt_or_levamm_log | 3682 | 49913527.9621 | 0.4992 | 0.0050 | 0.0277 | 0.0273 | 368 | 0.2819 |
| cbbtc_v21 | more_than_one_pool_swap_in_tx | 12565 | 355032351.1872 | 4.3560 | 0.0445 | 0.2415 | 0.2424 | 2193 | 0.9378 |
| cbbtc_v21 | buyer_is_tx_from | 36 | 502930.3964 | 0.0097 | 0.0001178 | 0.0005398 | 0.0006417 | 12 | 0.0183 |
| cbbtc_v21 | buyer_is_tx_to | 25094 | 907607968.8852 | 11.1528 | 0.1139 | 0.6183 | 0.6208 | 5731 | 2.2284 |
| cbbtc_v21 | zero_fee | 14 | 0.2233 | 1.198e-08 | 0.0000 | 6.642e-10 | 0.0000 | 5 | 0.0031 |
| cbbtc_v21 | sold_crvusd | 20583 | 772692968.7254 | 8.7841 | 0.0910 | 0.4870 | 0.4957 | 4924 | 1.9186 |
| tbtc_v21 | all | 39872 | 805674614.9012 | 18.9586 | 0.1921 | 1.0000 | 1.0000 | 8300 | 3.4706 |
| tbtc_v21 | tx_has_other_venue_swap_event | 32000 | 569212442.3424 | 12.0782 | 0.1228 | 0.6371 | 0.6395 | 5671 | 2.2293 |
| tbtc_v21 | tx_has_cow_trade | 457 | 18865197.9798 | 0.3663 | 0.0038 | 0.0193 | 0.0197 | 114 | 0.0535 |
| tbtc_v21 | tx_has_yb_lt_or_levamm_log | 3667 | 43262374.6028 | 1.3001 | 0.0132 | 0.0686 | 0.0688 | 393 | 0.3925 |
| tbtc_v21 | more_than_one_pool_swap_in_tx | 12707 | 191356033.9559 | 4.8637 | 0.0493 | 0.2565 | 0.2564 | 1733 | 0.9917 |
| tbtc_v21 | buyer_is_tx_from | 83 | 1128352.1004 | 0.1600 | 0.0016 | 0.0084 | 0.0085 | 31 | 0.0600 |
| tbtc_v21 | buyer_is_tx_to | 25795 | 476680594.0047 | 12.6086 | 0.1276 | 0.6651 | 0.6640 | 5660 | 2.5021 |
| tbtc_v21 | zero_fee | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0 | 0.0000 |
| tbtc_v21 | sold_crvusd | 19578 | 394714460.2217 | 9.1295 | 0.0938 | 0.4815 | 0.4883 | 3980 | 1.8790 |
| wbtc_v3 | all | 8142 | 224057430.7451 | 4.7871 | 0.0547 | 1.0000 | 1.0000 | 1055 | 0.6722 |
| wbtc_v3 | tx_has_other_venue_swap_event | 3421 | 102221126.3939 | 2.2149 | 0.0254 | 0.4627 | 0.4637 | 340 | 0.2578 |
| wbtc_v3 | tx_has_cow_trade | 41 | 1280202.3019 | 0.0275 | 0.0006138 | 0.0057 | 0.0112 | 5 | 0.0028 |
| wbtc_v3 | tx_has_yb_lt_or_levamm_log | 247 | 753299.3401 | 0.0149 | 0.0002242 | 0.0031 | 0.0041 | 4 | 0.0125 |
| wbtc_v3 | more_than_one_pool_swap_in_tx | 2688 | 70160111.1556 | 1.5338 | 0.0165 | 0.3204 | 0.3018 | 168 | 0.1812 |
| wbtc_v3 | buyer_is_tx_from | 217 | 120325.8217 | 0.0027 | 5.137e-05 | 0.0005682 | 0.000939 | 131 | 0.0448 |
| wbtc_v3 | buyer_is_tx_to | 5750 | 167878141.5577 | 3.6219 | 0.0366 | 0.7566 | 0.6689 | 575 | 0.3765 |
| wbtc_v3 | zero_fee | 1588 | 1.6001 | 2.987e-08 | 0.0000 | 6.24e-09 | 0.0000 | 61 | 0.0428 |
| wbtc_v3 | sold_crvusd | 4733 | 108200153.4456 | 2.2528 | 0.0274 | 0.4706 | 0.5007 | 524 | 0.3769 |
| cbbtc_v3 | all | 9653 | 371570762.9085 | 4.9916 | 0.0615 | 1.0000 | 1.0000 | 1087 | 0.9839 |
| cbbtc_v3 | tx_has_other_venue_swap_event | 3706 | 144894412.7535 | 1.9328 | 0.0241 | 0.3872 | 0.3918 | 333 | 0.3562 |
| cbbtc_v3 | tx_has_cow_trade | 101 | 966864.9116 | 0.0128 | 0.0002717 | 0.0026 | 0.0044 | 5 | 0.0087 |
| cbbtc_v3 | tx_has_yb_lt_or_levamm_log | 117 | 2240096.4263 | 0.0326 | 0.0005039 | 0.0065 | 0.0082 | 9 | 0.0146 |
| cbbtc_v3 | more_than_one_pool_swap_in_tx | 2459 | 96676031.9462 | 1.2490 | 0.0148 | 0.2502 | 0.2398 | 256 | 0.3340 |
| cbbtc_v3 | buyer_is_tx_from | 46 | 110229.6825 | 0.0017 | 2.711e-05 | 0.0003452 | 0.0004406 | 28 | 0.0031 |
| cbbtc_v3 | buyer_is_tx_to | 6900 | 265982376.8522 | 3.5347 | 0.0400 | 0.7081 | 0.6507 | 743 | 0.6901 |
| cbbtc_v3 | zero_fee | 1107 | 0.0703 | 1.205e-09 | 0.0000 | 2.414e-10 | 0.0000 | 177 | 0.2384 |
| cbbtc_v3 | sold_crvusd | 4910 | 169869266.5412 | 2.2576 | 0.0288 | 0.4523 | 0.4682 | 603 | 0.6124 |
| tbtc_v3 | all | 7979 | 126467205.6531 | 3.8366 | 0.0513 | 1.0000 | 1.0000 | 806 | 0.5850 |
| tbtc_v3 | tx_has_other_venue_swap_event | 3943 | 67700172.6249 | 2.1882 | 0.0271 | 0.5703 | 0.5284 | 216 | 0.2326 |
| tbtc_v3 | tx_has_cow_trade | 41 | 1665006.0085 | 0.0513 | 0.0007821 | 0.0134 | 0.0153 | 0 | 0.0000 |
| tbtc_v3 | tx_has_yb_lt_or_levamm_log | 119 | 2256035.9510 | 0.0746 | 0.0009856 | 0.0194 | 0.0192 | 18 | 0.0270 |
| tbtc_v3 | more_than_one_pool_swap_in_tx | 2173 | 25894140.1959 | 0.7956 | 0.0120 | 0.2074 | 0.2332 | 98 | 0.1232 |
| tbtc_v3 | buyer_is_tx_from | 100 | 1580500.5939 | 0.0531 | 0.0006903 | 0.0138 | 0.0135 | 34 | 0.0100 |
| tbtc_v3 | buyer_is_tx_to | 6074 | 92304922.0831 | 2.8085 | 0.0368 | 0.7320 | 0.7175 | 603 | 0.4114 |
| tbtc_v3 | zero_fee | 1679 | 1.679e-15 | 4.933e-23 | 0.0000 | 1.286e-23 | 0.0000 | 22 | 0.0405 |
| tbtc_v3 | sold_crvusd | 4528 | 57299504.4074 | 1.7201 | 0.0240 | 0.4483 | 0.4674 | 366 | 0.3106 |

## Daily chain-minus-simulator contributions (W-life, cumulative M, daily points, simulator P0 interpolated to the same times; ps L or R3)

Values are natural-log fractions (multiply by 100 for points); `driver` is the price series, `config` the configuration id, `measure` lnM1 (M1) to lnM3 (M3); `total_chain_minus_sim` is chain end minus simulator end; `top10_abs_sum` and `top10_signed_sum` are the sum of the absolute and of the signed daily differences over the ten days with the largest absolute difference, and `total_abs_sum` the sum of absolute differences over all days. Totals (full list with all parameter sets: `daily_diff_totals.csv`):

| pool | driver | config | measure | total_chain_minus_sim | chain_end | sim_end | n_days | top10_abs_sum | top10_signed_sum | total_abs_sum |
|---|---|---|---|---|---|---|---|---|---|---|
| cbbtc_v21 | btc_usd | A|real|L|b0 | lnM1 | 0.0366 | 0.1084 | 0.0718 | 439 | 0.0541 | -0.0025 | 0.1472 |
| cbbtc_v21 | btc_usd | A|real|L|b0 | lnM2 | 0.0579 | 0.1871 | 0.1292 | 439 | 0.0250 | 0.0176 | 0.1126 |
| cbbtc_v21 | btc_usd | A|real|L|b0 | lnM3 | 0.0361 | -0.0263 | -0.0624 | 439 | 0.1726 | -0.0827 | 0.9985 |
| cbbtc_v21 | wrapper | A|real|L|b0 | lnM1 | 0.0375 | 0.1084 | 0.0709 | 439 | 0.0529 | -0.0020 | 0.1447 |
| cbbtc_v21 | wrapper | A|real|L|b0 | lnM2 | 0.0595 | 0.1871 | 0.1276 | 439 | 0.0258 | 0.0143 | 0.1131 |
| cbbtc_v21 | wrapper | A|real|L|b0 | lnM3 | 0.0350 | -0.0242 | -0.0592 | 439 | 0.1700 | -0.0814 | 0.9871 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | lnM1 | 0.0035 | 0.0226 | 0.0191 | 196 | 0.0098 | 0.0019 | 0.0379 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | lnM2 | 0.0043 | 0.0664 | 0.0620 | 196 | 0.0143 | -0.0015 | 0.0411 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | lnM3 | -0.0836 | -0.0663 | 0.0173 | 196 | 0.1186 | -0.0820 | 0.3307 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | lnM1 | 0.0063 | 0.0226 | 0.0163 | 196 | 0.0087 | 0.0035 | 0.0373 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | lnM2 | 0.0172 | 0.0664 | 0.0491 | 196 | 0.0085 | 0.0085 | 0.0318 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | lnM3 | -0.0240 | -0.0645 | -0.0405 | 196 | 0.0658 | -0.0192 | 0.2504 |
| tbtc_v21 | btc_usd | A|real|L|b0 | lnM1 | 0.0410 | 0.1126 | 0.0716 | 439 | 0.0734 | -0.0083 | 0.1770 |
| tbtc_v21 | btc_usd | A|real|L|b0 | lnM2 | 0.0796 | 0.2084 | 0.1288 | 439 | 0.0396 | 0.0326 | 0.1418 |
| tbtc_v21 | btc_usd | A|real|L|b0 | lnM3 | 0.1320 | 0.0692 | -0.0628 | 439 | 0.2039 | -0.0842 | 1.1204 |
| tbtc_v21 | wrapper | A|real|L|b0 | lnM1 | 0.0417 | 0.1126 | 0.0709 | 439 | 0.0711 | -0.0071 | 0.1780 |
| tbtc_v21 | wrapper | A|real|L|b0 | lnM2 | 0.0809 | 0.2084 | 0.1275 | 439 | 0.0400 | 0.0316 | 0.1435 |
| tbtc_v21 | wrapper | A|real|L|b0 | lnM3 | 0.1299 | 0.0703 | -0.0596 | 439 | 0.1983 | -0.0498 | 1.0847 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | lnM1 | 0.0010 | 0.0196 | 0.0186 | 196 | 0.0083 | 0.0055 | 0.0374 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | lnM2 | -0.0059 | 0.0545 | 0.0604 | 196 | 0.0087 | -0.0056 | 0.0231 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | lnM3 | -0.0607 | -0.0428 | 0.0178 | 196 | 0.0784 | -0.0614 | 0.1597 |
| tbtc_v3 | wrapper | A|real|R3|b0 | lnM1 | 0.0004561 | 0.0196 | 0.0191 | 196 | 0.0085 | 0.0070 | 0.0376 |
| tbtc_v3 | wrapper | A|real|R3|b0 | lnM2 | -0.0066 | 0.0545 | 0.0611 | 196 | 0.0094 | -0.0083 | 0.0227 |
| tbtc_v3 | wrapper | A|real|R3|b0 | lnM3 | -0.0587 | -0.0418 | 0.0169 | 196 | 0.0788 | -0.0614 | 0.1588 |
| wbtc_v21 | btc_usd | A|real|L|b0 | lnM1 | 0.0387 | 0.1097 | 0.0710 | 439 | 0.0527 | -0.0096 | 0.1493 |
| wbtc_v21 | btc_usd | A|real|L|b0 | lnM2 | 0.0630 | 0.1906 | 0.1276 | 439 | 0.0248 | 0.0202 | 0.1076 |
| wbtc_v21 | btc_usd | A|real|L|b0 | lnM3 | 0.0439 | -0.0196 | -0.0635 | 439 | 0.1716 | -0.0817 | 0.9250 |
| wbtc_v21 | wrapper | A|real|L|b0 | lnM1 | 0.0392 | 0.1097 | 0.0705 | 439 | 0.0521 | -0.0052 | 0.1503 |
| wbtc_v21 | wrapper | A|real|L|b0 | lnM2 | 0.0636 | 0.1906 | 0.1270 | 439 | 0.0260 | 0.0187 | 0.1081 |
| wbtc_v21 | wrapper | A|real|L|b0 | lnM3 | 0.0419 | -0.0182 | -0.0602 | 439 | 0.1694 | -0.0796 | 0.9082 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | lnM1 | 0.0026 | 0.0217 | 0.0191 | 196 | 0.0090 | 0.0055 | 0.0382 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | lnM2 | -0.0004282 | 0.0605 | 0.0609 | 196 | 0.0091 | -0.0032 | 0.0274 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | lnM3 | -0.0538 | -0.0369 | 0.0169 | 196 | 0.0742 | -0.0498 | 0.1801 |
| wbtc_v3 | wrapper | A|real|R3|b0 | lnM1 | 0.0055 | 0.0217 | 0.0162 | 196 | 0.0089 | 0.0076 | 0.0355 |
| wbtc_v3 | wrapper | A|real|R3|b0 | lnM2 | 0.0116 | 0.0605 | 0.0489 | 196 | 0.0089 | 0.0077 | 0.0235 |
| wbtc_v3 | wrapper | A|real|R3|b0 | lnM3 | 0.0088 | -0.0359 | -0.0447 | 196 | 0.0276 | 0.0092 | 0.1058 |

Five largest days of |chain increment - simulator increment| for M3 (`rv_inc` = RV of the day, `x_inc` = log price move of the day; ten days per case with M1, M2 in `daily_diff_top_days.csv`):

| pool | driver | config | day | chain_inc | sim_inc | diff_inc | rv_inc | x_inc |
|---|---|---|---|---|---|---|---|---|
| cbbtc_v21 | btc_usd | A|real|L|b0 | 2026-08-22 | -0.0089 | 0.0157 | -0.0246 | 0.0018 | 0.0694 |
| cbbtc_v21 | btc_usd | A|real|L|b0 | 2026-08-20 | -0.0006282 | 0.0197 | -0.0203 | 0.0010 | 0.0687 |
| cbbtc_v21 | btc_usd | A|real|L|b0 | 2026-09-19 | -0.0078 | 0.0110 | -0.0188 | 0.0004225 | 0.0575 |
| cbbtc_v21 | btc_usd | A|real|L|b0 | 2026-06-03 | 0.0007696 | -0.0178 | 0.0186 | 0.0007836 | -0.0672 |
| cbbtc_v21 | btc_usd | A|real|L|b0 | 2026-09-04 | -0.0083 | 0.0100 | -0.0183 | 0.0004847 | 0.0500 |
| cbbtc_v21 | wrapper | A|real|L|b0 | 2026-08-22 | -0.0088 | 0.0156 | -0.0244 | 0.0020 | 0.0690 |
| cbbtc_v21 | wrapper | A|real|L|b0 | 2026-08-20 | -0.0006224 | 0.0194 | -0.0200 | 0.0012 | 0.0683 |
| cbbtc_v21 | wrapper | A|real|L|b0 | 2026-09-19 | -0.0079 | 0.0108 | -0.0187 | 0.0005472 | 0.0575 |
| cbbtc_v21 | wrapper | A|real|L|b0 | 2026-06-03 | 0.0008027 | -0.0176 | 0.0184 | 0.0009108 | -0.0673 |
| cbbtc_v21 | wrapper | A|real|L|b0 | 2026-09-04 | -0.0084 | 0.0097 | -0.0180 | 0.0005732 | 0.0502 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | 2026-12-05 | -0.0348 | -0.0015 | -0.0332 | 0.0098 | -0.1527 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | 2026-12-04 | -0.0202 | 0.0021 | -0.0223 | 0.0065 | -0.1085 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | 2026-09-22 | -0.0003908 | -0.0109 | 0.0105 | 0.000774 | 0.0645 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-21 | -0.0098 | -0.0001576 | -0.0096 | 0.0015 | -0.0520 |
| cbbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-06 | -0.0015 | 0.0077 | -0.0091 | 0.0007591 | -0.0572 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | 2026-09-22 | -0.0003879 | -0.0108 | 0.0104 | 0.0014 | 0.0639 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | 2026-11-06 | -0.0015 | 0.0071 | -0.0086 | 0.0018 | -0.0578 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | 2026-09-19 | 2.769e-05 | -0.0077 | 0.0077 | 0.0005472 | 0.0575 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | 2026-10-30 | 0.0009511 | 0.0077 | -0.0067 | 0.0052 | -0.0414 |
| cbbtc_v3 | wrapper | A|real|R3|b0 | 2026-10-23 | -3.007e-05 | 0.0059 | -0.0059 | 0.000289 | -0.0327 |
| tbtc_v21 | btc_usd | A|real|L|b0 | 2026-08-22 | -0.0111 | 0.0157 | -0.0268 | 0.0018 | 0.0694 |
| tbtc_v21 | btc_usd | A|real|L|b0 | 2026-12-04 | -0.0044 | -0.0301 | 0.0257 | 0.0065 | -0.1085 |
| tbtc_v21 | btc_usd | A|real|L|b0 | 2026-08-20 | -0.0017 | 0.0198 | -0.0215 | 0.0010 | 0.0687 |
| tbtc_v21 | btc_usd | A|real|L|b0 | 2026-09-19 | -0.0101 | 0.0110 | -0.0212 | 0.0004225 | 0.0575 |
| tbtc_v21 | btc_usd | A|real|L|b0 | 2026-09-04 | -0.0102 | 0.0100 | -0.0203 | 0.0004847 | 0.0500 |
| tbtc_v21 | wrapper | A|real|L|b0 | 2026-08-22 | -0.0110 | 0.0157 | -0.0267 | 0.0020 | 0.0692 |
| tbtc_v21 | wrapper | A|real|L|b0 | 2026-12-04 | -0.0035 | -0.0281 | 0.0246 | 0.0091 | -0.1025 |
| tbtc_v21 | wrapper | A|real|L|b0 | 2026-08-20 | -0.0017 | 0.0193 | -0.0210 | 0.0012 | 0.0682 |
| tbtc_v21 | wrapper | A|real|L|b0 | 2026-09-19 | -0.0101 | 0.0106 | -0.0208 | 0.0005474 | 0.0571 |
| tbtc_v21 | wrapper | A|real|L|b0 | 2026-09-04 | -0.0103 | 0.0096 | -0.0198 | 0.0005734 | 0.0501 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | 2026-12-05 | -0.0312 | -0.0006086 | -0.0306 | 0.0098 | -0.1527 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | 2026-12-04 | -0.0145 | 0.0019 | -0.0164 | 0.0065 | -0.1085 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-21 | -0.0064 | -7.318e-05 | -0.0063 | 0.0015 | -0.0520 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-22 | 0.0045 | -0.0006623 | 0.0052 | 0.0021 | 0.0214 |
| tbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-25 | -0.0030 | 0.0013 | -0.0043 | 0.0012 | -0.0237 |
| tbtc_v3 | wrapper | A|real|R3|b0 | 2026-12-05 | -0.0351 | -0.0026 | -0.0325 | 0.0150 | -0.1696 |
| tbtc_v3 | wrapper | A|real|R3|b0 | 2026-12-04 | -0.0133 | 0.0015 | -0.0149 | 0.0091 | -0.1025 |
| tbtc_v3 | wrapper | A|real|R3|b0 | 2026-11-21 | -0.0070 | 6.651e-05 | -0.0071 | 0.0031 | -0.0563 |
| tbtc_v3 | wrapper | A|real|R3|b0 | 2026-11-22 | 0.0050 | -0.0006225 | 0.0056 | 0.0039 | 0.0243 |
| tbtc_v3 | wrapper | A|real|R3|b0 | 2026-11-25 | -0.0030 | 0.0016 | -0.0046 | 0.0013 | -0.0237 |
| wbtc_v21 | btc_usd | A|real|L|b0 | 2026-08-22 | -0.0083 | 0.0159 | -0.0242 | 0.0018 | 0.0694 |
| wbtc_v21 | btc_usd | A|real|L|b0 | 2026-08-20 | -0.0009686 | 0.0195 | -0.0205 | 0.0010 | 0.0687 |
| wbtc_v21 | btc_usd | A|real|L|b0 | 2026-06-03 | 0.0006544 | -0.0178 | 0.0184 | 0.0007836 | -0.0672 |
| wbtc_v21 | btc_usd | A|real|L|b0 | 2026-09-19 | -0.0075 | 0.0110 | -0.0184 | 0.0004225 | 0.0575 |
| wbtc_v21 | btc_usd | A|real|L|b0 | 2026-09-04 | -0.0080 | 0.0101 | -0.0181 | 0.0004847 | 0.0500 |
| wbtc_v21 | wrapper | A|real|L|b0 | 2026-08-22 | -0.0082 | 0.0156 | -0.0238 | 0.0020 | 0.0689 |
| wbtc_v21 | wrapper | A|real|L|b0 | 2026-08-20 | -0.0009819 | 0.0193 | -0.0203 | 0.0012 | 0.0682 |
| wbtc_v21 | wrapper | A|real|L|b0 | 2026-06-03 | 0.0006497 | -0.0176 | 0.0183 | 0.0009108 | -0.0672 |
| wbtc_v21 | wrapper | A|real|L|b0 | 2026-09-19 | -0.0075 | 0.0107 | -0.0182 | 0.0005475 | 0.0571 |
| wbtc_v21 | wrapper | A|real|L|b0 | 2026-09-04 | -0.0080 | 0.0097 | -0.0177 | 0.0005732 | 0.0502 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | 2026-12-05 | -0.0299 | -0.0018 | -0.0281 | 0.0098 | -0.1527 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | 2026-12-04 | -0.0136 | 0.0021 | -0.0157 | 0.0065 | -0.1085 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-21 | -0.0067 | -2.833e-05 | -0.0067 | 0.0015 | -0.0520 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | 2026-07-15 | -0.0002496 | 0.0052 | -0.0055 | 0.0003866 | 0.0425 |
| wbtc_v3 | btc_usd | A|real|R3|b0 | 2026-11-22 | 0.0046 | 0.000761 | 0.0039 | 0.0021 | 0.0214 |
| wbtc_v3 | wrapper | A|real|R3|b0 | 2026-07-15 | -0.0002632 | 0.0050 | -0.0053 | 0.0004272 | 0.0421 |
| wbtc_v3 | wrapper | A|real|R3|b0 | 2026-12-05 | -0.0319 | -0.0362 | 0.0043 | 0.0137 | -0.1628 |
| wbtc_v3 | wrapper | A|real|R3|b0 | 2026-06-25 | -0.0009863 | -0.0037 | 0.0028 | 0.0008704 | -0.0264 |
| wbtc_v3 | wrapper | A|real|R3|b0 | 2026-06-03 | -0.0022 | -0.0049 | 0.0026 | 0.0009108 | -0.0672 |
| wbtc_v3 | wrapper | A|real|R3|b0 | 2026-07-14 | 1.188e-05 | -0.0026 | 0.0026 | 0.000415 | -0.0225 |

## W-regime: May26 pools (A curve, realized fee, parameter set of the regime; units of RV/8)

Real pools were not balanced at the regime starts (see the window-start table above); the simulated pool starts balanced. Columns: `fee_bp` the realised fee in basis points; `rv8` RV/8 and `z0` (z at the window start) as plain log fractions; `VRhold` the ratio of the squared net move to RV; for each measure M1 to M4 and `M5b` (M5 against the best rebalancing rule) the chain value, the simulator on the real path (P0) and the mean of the P1 paths, all in units of RV/8, and `P0<P1` the number of P1 seeds below P0, out of 64. wrapper:

| pool | window | days | fee_bp | rv8 | VRhold | z0 | M1 chain | M1 P0 | M1 P1mean | M1 P0<P1 | M2 chain | M2 P0 | M2 P1mean | M2 P0<P1 | M3 chain | M3 P0 | M3 P1mean | M3 P0<P1 | M4 chain | M4 P0 | M4 P1mean | M4 P0<P1 | M5b chain | M5b P0 | M5b P1mean | M5b P0<P1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v3 | reg1 | 84.46 | 152.98 | 0.00 | 0.80 | -0.00 | 1.40 | 1.12 | 1.36 | 3/64 | 4.30 | 3.54 | 4.21 | 4/64 | 1.39 | 1.11 | 1.13 | 9/64 | 0.59 | 0.31 | 0.21 | 15/64 | 0.25 | -0.03 | -0.55 | 25/64 |
| cbbtc_v3 | reg1 | 96.17 | 154.10 | 0.01 | 0.00043 | 2.4e-05 | 1.27 | 1.15 | 1.34 | 7/64 | 4.00 | 3.62 | 4.20 | 8/64 | 0.97 | -0.65 | 0.77 | 6/64 | 0.97 | -0.65 | -0.12 | 11/64 | -0.70 | -2.32 | -0.80 | 7/64 |
| tbtc_v3 | reg1 | 96.17 | 155.23 | 0.01 | 0.00022 | 0.00078 | 1.31 | 1.16 | 1.36 | 3/64 | 3.95 | 3.60 | 4.23 | 2/64 | -0.24 | -0.64 | 0.69 | 6/64 | -0.24 | -0.64 | -0.25 | 13/64 | -1.91 | -2.31 | -1.01 | 8/64 |
| wbtc_v3 | reg2 | 21.13 | 225.54 | 0.00 | 3.51 | 0.02 | 1.26 | 1.43 | 1.73 | 17/64 | 3.95 | 3.94 | 4.13 | 30/64 | -6.68 | -7.30 | 1.30 | 0/64 | -10.18 | -10.80 | 0.57 | 0/64 | -10.18 | -10.80 | -0.50 | 0/64 |
| cbbtc_v3 | reg2 | 9.42 | 230.21 | 0.00039 | 0.13 | 0.05 | 2.38 | 0.53 | 1.23 | 7/64 | 8.53 | 1.35 | 2.69 | 9/64 | 4.51 | 1.02 | 0.91 | 31/64 | 4.39 | 0.89 | 0.13 | 38/64 | 3.50 | 0.01 | -0.77 | 45/64 |
| tbtc_v3 | reg2 | 9.42 | 293.63 | 0.00039 | 0.13 | 0.13 | -1.14 | 0.58 | 1.02 | 10/64 | 1.10 | 1.53 | 2.17 | 23/64 | -5.71 | 1.12 | 0.96 | 43/64 | -5.84 | 0.99 | 0.19 | 47/64 | -6.72 | 0.11 | -0.72 | 54/64 |
| wbtc_v3 | reg3 | 74.85 | 130.00 | 0.01 | 1.31 | 0.15 | 0.81 | 1.06 | 1.45 | 2/64 | 2.79 | 3.48 | 4.56 | 6/64 | 1.03 | 0.90 | 0.55 | 22/64 | -0.27 | -0.40 | -0.37 | 18/64 | -0.27 | -0.40 | -1.24 | 28/64 |
| cbbtc_v3 | reg3 | 74.85 | 130.00 | 0.01 | 1.34 | 0.04 | 1.29 | 1.08 | 1.45 | 3/64 | 4.11 | 3.53 | 4.57 | 5/64 | -2.68 | 0.92 | 0.59 | 23/64 | -4.02 | -0.42 | -0.32 | 20/64 | -4.02 | -0.42 | -1.20 | 30/64 |
| tbtc_v3 | reg3 | 74.85 | 130.00 | 0.01 | 1.34 | 0.14 | 0.79 | 1.11 | 1.43 | 3/64 | 2.59 | 3.64 | 4.51 | 6/64 | 0.73 | 0.91 | 0.40 | 26/64 | -0.60 | -0.42 | -0.50 | 20/64 | -0.60 | -0.42 | -1.39 | 32/64 |
| wbtc_v3 | reg4 | 13.60 | 61.11 | 0.00 | 2.07 | -0.14 | 1.48 | 1.62 | 2.31 | 1/64 | 3.02 | 3.05 | 4.56 | 2/64 | -8.13 | -3.66 | 0.21 | 8/64 | -10.19 | -5.72 | -0.86 | 9/64 | -10.19 | -5.72 | -1.65 | 9/64 |
| cbbtc_v3 | reg4 | 13.60 | 58.39 | 0.01 | 1.94 | -0.24 | 1.00 | 1.47 | 2.07 | 2/64 | 2.23 | 3.00 | 4.42 | 2/64 | -10.51 | -3.28 | -0.09 | 10/64 | -12.44 | -5.21 | -1.19 | 8/64 | -12.44 | -5.21 | -2.02 | 10/64 |
| tbtc_v3 | reg4 | 13.60 | 96.81 | 0.01 | 1.90 | -0.14 | 1.25 | 1.56 | 2.43 | 2/64 | 2.40 | 3.00 | 4.80 | 2/64 | -8.28 | -3.43 | 0.62 | 4/64 | -10.17 | -5.32 | -0.41 | 4/64 | -10.17 | -5.32 | -1.27 | 6/64 |

btc_usd:

| pool | window | days | fee_bp | rv8 | VRhold | z0 | M1 chain | M1 P0 | M1 P1mean | M1 P0<P1 | M2 chain | M2 P0 | M2 P1mean | M2 P0<P1 | M3 chain | M3 P0 | M3 P1mean | M3 P0<P1 | M4 chain | M4 P0 | M4 P1mean | M4 P0<P1 | M5b chain | M5b P0 | M5b P1mean | M5b P0<P1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v3 | reg1 | 84.46 | 152.98 | 0.00 | 0.97 | -0.00017 | 1.64 | 1.33 | 1.27 | 42/64 | 5.04 | 4.24 | 3.75 | 57/64 | 1.63 | 1.32 | 0.80 | 40/64 | 0.66 | 0.35 | 0.07 | 19/64 | 0.26 | -0.05 | -0.73 | 28/64 |
| cbbtc_v3 | reg1 | 96.17 | 154.10 | 0.01 | 0.00048 | -0.00011 | 1.48 | 1.39 | 1.25 | 54/64 | 4.66 | 4.35 | 3.78 | 59/64 | 1.13 | -0.70 | 0.31 | 7/64 | 1.13 | -0.70 | -0.98 | 15/64 | -0.80 | -2.63 | -1.63 | 12/64 |
| tbtc_v3 | reg1 | 96.17 | 155.23 | 0.01 | 0.0004 | 0.0003 | 1.53 | 1.41 | 1.29 | 52/64 | 4.61 | 4.35 | 3.89 | 56/64 | -0.29 | -0.67 | 0.94 | 3/64 | -0.29 | -0.67 | -0.09 | 15/64 | -2.23 | -2.61 | -0.85 | 7/64 |
| wbtc_v3 | reg2 | 21.13 | 225.54 | 0.00 | 4.15 | 0.02 | 1.46 | 1.64 | 1.64 | 32/64 | 4.57 | 4.54 | 3.80 | 46/64 | -7.91 | -8.70 | 0.29 | 3/64 | -12.06 | -12.84 | -0.83 | 3/64 | -12.06 | -12.84 | -1.67 | 3/64 |
| cbbtc_v3 | reg2 | 9.42 | 230.21 | 0.00032 | 0.16 | 0.05 | 2.87 | 1.76 | 1.16 | 54/64 | 10.28 | 3.17 | 2.43 | 48/64 | 5.35 | 1.70 | 1.07 | 54/64 | 5.19 | 1.54 | 0.01 | 60/64 | 4.12 | 0.47 | -0.68 | 58/64 |
| tbtc_v3 | reg2 | 9.42 | 293.63 | 0.00032 | 0.16 | 0.13 | -1.38 | 0.73 | 0.94 | 27/64 | 1.32 | 1.91 | 1.80 | 37/64 | -6.90 | 1.48 | 0.98 | 53/64 | -7.05 | 1.32 | -0.08 | 58/64 | -8.13 | 0.25 | -0.77 | 58/64 |
| wbtc_v3 | reg3 | 74.85 | 130.00 | 0.00 | 2.45 | 0.15 | 1.45 | 1.43 | 1.36 | 45/64 | 4.98 | 4.44 | 4.20 | 48/64 | 1.73 | -6.12 | 0.86 | 1/64 | -0.72 | -8.57 | -0.28 | 2/64 | -0.72 | -8.57 | -1.09 | 1/64 |
| cbbtc_v3 | reg3 | 74.85 | 130.00 | 0.00 | 2.45 | 0.04 | 2.31 | 1.43 | 1.36 | 45/64 | 7.35 | 4.44 | 4.20 | 48/64 | -4.93 | -6.12 | 0.86 | 1/64 | -7.37 | -8.57 | -0.28 | 2/64 | -7.37 | -8.57 | -1.09 | 1/64 |
| tbtc_v3 | reg3 | 74.85 | 130.00 | 0.00 | 2.45 | 0.14 | 1.44 | 1.43 | 1.36 | 45/64 | 4.73 | 4.44 | 4.19 | 48/64 | 1.32 | -6.12 | 0.86 | 1/64 | -1.12 | -8.57 | -0.28 | 2/64 | -1.12 | -8.57 | -1.10 | 1/64 |
| wbtc_v3 | reg4 | 13.60 | 61.11 | 0.00 | 2.76 | -0.14 | 1.98 | 2.15 | 2.48 | 10/64 | 4.04 | 4.11 | 4.91 | 8/64 | -10.95 | -5.00 | 0.21 | 6/64 | -13.70 | -7.75 | -0.80 | 6/64 | -13.70 | -7.75 | -1.70 | 6/64 |
| cbbtc_v3 | reg4 | 13.60 | 58.39 | 0.00 | 2.76 | -0.24 | 1.38 | 2.01 | 2.31 | 9/64 | 3.09 | 4.17 | 4.89 | 8/64 | -14.86 | -4.82 | -0.07 | 9/64 | -17.61 | -7.57 | -1.07 | 8/64 | -17.61 | -7.57 | -1.98 | 8/64 |
| tbtc_v3 | reg4 | 13.60 | 96.81 | 0.00 | 2.76 | -0.14 | 1.78 | 2.26 | 2.63 | 10/64 | 3.40 | 4.37 | 5.16 | 9/64 | -11.99 | -4.79 | 0.53 | 8/64 | -14.74 | -7.54 | -0.48 | 7/64 | -14.74 | -7.54 | -1.38 | 7/64 |

Legacy pools cut at the same four dates (legacy parameters, realized fee ~100 bp), wrapper:

| pool | window | days | fee_bp | rv8 | VRhold | z0 | M1 chain | M1 P0 | M1 P1mean | M1 P0<P1 | M2 chain | M2 P0 | M2 P1mean | M2 P0<P1 | M3 chain | M3 P0 | M3 P1mean | M3 P0<P1 | M4 chain | M4 P0 | M4 P1mean | M4 P0<P1 | M5b chain | M5b P0 | M5b P1mean | M5b P0<P1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | reg1 | 84.46 | 100.00 | 0.00 | 0.80 | -0.02 | 5.38 | 1.52 | 4.16 | 0/64 | 9.67 | 2.65 | 7.80 | 0/64 | 5.46 | -1.97 | 1.73 | 10/64 | 4.66 | -2.76 | 0.81 | 11/64 | 4.32 | -3.10 | 0.05 | 12/64 |
| cbbtc_v21 | reg1 | 96.17 | 100.00 | 0.01 | 0.00043 | -0.01 | 4.61 | 1.74 | 3.92 | 0/64 | 8.18 | 3.40 | 7.17 | 3/64 | 2.74 | 1.51 | 0.50 | 23/64 | 2.74 | 1.51 | -0.39 | 23/64 | 1.07 | -0.16 | -1.07 | 22/64 |
| tbtc_v21 | reg1 | 96.17 | 100.00 | 0.01 | 0.00022 | 0.01 | 4.69 | 1.73 | 3.84 | 0/64 | 8.27 | 3.38 | 6.94 | 3/64 | 2.05 | 1.52 | 0.14 | 25/64 | 2.05 | 1.52 | -0.80 | 26/64 | 0.38 | -0.15 | -1.56 | 24/64 |
| wbtc_v21 | reg2 | 21.13 | 100.00 | 0.00 | 3.51 | 0.01 | 1.70 | 3.23 | 4.71 | 0/64 | 5.70 | 3.50 | 8.50 | 0/64 | -4.91 | -15.81 | 1.59 | 0/64 | -8.41 | -19.31 | 0.86 | 0/64 | -8.41 | -19.31 | -0.21 | 0/64 |
| cbbtc_v21 | reg2 | 9.42 | 100.00 | 0.00039 | 0.13 | 0.11 | -3.05 | 4.50 | 4.93 | 23/64 | 4.49 | 8.99 | 8.43 | 39/64 | -2.24 | 4.40 | 0.81 | 49/64 | -2.37 | 4.27 | 0.03 | 51/64 | -3.25 | 3.38 | -0.87 | 53/64 |
| tbtc_v21 | reg2 | 9.42 | 100.00 | 0.00039 | 0.13 | 0.13 | 5.61 | 4.53 | 4.88 | 23/64 | 3.03 | 9.05 | 8.41 | 39/64 | -5.24 | 4.38 | 0.79 | 45/64 | -5.37 | 4.25 | 0.01 | 50/64 | -6.26 | 3.37 | -0.89 | 54/64 |
| wbtc_v21 | reg3 | 74.85 | 100.00 | 0.01 | 1.31 | 0.10 | 2.23 | 2.60 | 3.58 | 8/64 | 3.25 | 4.41 | 6.44 | 10/64 | -2.73 | -4.13 | -0.48 | 11/64 | -4.04 | -5.44 | -1.40 | 13/64 | -4.04 | -5.44 | -2.28 | 14/64 |
| cbbtc_v21 | reg3 | 74.85 | 100.00 | 0.01 | 1.34 | 0.11 | 1.98 | 2.53 | 3.63 | 8/64 | 2.80 | 4.29 | 6.54 | 10/64 | -3.57 | -4.29 | -0.29 | 12/64 | -4.90 | -5.63 | -1.20 | 13/64 | -4.90 | -5.63 | -2.07 | 13/64 |
| tbtc_v21 | reg3 | 74.85 | 100.00 | 0.01 | 1.34 | 0.15 | 1.66 | 2.61 | 3.53 | 9/64 | 4.57 | 4.42 | 6.34 | 10/64 | 4.48 | -4.12 | -0.44 | 11/64 | 3.14 | -5.46 | -1.34 | 12/64 | 3.14 | -5.46 | -2.24 | 15/64 |
| wbtc_v21 | reg4 | 13.60 | 100.00 | 0.00 | 2.07 | -0.25 | 1.60 | 2.93 | 3.82 | 8/64 | 1.25 | 4.14 | 6.92 | 6/64 | -15.38 | -6.58 | 0.42 | 7/64 | -17.45 | -8.64 | -0.65 | 7/64 | -17.45 | -8.64 | -1.44 | 7/64 |
| cbbtc_v21 | reg4 | 13.60 | 100.00 | 0.01 | 1.94 | -0.27 | 1.91 | 2.87 | 3.72 | 8/64 | 1.58 | 4.03 | 6.75 | 5/64 | -14.41 | -6.19 | 0.05 | 7/64 | -16.34 | -8.12 | -1.04 | 7/64 | -16.34 | -8.12 | -1.88 | 7/64 |
| tbtc_v21 | reg4 | 13.60 | 100.00 | 0.01 | 1.90 | 0.02 | 2.71 | 2.76 | 3.78 | 5/64 | 4.31 | 3.91 | 6.91 | 4/64 | -5.32 | -6.09 | 0.63 | 5/64 | -7.21 | -7.98 | -0.40 | 5/64 | -7.21 | -7.98 | -1.26 | 5/64 |

btc_usd:

| pool | window | days | fee_bp | rv8 | VRhold | z0 | M1 chain | M1 P0 | M1 P1mean | M1 P0<P1 | M2 chain | M2 P0 | M2 P1mean | M2 P0<P1 | M3 chain | M3 P0 | M3 P1mean | M3 P0<P1 | M4 chain | M4 P0 | M4 P1mean | M4 P0<P1 | M5b chain | M5b P0 | M5b P1mean | M5b P0<P1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | reg1 | 84.46 | 100.00 | 0.00 | 0.97 | -0.02 | 6.30 | 1.89 | 4.08 | 0/64 | 11.34 | 3.26 | 7.45 | 2/64 | 6.36 | -2.06 | 0.98 | 12/64 | 5.39 | -3.03 | 0.25 | 12/64 | 4.99 | -3.43 | -0.56 | 13/64 |
| cbbtc_v21 | reg1 | 96.17 | 100.00 | 0.01 | 0.00048 | -0.01 | 5.38 | 2.07 | 3.78 | 0/64 | 9.55 | 4.09 | 6.75 | 6/64 | 3.20 | 1.70 | -0.63 | 27/64 | 3.20 | 1.70 | -1.92 | 32/64 | 1.27 | -0.23 | -2.57 | 25/64 |
| tbtc_v21 | reg1 | 96.17 | 100.00 | 0.01 | 0.0004 | 0.01 | 5.48 | 2.17 | 3.80 | 0/64 | 9.67 | 4.22 | 6.87 | 6/64 | 2.38 | 1.85 | -0.04 | 26/64 | 2.38 | 1.85 | -1.07 | 32/64 | 0.45 | -0.09 | -1.84 | 26/64 |
| wbtc_v21 | reg2 | 21.13 | 100.00 | 0.00 | 4.15 | 0.01 | 1.97 | 3.70 | 4.77 | 3/64 | 6.61 | 4.09 | 8.51 | 1/64 | -5.90 | -18.58 | -0.23 | 5/64 | -10.05 | -22.73 | -1.35 | 5/64 | -10.05 | -22.73 | -2.19 | 5/64 |
| cbbtc_v21 | reg2 | 9.42 | 100.00 | 0.00032 | 0.16 | 0.11 | -3.67 | 5.57 | 4.81 | 45/64 | 5.41 | 11.09 | 8.32 | 55/64 | -2.91 | 5.40 | 1.04 | 58/64 | -3.07 | 5.24 | -0.02 | 61/64 | -4.14 | 4.16 | -0.72 | 59/64 |
| tbtc_v21 | reg2 | 9.42 | 100.00 | 0.00032 | 0.16 | 0.13 | 6.76 | 5.57 | 4.81 | 45/64 | 3.65 | 11.09 | 8.32 | 55/64 | -6.34 | 5.40 | 1.04 | 58/64 | -6.50 | 5.24 | -0.02 | 61/64 | -7.57 | 4.16 | -0.72 | 59/64 |
| wbtc_v21 | reg3 | 74.85 | 100.00 | 0.00 | 2.45 | 0.10 | 3.98 | 4.14 | 4.06 | 31/64 | 5.80 | 6.83 | 7.33 | 22/64 | -5.14 | -8.75 | -0.51 | 10/64 | -7.58 | -11.19 | -1.65 | 9/64 | -7.58 | -11.19 | -2.46 | 9/64 |
| cbbtc_v21 | reg3 | 74.85 | 100.00 | 0.00 | 2.45 | 0.11 | 3.55 | 4.14 | 4.05 | 31/64 | 5.00 | 6.83 | 7.32 | 22/64 | -6.56 | -8.75 | -0.51 | 10/64 | -9.00 | -11.19 | -1.65 | 9/64 | -9.00 | -11.19 | -2.47 | 9/64 |
| tbtc_v21 | reg3 | 74.85 | 100.00 | 0.00 | 2.45 | 0.15 | 3.03 | 4.14 | 4.05 | 31/64 | 8.33 | 6.83 | 7.32 | 22/64 | 8.18 | -8.75 | -0.52 | 10/64 | 5.74 | -11.19 | -1.66 | 9/64 | 5.74 | -11.19 | -2.47 | 9/64 |
| wbtc_v21 | reg4 | 13.60 | 100.00 | 0.00 | 2.76 | -0.26 | 2.14 | 3.98 | 4.15 | 24/64 | 1.67 | 5.64 | 7.50 | 8/64 | -20.58 | -8.88 | 0.20 | 5/64 | -23.33 | -11.63 | -0.81 | 6/64 | -23.33 | -11.63 | -1.71 | 6/64 |
| cbbtc_v21 | reg4 | 13.60 | 100.00 | 0.00 | 2.76 | -0.28 | 2.64 | 3.98 | 4.15 | 25/64 | 2.18 | 5.64 | 7.50 | 9/64 | -20.30 | -8.88 | 0.22 | 5/64 | -23.05 | -11.63 | -0.78 | 6/64 | -23.05 | -11.63 | -1.68 | 6/64 |
| tbtc_v21 | reg4 | 13.60 | 100.00 | 0.00 | 2.76 | 0.02 | 3.84 | 3.98 | 4.15 | 25/64 | 6.12 | 5.64 | 7.50 | 9/64 | -7.84 | -8.88 | 0.22 | 5/64 | -10.60 | -11.63 | -0.78 | 6/64 | -10.60 | -11.63 | -1.68 | 6/64 |

Full rows (pct, P1 deciles, P2, chain minus P0): `tables/regime_table.csv`; all configurations and arms: `comparison_long.parquet`.

## W-roll: LP against the 50/50 hold (M4) and against the best rebalancing rule (M5), chain against simulator

VR_hold = (net log move)^2 / RV of the window. A curve, realized fee; `M4_cp_*` = constant-product reference. Rows: every first-of-month start and horizon 30 d, 90 d, to end. Units: `start` is the year and month of the window start; `x_net_pct` and `rv8_pct` are in percent, `M4_chain_pct` and `M4_sim_P0_pct` in points, and the `_u` columns in units of RV/8; `M4_P0_below` is the number of P1 seeds below P0, out of 32 in these windows; `M5b` is M5 against the best rebalancing rule. wrapper:

| pool | start | horizon | days | VR_hold | x_net_pct | rv8_pct | M4_chain_pct | M4_sim_P0_pct | M4_sim_P1mean_u | M4_chain_u | M4_P0_u | M4_P0_below | M5b_chain_u | M5b_P0_u | M5b_P1mean_u | M4_cp_P0_u | M4_cp_P1mean_u |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 2025-10 | 30d | 30.00 | 0.10 | -5.18 | 0.35 | 0.95 | 1.01 | -0.48 | 2.74 | 2.89 | 17/32 | 1.37 | 1.52 | -1.38 | 0.60 | 0.07 |
| wbtc_v21 | 2025-10 | 90d | 90.00 | 1.05 | -27.07 | 0.87 | 1.86 | 0.96 | -1.03 | 2.13 | 1.10 | 14/32 | 2.13 | 1.10 | -1.57 | -0.24 | -0.20 |
| wbtc_v21 | 2025-10 | end | 430.37 | 2.72 | -92.24 | 3.91 | -12.64 | -16.36 | -0.78 | -3.23 | -4.18 | 6/32 | -1.90 | -2.85 | -1.05 | -1.86 | -0.08 |
| wbtc_v21 | 2025-11 | 30d | 30.00 | 1.49 | -19.46 | 0.32 | -0.06 | -0.43 | -1.11 | -0.19 | -1.36 | 10/32 | -0.28 | -1.45 | -1.89 | -0.66 | -0.38 |
| wbtc_v21 | 2025-11 | 90d | 90.00 | 1.30 | -25.91 | 0.65 | 1.24 | 0.29 | 0.21 | 1.92 | 0.45 | 11/32 | 1.92 | 0.45 | -0.90 | -0.40 | 0.12 |
| wbtc_v21 | 2025-11 | end | 399.37 | 2.74 | -88.17 | 3.55 | -12.77 | -16.64 | -1.11 | -3.60 | -4.69 | 6/32 | -2.27 | -3.36 | -1.53 | -1.87 | -0.11 |
| wbtc_v21 | 2025-12 | 30d | 30.00 | 0.03 | -2.12 | 0.20 | 1.39 | 1.07 | 0.47 | 6.99 | 5.39 | 32/32 | 5.78 | 4.19 | -0.33 | 0.96 | 0.29 |
| wbtc_v21 | 2025-12 | 90d | 90.00 | 1.32 | -29.70 | 0.83 | -2.73 | -4.83 | -0.16 | -3.27 | -5.80 | 4/32 | -3.27 | -5.80 | -1.00 | -0.43 | 0.14 |
| wbtc_v21 | 2025-12 | end | 369.37 | 1.82 | -68.66 | 3.23 | -9.54 | -13.21 | -1.66 | -2.95 | -4.09 | 7/32 | -2.47 | -3.60 | -1.62 | -1.01 | -0.45 |
| wbtc_v21 | 2026-01 | 30d | 30.00 | 0.13 | -3.86 | 0.14 | 0.27 | -0.37 | -1.97 | 1.89 | -2.58 | 11/32 | 0.74 | -3.73 | -2.67 | 0.78 | -0.24 |
| wbtc_v21 | 2026-01 | 90d | 90.00 | 0.84 | -24.74 | 0.91 | -2.18 | -4.92 | -1.02 | -2.40 | -5.42 | 5/32 | -2.71 | -5.73 | -1.65 | 0.04 | -0.15 |
| wbtc_v21 | 2026-01 | end | 338.37 | 1.77 | -65.57 | 3.03 | -10.45 | -13.94 | -0.43 | -3.45 | -4.60 | 4/32 | -3.98 | -5.14 | -0.86 | -0.98 | 0.02 |
| wbtc_v21 | 2026-02 | 30d | 30.00 | 0.49 | -13.67 | 0.48 | -2.08 | 1.58 | -0.41 | -4.36 | 3.32 | 20/32 | -5.07 | 2.61 | -1.22 | 0.37 | 0.04 |
| wbtc_v21 | 2026-02 | 90d | 90.00 | 0.00 | -1.00 | 0.92 | 2.47 | 3.01 | -1.85 | 2.69 | 3.29 | 25/32 | 1.59 | 2.18 | -2.35 | 0.84 | -0.37 |
| wbtc_v21 | 2026-02 | end | 307.37 | 1.34 | -55.18 | 2.85 | -8.49 | -9.69 | -0.31 | -2.98 | -3.40 | 5/32 | -3.02 | -3.45 | -0.92 | -0.57 | 0.07 |
| wbtc_v21 | 2026-03 | 30d | 30.00 | 0.00036 | -0.27 | 0.26 | 1.05 | 1.31 | -1.35 | 3.95 | 4.95 | 30/32 | 2.72 | 3.72 | -2.02 | 0.91 | -0.10 |
| wbtc_v21 | 2026-03 | 90d | 90.00 | 0.17 | 9.01 | 0.59 | 5.46 | 2.14 | -1.36 | 9.18 | 3.59 | 23/32 | 8.25 | 2.67 | -2.03 | 0.63 | -0.15 |
| wbtc_v21 | 2026-03 | end | 279.37 | 0.79 | -38.99 | 2.40 | -4.03 | -9.64 | -1.35 | -1.68 | -4.02 | 7/32 | -2.36 | -4.70 | -1.83 | -0.05 | -0.16 |
| wbtc_v21 | 2026-04 | 30d | 30.00 | 0.76 | 10.63 | 0.19 | 3.22 | 0.56 | 0.27 | 17.33 | 3.02 | 15/32 | 17.33 | 3.02 | -0.57 | -0.06 | 0.22 |
| wbtc_v21 | 2026-04 | 90d | 90.00 | 0.34 | -12.94 | 0.62 | 5.20 | -3.44 | -0.24 | 8.43 | -5.58 | 3/32 | 7.68 | -6.33 | -0.97 | 0.43 | 0.21 |
| wbtc_v21 | 2026-04 | end | 248.37 | 0.99 | -41.10 | 2.12 | -5.92 | -10.68 | 1.02 | -2.79 | -5.03 | 3/32 | -3.38 | -5.63 | 0.08 | -0.28 | 0.47 |
| wbtc_v21 | 2026-05 | 30d | 30.00 | 0.10 | -3.25 | 0.13 | 0.53 | -0.05 | 0.36 | 3.98 | -0.39 | 8/32 | 2.75 | -1.61 | -0.64 | 0.58 | 0.19 |
| wbtc_v21 | 2026-05 | 90d | 90.00 | 0.67 | -17.39 | 0.56 | 2.29 | -2.42 | -1.94 | 4.07 | -4.32 | 10/32 | 3.58 | -4.81 | -2.62 | 0.14 | -0.12 |
| wbtc_v21 | 2026-05 | end | 218.37 | 1.73 | -51.76 | 1.94 | -10.49 | -12.58 | -0.92 | -5.42 | -6.50 | 3/32 | -5.37 | -6.45 | -1.61 | -1.00 | 0.10 |
| wbtc_v21 | 2026-06 | 30d | 30.00 | 2.13 | -22.71 | 0.30 | 0.87 | -2.88 | -0.87 | 2.89 | -9.54 | 3/32 | 2.89 | -9.54 | -1.74 | -1.27 | 0.06 |
| wbtc_v21 | 2026-06 | 90d | 90.00 | 0.08 | 6.19 | 0.58 | 1.60 | 0.53 | -1.29 | 2.77 | 0.91 | 16/32 | 0.77 | -1.09 | -1.98 | 0.78 | -0.14 |
| wbtc_v21 | 2026-06 | end | 187.37 | 1.61 | -48.24 | 1.80 | -10.63 | -12.85 | -0.76 | -5.90 | -7.13 | 3/32 | -6.17 | -7.41 | -1.19 | -0.89 | -0.12 |
| wbtc_v21 | 2026-07 | 30d | 30.00 | 0.99 | 10.05 | 0.13 | 0.48 | 0.43 | 0.25 | 3.76 | 3.35 | 17/32 | 3.76 | 3.35 | -0.53 | -0.12 | 0.06 |
| wbtc_v21 | 2026-07 | 90d | 90.00 | 3.53 | 35.43 | 0.44 | -1.67 | -4.50 | -0.43 | -3.76 | -10.13 | 4/32 | -3.76 | -10.13 | -1.11 | -2.70 | -0.13 |
| wbtc_v21 | 2026-07 | end | 157.37 | 0.54 | -25.55 | 1.50 | -10.07 | -6.04 | -1.44 | -6.72 | -4.03 | 8/32 | -8.00 | -5.31 | -1.69 | 0.14 | -0.30 |
| wbtc_v21 | 2026-08 | 30d | 30.00 | 3.69 | 20.99 | 0.15 | -0.87 | -2.88 | 0.17 | -5.81 | -19.30 | 1/32 | -6.16 | -19.65 | -0.66 | -2.85 | 0.15 |
| wbtc_v21 | 2026-08 | 90d | 90.00 | 1.17 | 21.51 | 0.50 | 0.44 | -2.44 | -1.13 | 0.89 | -4.91 | 7/32 | 0.66 | -5.14 | -1.93 | -0.41 | -0.00 |
| wbtc_v21 | 2026-08 | end | 126.37 | 0.98 | -32.69 | 1.37 | -11.21 | -3.19 | -1.20 | -8.19 | -2.33 | 11/32 | -9.05 | -3.19 | -1.81 | -0.31 | -0.00 |
| wbtc_v21 | 2026-09 | 30d | 30.00 | 0.29 | 6.22 | 0.17 | -0.23 | 0.10 | 1.75 | -1.38 | 0.62 | 7/32 | -2.09 | -0.09 | 0.92 | 0.43 | 0.20 |
| wbtc_v21 | 2026-09 | 90d | 90.00 | 1.05 | -26.57 | 0.84 | -2.47 | -3.50 | 2.03 | -2.94 | -4.17 | 2/32 | -2.96 | -4.19 | 1.20 | -0.42 | 0.42 |
| wbtc_v21 | 2026-09 | end | 95.37 | 3.10 | -54.85 | 1.21 | -13.09 | -14.36 | 1.53 | -10.79 | -11.83 | 1/32 | -9.61 | -10.66 | 0.60 | -2.42 | 0.47 |
| wbtc_v21 | 2026-10 | 30d | 30.00 | 0.39 | -7.86 | 0.20 | 1.73 | 0.71 | 0.32 | 8.72 | 3.57 | 23/32 | 8.06 | 2.90 | -0.52 | 0.31 | 0.09 |
| wbtc_v21 | 2026-10 | end | 65.37 | 4.47 | -61.10 | 1.04 | -13.78 | -15.72 | 0.52 | -13.19 | -15.05 | 0/32 | -11.25 | -13.11 | -0.38 | -3.77 | 0.17 |
| wbtc_v21 | 2026-11 | 30d | 30.00 | 1.75 | -26.02 | 0.48 | -4.24 | -4.91 | -0.67 | -8.80 | -10.18 | 3/32 | -8.80 | -10.18 | -1.65 | -1.18 | -0.08 |
| wbtc_v21 | 2026-11 | end | 34.37 | 4.25 | -53.55 | 0.84 | -14.56 | -15.45 | -1.36 | -17.25 | -18.30 | 1/32 | -15.71 | -16.77 | -2.20 | -3.58 | -0.26 |
| wbtc_v21 | 2026-12 | end | 4.37 | 2.62 | -27.53 | 0.36 | -8.56 | -4.72 | 0.18 | -23.67 | -13.06 | 1/32 | -23.67 | -13.06 | -0.70 | -1.94 | 0.17 |
| cbbtc_v21 | 2025-10 | 30d | 30.00 | 0.10 | -5.20 | 0.35 | 0.84 | 1.00 | -0.49 | 2.42 | 2.86 | 17/32 | 1.04 | 1.48 | -1.41 | 0.60 | 0.07 |
| cbbtc_v21 | 2025-10 | 90d | 90.00 | 1.03 | -26.82 | 0.87 | 2.12 | 1.05 | -0.85 | 2.42 | 1.21 | 14/32 | 2.42 | 1.21 | -1.39 | -0.22 | -0.20 |
| cbbtc_v21 | 2025-10 | end | 430.37 | 2.69 | -91.97 | 3.93 | -13.22 | -16.17 | -1.03 | -3.37 | -4.12 | 9/32 | -2.05 | -2.80 | -1.29 | -1.83 | -0.11 |
| cbbtc_v21 | 2025-11 | 30d | 30.00 | 1.46 | -19.29 | 0.32 | 0.83 | -0.41 | -1.07 | 2.61 | -1.29 | 10/32 | 2.45 | -1.46 | -1.86 | -0.64 | -0.36 |
| cbbtc_v21 | 2025-11 | 90d | 90.00 | 1.28 | -25.73 | 0.65 | 1.64 | 0.31 | 0.24 | 2.54 | 0.47 | 10/32 | 2.54 | 0.47 | -0.86 | -0.38 | 0.13 |
| cbbtc_v21 | 2025-11 | end | 399.37 | 2.71 | -87.92 | 3.57 | -13.25 | -16.51 | -1.36 | -3.71 | -4.62 | 6/32 | -2.40 | -3.31 | -1.78 | -1.85 | -0.12 |
| cbbtc_v21 | 2025-12 | 30d | 30.00 | 0.03 | -2.07 | 0.20 | 0.89 | 1.08 | 0.42 | 4.45 | 5.43 | 32/32 | 3.30 | 4.28 | -0.37 | 0.96 | 0.29 |
| cbbtc_v21 | 2025-12 | 90d | 90.00 | 1.32 | -29.64 | 0.83 | -3.24 | -5.13 | -0.14 | -3.89 | -6.16 | 4/32 | -3.89 | -6.16 | -0.97 | -0.42 | 0.14 |
| cbbtc_v21 | 2025-12 | end | 369.37 | 1.81 | -68.58 | 3.25 | -10.95 | -13.29 | -1.72 | -3.37 | -4.09 | 7/32 | -2.89 | -3.61 | -1.69 | -1.00 | -0.44 |
| cbbtc_v21 | 2026-01 | 30d | 30.00 | 0.13 | -3.91 | 0.14 | 0.29 | -0.39 | -2.04 | 2.01 | -2.68 | 11/32 | 0.84 | -3.84 | -2.72 | 0.78 | -0.24 |
| cbbtc_v21 | 2026-01 | 90d | 90.00 | 0.85 | -24.83 | 0.91 | -2.22 | -4.96 | -1.02 | -2.45 | -5.45 | 5/32 | -2.75 | -5.76 | -1.64 | 0.03 | -0.15 |
| cbbtc_v21 | 2026-01 | end | 338.37 | 1.76 | -65.53 | 3.05 | -11.36 | -13.88 | -0.43 | -3.73 | -4.55 | 5/32 | -3.35 | -4.18 | -0.86 | -0.97 | 0.01 |
| cbbtc_v21 | 2026-02 | 30d | 30.00 | 0.50 | -13.80 | 0.48 | -2.07 | 1.56 | -0.32 | -4.35 | 3.28 | 20/32 | -5.04 | 2.59 | -1.13 | 0.37 | 0.04 |
| cbbtc_v21 | 2026-02 | 90d | 90.00 | 0.00 | -1.07 | 0.92 | 2.25 | 3.80 | -1.77 | 2.46 | 4.15 | 31/32 | 1.36 | 3.05 | -2.27 | 0.84 | -0.37 |
| cbbtc_v21 | 2026-02 | end | 307.37 | 1.33 | -55.28 | 2.87 | -9.39 | -9.25 | -0.18 | -3.28 | -3.23 | 5/32 | -3.32 | -3.27 | -0.76 | -0.56 | 0.10 |
| cbbtc_v21 | 2026-03 | 30d | 30.00 | 0.00065 | -0.37 | 0.26 | 1.02 | 1.30 | -1.33 | 3.85 | 4.89 | 30/32 | 2.63 | 3.67 | -2.00 | 0.91 | -0.10 |
| cbbtc_v21 | 2026-03 | 90d | 90.00 | 0.17 | 9.00 | 0.59 | 5.27 | 1.83 | -1.36 | 8.87 | 3.08 | 20/32 | 7.94 | 2.14 | -2.02 | 0.63 | -0.15 |
| cbbtc_v21 | 2026-03 | end | 279.37 | 0.78 | -38.97 | 2.42 | -4.93 | -9.05 | -1.54 | -2.04 | -3.74 | 8/32 | -2.71 | -4.42 | -1.97 | -0.05 | -0.20 |
| cbbtc_v21 | 2026-04 | 30d | 30.00 | 0.78 | 10.73 | 0.19 | 3.04 | 0.57 | 0.31 | 16.38 | 3.09 | 15/32 | 16.38 | 3.09 | -0.54 | -0.07 | 0.22 |
| cbbtc_v21 | 2026-04 | 90d | 90.00 | 0.34 | -12.95 | 0.62 | 4.88 | -3.48 | -0.08 | 7.90 | -5.64 | 3/32 | 7.14 | -6.40 | -0.85 | 0.43 | 0.21 |
| cbbtc_v21 | 2026-04 | end | 248.37 | 0.98 | -40.98 | 2.14 | -6.79 | -10.66 | 0.89 | -3.17 | -4.98 | 2/32 | -3.77 | -5.58 | -0.06 | -0.27 | 0.49 |
| cbbtc_v21 | 2026-05 | 30d | 30.00 | 0.10 | -3.27 | 0.13 | 0.54 | -0.06 | 0.20 | 4.10 | -0.48 | 7/32 | 2.90 | -1.68 | -0.77 | 0.58 | 0.19 |
| cbbtc_v21 | 2026-05 | 90d | 90.00 | 0.69 | -17.64 | 0.56 | 2.04 | -2.52 | -2.07 | 3.64 | -4.49 | 10/32 | 3.17 | -4.95 | -2.76 | 0.12 | -0.12 |
| cbbtc_v21 | 2026-05 | end | 218.37 | 1.71 | -51.75 | 1.96 | -11.20 | -12.51 | -1.01 | -5.73 | -6.40 | 4/32 | -5.68 | -6.35 | -1.70 | -0.99 | 0.11 |
| cbbtc_v21 | 2026-06 | 30d | 30.00 | 2.16 | -22.87 | 0.30 | 0.68 | -3.00 | -0.83 | 2.26 | -9.94 | 3/32 | 2.26 | -9.94 | -1.70 | -1.30 | 0.06 |
| cbbtc_v21 | 2026-06 | 90d | 90.00 | 0.08 | 6.03 | 0.58 | 1.24 | 0.32 | -1.22 | 2.14 | 0.56 | 14/32 | 0.11 | -1.47 | -1.91 | 0.78 | -0.14 |
| cbbtc_v21 | 2026-06 | end | 187.37 | 1.60 | -48.21 | 1.82 | -11.35 | -12.85 | -0.90 | -6.24 | -7.06 | 3/32 | -6.52 | -7.34 | -1.28 | -0.87 | -0.17 |
| cbbtc_v21 | 2026-07 | 30d | 30.00 | 0.97 | 9.97 | 0.13 | 0.40 | 0.41 | 0.39 | 3.14 | 3.20 | 18/32 | 3.14 | 3.20 | -0.36 | -0.11 | 0.06 |
| cbbtc_v21 | 2026-07 | 90d | 90.00 | 3.53 | 35.40 | 0.44 | -1.88 | -4.49 | -0.38 | -4.22 | -10.12 | 4/32 | -4.22 | -10.12 | -1.05 | -2.70 | -0.13 |
| cbbtc_v21 | 2026-07 | end | 157.37 | 0.53 | -25.36 | 1.52 | -10.61 | -5.95 | -1.25 | -6.99 | -3.92 | 8/32 | -8.27 | -5.20 | -1.55 | 0.15 | -0.27 |
| cbbtc_v21 | 2026-08 | 30d | 30.00 | 3.72 | 21.07 | 0.15 | -0.97 | -2.97 | 0.14 | -6.50 | -19.88 | 1/32 | -6.85 | -20.23 | -0.68 | -2.88 | 0.15 |
| cbbtc_v21 | 2026-08 | 90d | 90.00 | 1.19 | 21.69 | 0.50 | 0.30 | -2.57 | -1.15 | 0.61 | -5.17 | 6/32 | 0.39 | -5.39 | -1.94 | -0.42 | -0.00 |
| cbbtc_v21 | 2026-08 | end | 126.37 | 0.95 | -32.41 | 1.39 | -11.66 | -3.10 | -1.39 | -8.41 | -2.24 | 9/32 | -9.27 | -3.09 | -2.03 | -0.28 | 0.01 |
| cbbtc_v21 | 2026-09 | 30d | 30.00 | 0.28 | 6.15 | 0.17 | -0.27 | 0.10 | 1.73 | -1.61 | 0.61 | 7/32 | -2.34 | -0.11 | 0.90 | 0.44 | 0.20 |
| cbbtc_v21 | 2026-09 | 90d | 90.00 | 1.07 | -26.79 | 0.84 | -3.03 | -3.59 | 2.07 | -3.60 | -4.27 | 0/32 | -3.62 | -4.29 | 1.17 | -0.44 | 0.41 |
| cbbtc_v21 | 2026-09 | end | 95.37 | 3.04 | -54.69 | 1.23 | -13.43 | -14.29 | 1.62 | -10.90 | -11.60 | 0/32 | -9.76 | -10.46 | 0.62 | -2.36 | 0.49 |
| cbbtc_v21 | 2026-10 | 30d | 30.00 | 0.38 | -7.81 | 0.20 | 1.81 | 0.70 | 0.40 | 9.11 | 3.53 | 21/32 | 8.53 | 2.95 | -0.47 | 0.32 | 0.11 |
| cbbtc_v21 | 2026-10 | end | 65.37 | 4.36 | -60.87 | 1.06 | -14.06 | -15.63 | 0.41 | -13.23 | -14.71 | 0/32 | -11.35 | -12.82 | -0.50 | -3.66 | 0.15 |
| cbbtc_v21 | 2026-11 | 30d | 30.00 | 1.77 | -26.18 | 0.48 | -4.83 | -4.97 | -0.50 | -9.98 | -10.27 | 3/32 | -9.98 | -10.27 | -1.43 | -1.20 | -0.09 |
| cbbtc_v21 | 2026-11 | end | 34.37 | 4.13 | -53.36 | 0.86 | -14.92 | -15.36 | -1.16 | -17.31 | -17.82 | 1/32 | -15.88 | -16.38 | -1.93 | -3.47 | -0.27 |
| cbbtc_v21 | 2026-12 | end | 4.37 | 2.44 | -27.18 | 0.38 | -8.35 | -4.58 | -0.02 | -22.07 | -12.09 | 1/32 | -22.07 | -12.09 | -0.94 | -1.77 | 0.17 |
| tbtc_v21 | 2025-10 | 30d | 30.00 | 0.09 | -5.08 | 0.35 | 0.40 | 0.99 | -0.38 | 1.13 | 2.82 | 17/32 | -0.25 | 1.45 | -1.27 | 0.60 | 0.08 |
| tbtc_v21 | 2025-10 | 90d | 90.00 | 1.02 | -26.74 | 0.88 | 0.95 | 1.19 | -0.74 | 1.08 | 1.36 | 15/32 | 1.08 | 1.35 | -1.33 | -0.23 | -0.17 |
| tbtc_v21 | 2025-10 | end | 430.37 | 2.67 | -91.99 | 3.97 | -4.77 | -16.17 | -0.90 | -1.20 | -4.08 | 7/32 | 0.10 | -2.78 | -1.07 | -1.82 | -0.13 |
| tbtc_v21 | 2025-11 | 30d | 30.00 | 1.47 | -19.36 | 0.32 | -0.50 | -0.51 | -1.10 | -1.56 | -1.60 | 9/32 | -1.66 | -1.70 | -1.88 | -0.67 | -0.36 |
| tbtc_v21 | 2025-11 | 90d | 90.00 | 1.27 | -25.59 | 0.65 | 0.95 | 0.34 | 0.43 | 1.47 | 0.52 | 9/32 | 1.47 | 0.52 | -0.68 | -0.39 | 0.12 |
| tbtc_v21 | 2025-11 | end | 399.37 | 2.69 | -88.02 | 3.61 | -4.37 | -16.52 | -1.21 | -1.21 | -4.58 | 4/32 | 0.09 | -3.29 | -1.63 | -1.84 | -0.13 |
| tbtc_v21 | 2025-12 | 30d | 30.00 | 0.02 | -1.99 | 0.20 | 1.47 | 1.05 | 0.54 | 7.38 | 5.26 | 32/32 | 6.37 | 4.26 | -0.29 | 0.93 | 0.32 |
| tbtc_v21 | 2025-12 | 90d | 90.00 | 1.29 | -29.48 | 0.84 | -2.28 | -5.08 | -0.10 | -2.71 | -6.05 | 3/32 | -2.71 | -6.05 | -0.98 | -0.41 | 0.15 |
| tbtc_v21 | 2025-12 | end | 369.37 | 1.79 | -68.60 | 3.29 | -0.72 | -13.30 | -1.57 | -0.22 | -4.05 | 7/32 | 0.25 | -3.58 | -1.54 | -0.99 | -0.39 |
| tbtc_v21 | 2026-01 | 30d | 30.00 | 0.13 | -3.91 | 0.14 | 0.35 | -0.34 | -2.05 | 2.41 | -2.34 | 13/32 | 1.24 | -3.50 | -2.75 | 0.77 | -0.24 |
| tbtc_v21 | 2026-01 | 90d | 90.00 | 0.84 | -24.78 | 0.92 | -1.87 | -4.87 | -0.77 | -2.04 | -5.31 | 5/32 | -2.35 | -5.62 | -1.29 | 0.03 | -0.16 |
| tbtc_v21 | 2026-01 | end | 338.37 | 1.75 | -65.75 | 3.09 | -1.75 | -13.88 | -0.76 | -0.57 | -4.50 | 4/32 | -0.20 | -4.13 | -1.16 | -0.97 | 0.01 |
| tbtc_v21 | 2026-02 | 30d | 30.00 | 0.50 | -13.85 | 0.48 | -1.95 | 1.56 | -0.68 | -4.09 | 3.28 | 20/32 | -4.78 | 2.58 | -1.47 | 0.36 | 0.05 |
| tbtc_v21 | 2026-02 | 90d | 90.00 | 0.00 | -1.03 | 0.92 | 2.08 | 3.81 | -2.20 | 2.27 | 4.16 | 30/32 | 1.17 | 3.06 | -2.73 | 0.84 | -0.37 |
| tbtc_v21 | 2026-02 | end | 307.37 | 1.33 | -55.48 | 2.89 | 0.01 | -9.17 | -0.27 | 0.00 | -3.17 | 5/32 | -0.04 | -3.21 | -0.89 | -0.57 | 0.11 |
| tbtc_v21 | 2026-03 | 30d | 30.00 | 0.00038 | -0.28 | 0.26 | 1.01 | 1.29 | -1.35 | 3.81 | 4.87 | 30/32 | 2.59 | 3.65 | -2.02 | 0.90 | -0.10 |
| tbtc_v21 | 2026-03 | 90d | 90.00 | 0.17 | 9.06 | 0.60 | 4.88 | 1.83 | -1.33 | 8.19 | 3.07 | 21/32 | 7.27 | 2.14 | -1.99 | 0.62 | -0.15 |
| tbtc_v21 | 2026-03 | end | 279.37 | 0.78 | -39.14 | 2.45 | 4.33 | -9.09 | -1.36 | 1.77 | -3.71 | 7/32 | 1.10 | -4.38 | -1.85 | -0.06 | -0.19 |
| tbtc_v21 | 2026-04 | 30d | 30.00 | 0.76 | 10.67 | 0.19 | 2.76 | 0.56 | 0.20 | 14.82 | 2.99 | 17/32 | 14.82 | 2.99 | -0.62 | -0.07 | 0.21 |
| tbtc_v21 | 2026-04 | 90d | 90.00 | 0.34 | -12.99 | 0.62 | 4.54 | -3.43 | -0.11 | 7.35 | -5.56 | 3/32 | 6.59 | -6.32 | -0.87 | 0.42 | 0.21 |
| tbtc_v21 | 2026-04 | end | 248.37 | 0.98 | -41.24 | 2.17 | 2.49 | -10.64 | 0.78 | 1.15 | -4.91 | 4/32 | 0.56 | -5.50 | -0.07 | -0.27 | 0.39 |
| tbtc_v21 | 2026-05 | 30d | 30.00 | 0.10 | -3.23 | 0.13 | 0.47 | -0.02 | 0.09 | 3.49 | -0.18 | 9/32 | 2.29 | -1.37 | -0.92 | 0.59 | 0.16 |
| tbtc_v21 | 2026-05 | 90d | 90.00 | 0.69 | -17.67 | 0.56 | 2.03 | -2.47 | -1.97 | 3.60 | -4.39 | 10/32 | 3.15 | -4.84 | -2.67 | 0.12 | -0.13 |
| tbtc_v21 | 2026-05 | end | 218.37 | 1.70 | -51.94 | 1.98 | -1.63 | -12.55 | -1.00 | -0.82 | -6.33 | 5/32 | -0.78 | -6.29 | -1.66 | -0.98 | 0.05 |
| tbtc_v21 | 2026-06 | 30d | 30.00 | 2.16 | -22.87 | 0.30 | 0.71 | -2.97 | -0.65 | 2.35 | -9.81 | 2/32 | 2.35 | -9.81 | -1.53 | -1.30 | 0.08 |
| tbtc_v21 | 2026-06 | 90d | 90.00 | 0.08 | 6.02 | 0.58 | 0.80 | 0.38 | -1.02 | 1.39 | 0.66 | 13/32 | -0.64 | -1.37 | -1.73 | 0.78 | -0.12 |
| tbtc_v21 | 2026-06 | end | 187.37 | 1.59 | -48.44 | 1.85 | -1.72 | -12.89 | -0.47 | -0.93 | -6.98 | 3/32 | -1.20 | -7.25 | -0.98 | -0.87 | -0.02 |
| tbtc_v21 | 2026-07 | 30d | 30.00 | 0.96 | 9.92 | 0.13 | 0.43 | 0.42 | 0.20 | 3.36 | 3.27 | 19/32 | 3.36 | 3.27 | -0.57 | -0.10 | 0.04 |
| tbtc_v21 | 2026-07 | 90d | 90.00 | 3.52 | 35.38 | 0.44 | -2.71 | -4.66 | -0.39 | -6.11 | -10.49 | 4/32 | -6.11 | -10.49 | -1.07 | -2.69 | -0.14 |
| tbtc_v21 | 2026-07 | end | 157.37 | 0.53 | -25.60 | 1.54 | -0.99 | -5.36 | -1.88 | -0.64 | -3.47 | 10/32 | -1.90 | -4.73 | -2.12 | 0.14 | -0.39 |
| tbtc_v21 | 2026-08 | 30d | 30.00 | 3.72 | 21.08 | 0.15 | -1.45 | -2.85 | 0.29 | -9.67 | -19.06 | 1/32 | -10.02 | -19.40 | -0.55 | -2.88 | 0.18 |
| tbtc_v21 | 2026-08 | 90d | 90.00 | 1.20 | 21.78 | 0.50 | -0.39 | -2.46 | -0.97 | -0.79 | -4.96 | 6/32 | -1.00 | -5.16 | -1.77 | -0.44 | 0.01 |
| tbtc_v21 | 2026-08 | end | 126.37 | 0.94 | -32.61 | 1.41 | -2.07 | -3.33 | -0.89 | -1.46 | -2.36 | 8/32 | -2.31 | -3.20 | -1.59 | -0.29 | 0.02 |
| tbtc_v21 | 2026-09 | 30d | 30.00 | 0.28 | 6.17 | 0.17 | -0.64 | 0.06 | 1.77 | -3.81 | 0.33 | 7/32 | -4.52 | -0.38 | 0.94 | 0.44 | 0.21 |
| tbtc_v21 | 2026-09 | 90d | 90.00 | 1.06 | -26.98 | 0.86 | 2.79 | -3.58 | 2.05 | 3.26 | -4.18 | 0/32 | 3.23 | -4.21 | 1.12 | -0.44 | 0.42 |
| tbtc_v21 | 2026-09 | end | 95.37 | 3.00 | -54.90 | 1.26 | -3.34 | -14.32 | 1.69 | -2.66 | -11.38 | 1/32 | -1.52 | -10.25 | 0.63 | -2.33 | 0.47 |
| tbtc_v21 | 2026-10 | 30d | 30.00 | 0.37 | -7.70 | 0.20 | 2.05 | 0.73 | 0.42 | 10.34 | 3.66 | 22/32 | 9.75 | 3.08 | -0.42 | 0.32 | 0.09 |
| tbtc_v21 | 2026-10 | end | 65.37 | 4.29 | -61.10 | 1.09 | -3.61 | -15.66 | 0.54 | -3.32 | -14.38 | 1/32 | -1.45 | -12.52 | -0.35 | -3.60 | 0.16 |
| tbtc_v21 | 2026-11 | 30d | 30.00 | 1.75 | -26.43 | 0.50 | 1.34 | -5.03 | -1.00 | 2.69 | -10.10 | 2/32 | 2.69 | -10.10 | -1.86 | -1.17 | -0.09 |
| tbtc_v21 | 2026-11 | end | 34.37 | 4.05 | -53.67 | 0.89 | -4.68 | -15.49 | -1.35 | -5.26 | -17.43 | 1/32 | -3.79 | -15.96 | -2.14 | -3.40 | -0.23 |
| tbtc_v21 | 2026-12 | end | 4.37 | 2.38 | -27.24 | 0.39 | -4.25 | -4.65 | -0.63 | -10.91 | -11.92 | 4/32 | -10.91 | -11.92 | -1.53 | -1.74 | 0.04 |
| wbtc_v3 | 2026-06 | 30d | 30.00 | 2.13 | -22.71 | 0.30 | -0.89 | -0.17 | -0.07 | -2.94 | -0.57 | 6/32 | -2.94 | -0.57 | -0.94 | -1.30 | 0.08 |
| wbtc_v3 | 2026-06 | 90d | 90.00 | 0.08 | 6.19 | 0.58 | -0.29 | -0.29 | -0.06 | -0.50 | -0.50 | 7/32 | -2.51 | -2.50 | -0.75 | 0.77 | -0.11 |
| wbtc_v3 | 2026-06 | end | 187.37 | 1.61 | -48.24 | 1.80 | -6.49 | -6.32 | 0.04 | -3.60 | -3.51 | 1/32 | -3.88 | -3.78 | -0.38 | -0.88 | -0.11 |
| wbtc_v3 | 2026-07 | 30d | 30.00 | 0.99 | 10.05 | 0.13 | 0.72 | 0.05 | 0.30 | 5.64 | 0.37 | 11/32 | 5.64 | 0.37 | -0.48 | -0.15 | 0.05 |
| wbtc_v3 | 2026-07 | 90d | 90.00 | 3.53 | 35.43 | 0.44 | -2.07 | -3.03 | -0.03 | -4.66 | -6.82 | 0/32 | -4.66 | -6.82 | -0.71 | -2.69 | -0.13 |
| wbtc_v3 | 2026-07 | end | 157.37 | 0.54 | -25.55 | 1.50 | -4.18 | -5.65 | -1.09 | -2.79 | -3.77 | 6/32 | -4.07 | -5.05 | -1.34 | 0.15 | -0.30 |
| wbtc_v3 | 2026-08 | 30d | 30.00 | 3.69 | 20.99 | 0.15 | -1.29 | -1.39 | 0.19 | -8.65 | -9.34 | 0/32 | -9.01 | -9.69 | -0.65 | -2.71 | 0.18 |
| wbtc_v3 | 2026-08 | 90d | 90.00 | 1.17 | 21.51 | 0.50 | -0.48 | -0.81 | -0.37 | -0.97 | -1.64 | 7/32 | -1.20 | -1.87 | -1.17 | -0.40 | 0.04 |
| wbtc_v3 | 2026-08 | end | 126.37 | 0.98 | -32.69 | 1.37 | -5.55 | -5.36 | -0.93 | -4.06 | -3.92 | 5/32 | -4.91 | -4.77 | -1.54 | -0.31 | 3.9e-05 |
| wbtc_v3 | 2026-09 | 30d | 30.00 | 0.29 | 6.22 | 0.17 | -0.50 | 0.09 | 0.91 | -2.94 | 0.51 | 5/32 | -3.66 | -0.20 | 0.08 | 0.44 | 0.21 |
| wbtc_v3 | 2026-09 | 90d | 90.00 | 1.05 | -26.57 | 0.84 | 0.20 | -2.74 | 0.94 | 0.24 | -3.26 | 1/32 | 0.21 | -3.29 | 0.10 | -0.42 | 0.42 |
| wbtc_v3 | 2026-09 | end | 95.37 | 3.10 | -54.85 | 1.21 | -7.02 | -11.78 | 0.58 | -5.79 | -9.70 | 0/32 | -4.61 | -8.53 | -0.35 | -2.42 | 0.46 |
| wbtc_v3 | 2026-10 | 30d | 30.00 | 0.39 | -7.86 | 0.20 | 1.52 | 0.28 | 0.08 | 7.62 | 1.39 | 22/32 | 6.95 | 0.72 | -0.76 | 0.28 | 0.10 |
| wbtc_v3 | 2026-10 | end | 65.37 | 4.47 | -61.10 | 1.04 | -7.45 | -12.82 | 0.07 | -7.13 | -12.28 | 0/32 | -5.19 | -10.33 | -0.83 | -3.78 | 0.15 |
| wbtc_v3 | 2026-11 | 30d | 30.00 | 1.75 | -26.02 | 0.48 | -0.92 | -3.27 | -0.35 | -1.91 | -6.77 | 1/32 | -1.91 | -6.77 | -1.33 | -1.18 | -0.09 |
| wbtc_v3 | 2026-11 | end | 34.37 | 4.25 | -53.55 | 0.84 | -7.97 | -12.10 | -1.28 | -9.44 | -14.33 | 0/32 | -7.90 | -12.80 | -2.13 | -3.60 | -0.28 |
| wbtc_v3 | 2026-12 | end | 4.37 | 2.62 | -27.53 | 0.36 | -5.29 | -3.04 | -0.14 | -14.62 | -8.41 | 2/32 | -14.62 | -8.41 | -1.02 | -1.97 | 0.14 |
| cbbtc_v3 | 2026-06 | 30d | 30.00 | 2.16 | -22.87 | 0.30 | -1.36 | -0.77 | -0.07 | -4.51 | -2.55 | 2/32 | -4.51 | -2.55 | -0.94 | -1.33 | 0.08 |
| cbbtc_v3 | 2026-06 | 90d | 90.00 | 0.08 | 6.03 | 0.58 | 0.46 | -0.54 | -0.10 | 0.80 | -0.92 | 8/32 | -1.23 | -2.95 | -0.79 | 0.79 | -0.12 |
| cbbtc_v3 | 2026-06 | end | 187.37 | 1.60 | -48.21 | 1.82 | -9.35 | -1.18 | -0.38 | -5.14 | -0.65 | 7/32 | -5.41 | -0.93 | -0.76 | -0.86 | -0.15 |
| cbbtc_v3 | 2026-07 | 30d | 30.00 | 0.97 | 9.97 | 0.13 | 1.14 | 0.05 | 0.30 | 8.96 | 0.40 | 12/32 | 8.96 | 0.40 | -0.45 | -0.14 | 0.05 |
| cbbtc_v3 | 2026-07 | 90d | 90.00 | 3.53 | 35.40 | 0.44 | 0.24 | -3.04 | 0.01 | 0.55 | -6.85 | 0/32 | 0.55 | -6.85 | -0.67 | -2.68 | -0.13 |
| cbbtc_v3 | 2026-07 | end | 157.37 | 0.53 | -25.36 | 1.52 | -6.56 | 0.55 | -0.97 | -4.32 | 0.36 | 14/32 | -5.60 | -0.91 | -1.27 | 0.16 | -0.26 |
| cbbtc_v3 | 2026-08 | 30d | 30.00 | 3.72 | 21.07 | 0.15 | -0.56 | -1.52 | 0.23 | -3.78 | -10.18 | 0/32 | -4.13 | -10.54 | -0.59 | -2.77 | 0.18 |
| cbbtc_v3 | 2026-08 | 90d | 90.00 | 1.19 | 21.69 | 0.50 | 0.30 | -0.89 | -0.52 | 0.60 | -1.80 | 5/32 | 0.38 | -2.02 | -1.30 | -0.42 | 0.03 |
| cbbtc_v3 | 2026-08 | end | 126.37 | 0.95 | -32.41 | 1.39 | -8.35 | -1.75 | -0.70 | -6.02 | -1.26 | 7/32 | -6.88 | -2.12 | -1.34 | -0.28 | 0.01 |
| cbbtc_v3 | 2026-09 | 30d | 30.00 | 0.28 | 6.15 | 0.17 | 0.60 | 0.09 | 0.87 | 3.52 | 0.55 | 5/32 | 2.80 | -0.17 | 0.03 | 0.45 | 0.21 |
| cbbtc_v3 | 2026-09 | 90d | 90.00 | 1.07 | -26.79 | 0.84 | -2.19 | -2.84 | 0.96 | -2.60 | -3.37 | 1/32 | -2.62 | -3.39 | 0.07 | -0.44 | 0.42 |
| cbbtc_v3 | 2026-09 | end | 95.37 | 3.04 | -54.69 | 1.23 | -10.64 | -11.69 | 0.42 | -8.64 | -9.49 | 0/32 | -7.50 | -8.34 | -0.57 | -2.36 | 0.49 |
| cbbtc_v3 | 2026-10 | 30d | 30.00 | 0.38 | -7.81 | 0.20 | 0.29 | 0.27 | 0.08 | 1.46 | 1.38 | 23/32 | 0.88 | 0.80 | -0.78 | 0.28 | 0.12 |
| cbbtc_v3 | 2026-10 | end | 65.37 | 4.36 | -60.87 | 1.06 | -12.16 | -12.81 | 0.11 | -11.44 | -12.06 | 0/32 | -9.55 | -10.17 | -0.81 | -3.67 | 0.14 |
| cbbtc_v3 | 2026-11 | 30d | 30.00 | 1.77 | -26.18 | 0.48 | -3.27 | -3.35 | -0.47 | -6.76 | -6.93 | 2/32 | -6.76 | -6.93 | -1.40 | -1.20 | -0.11 |
| cbbtc_v3 | 2026-11 | end | 34.37 | 4.13 | -53.36 | 0.86 | -11.49 | -11.93 | -1.35 | -13.32 | -13.84 | 1/32 | -11.89 | -12.41 | -2.12 | -3.49 | -0.30 |
| cbbtc_v3 | 2026-12 | end | 4.37 | 2.44 | -27.18 | 0.38 | -6.47 | -2.71 | -0.37 | -17.10 | -7.17 | 3/32 | -17.10 | -7.17 | -1.29 | -1.81 | 0.13 |
| tbtc_v3 | 2026-06 | 30d | 30.00 | 2.16 | -22.87 | 0.30 | -1.48 | -0.18 | -0.04 | -4.90 | -0.58 | 6/32 | -4.90 | -0.58 | -0.92 | -1.34 | 0.10 |
| tbtc_v3 | 2026-06 | 90d | 90.00 | 0.08 | 6.02 | 0.58 | -0.33 | -0.52 | -0.08 | -0.56 | -0.90 | 8/32 | -2.58 | -2.92 | -0.78 | 0.78 | -0.10 |
| tbtc_v3 | 2026-06 | end | 187.37 | 1.59 | -48.44 | 1.85 | -7.10 | -6.78 | 0.14 | -3.85 | -3.67 | 0/32 | -4.12 | -3.94 | -0.37 | -0.86 | 0.01 |
| tbtc_v3 | 2026-07 | 30d | 30.00 | 0.96 | 9.92 | 0.13 | 1.25 | 0.05 | 0.31 | 9.78 | 0.40 | 12/32 | 9.78 | 0.40 | -0.46 | -0.13 | 0.04 |
| tbtc_v3 | 2026-07 | 90d | 90.00 | 3.52 | 35.38 | 0.44 | -1.52 | -3.07 | 0.01 | -3.42 | -6.91 | 0/32 | -3.42 | -6.91 | -0.67 | -2.67 | -0.14 |
| tbtc_v3 | 2026-07 | end | 157.37 | 0.53 | -25.60 | 1.54 | -4.19 | 0.52 | -0.95 | -2.71 | 0.34 | 14/32 | -3.97 | -0.92 | -1.19 | 0.16 | -0.38 |
| tbtc_v3 | 2026-08 | 30d | 30.00 | 3.72 | 21.08 | 0.15 | -1.29 | -1.52 | 0.25 | -8.63 | -10.19 | 0/32 | -8.98 | -10.53 | -0.59 | -2.77 | 0.21 |
| tbtc_v3 | 2026-08 | 90d | 90.00 | 1.20 | 21.78 | 0.50 | -0.62 | -0.91 | -0.35 | -1.25 | -1.83 | 6/32 | -1.46 | -2.04 | -1.15 | -0.43 | 0.04 |
| tbtc_v3 | 2026-08 | end | 126.37 | 0.94 | -32.61 | 1.41 | -6.08 | -0.21 | -0.45 | -4.31 | -0.15 | 11/32 | -5.15 | -0.99 | -1.15 | -0.27 | 0.04 |
| tbtc_v3 | 2026-09 | 30d | 30.00 | 0.28 | 6.17 | 0.17 | -0.50 | 0.08 | 0.92 | -2.93 | 0.47 | 4/32 | -3.64 | -0.24 | 0.10 | 0.44 | 0.22 |
| tbtc_v3 | 2026-09 | 90d | 90.00 | 1.06 | -26.98 | 0.86 | -0.12 | -2.70 | 0.84 | -0.14 | -3.15 | 0/32 | -0.16 | -3.17 | -0.09 | -0.43 | 0.43 |
| tbtc_v3 | 2026-09 | end | 95.37 | 3.00 | -54.90 | 1.26 | -7.58 | -11.66 | 0.43 | -6.02 | -9.27 | 1/32 | -4.89 | -8.14 | -0.63 | -2.32 | 0.48 |
| tbtc_v3 | 2026-10 | 30d | 30.00 | 0.37 | -7.70 | 0.20 | 1.38 | 0.28 | 0.10 | 6.94 | 1.39 | 22/32 | 6.35 | 0.80 | -0.74 | 0.29 | 0.10 |
| tbtc_v3 | 2026-10 | end | 65.37 | 4.29 | -61.10 | 1.09 | -8.00 | -11.75 | 0.18 | -7.35 | -10.79 | 1/32 | -5.48 | -8.93 | -0.71 | -3.59 | 0.18 |
| tbtc_v3 | 2026-11 | 30d | 30.00 | 1.75 | -26.43 | 0.50 | -1.12 | -3.34 | -0.40 | -2.25 | -6.71 | 2/32 | -2.25 | -6.71 | -1.26 | -1.16 | -0.08 |
| tbtc_v3 | 2026-11 | end | 34.37 | 4.05 | -53.67 | 0.89 | -8.39 | -12.01 | -1.25 | -9.45 | -13.52 | 0/32 | -7.98 | -12.05 | -2.04 | -3.39 | -0.22 |
| tbtc_v3 | 2026-12 | end | 4.37 | 2.38 | -27.24 | 0.39 | -5.51 | -2.95 | -0.38 | -14.14 | -7.57 | 3/32 | -14.14 | -7.57 | -1.28 | -1.73 | 0.05 |

btc_usd (same columns): `tables/md/roll_btc_usd.md`, csv `tables/roll_compact_btc_usd.csv`; all measures M1, M3, M4, M5 `tables/roll_table.csv`.

## Caveats, failures and things that look odd (all named)
1. **No crash, no non-convergence, no empty output** in 26,964 tasks (`sim_failures.csv` is empty; every terminal row finite). I did not detect a simulated pool running out of a coin (minisim has no such flag; a state with a non-positive balance would have raised or produced non-finite values). The harness `tests` were not re-run. **Later finding (README.md section 6):** the test suite now has 84 tests and `reproduce.sh` runs them; the test assertions that were vacuous when this record was written (see `review/`) were fixed afterwards.
2. **May26 regime 1 lp_profit_fraction**: the stored state series has reserved_profit_fraction 0.3010101009 from initialisation (the 0.5 is the pre-initialisation deployment value), so R1 uses 0.301; the value 0.5 that was first listed for regime 1 is run as `R1x` in reg1 windows (native fee, both curves).
3. **Native fee for regime 4** (oracle policy, 30-200 bp, rule not ported) is not expressible: the `real` (window-realized flat) fee and the grid stand in; `nat` of R3/R4 (130 flat) is the grid point g130.
4. **Parameter sensitivity is large and not smooth** in the A=5 pool: for example W-life wbtc_v3 wrapper P0 M3 is -2.0 (R1), -4.0 (R2), -2.4 (R3), -3.9 (R4) units; btc_usd R1 +0.3, R3 +1.3, R2/R4 -5.6. The ordering of P0 and chain depends on the parameter set; all four are shown.
5. **Windows differ from the real pool at the start**: the simulated pool starts balanced at the market price with price_scale = price; the real pool did not (z0 table below; first-liquidity windows start from a 154 crvUSD seed deposit with a balanced pool). LP flows are not replayed; normalised forms are compared.
6. **Short windows have small RV/8** and the unit columns blow up: reg2 cbbtc/tbtc (9.4 days, RV/8 = 0.0004) and reg4; read the pct columns in `comparison_long`/`regime_table.csv` next to them. For P3/P4 a 7 d block in a 9-21 day window is 2-3 blocks; in a 13.6 d window (reg4) it is degenerate.
7. **crvUSD/USD**: z0 for the btc_usd driver includes the crvUSD/USD offset (the pool numeraire is crvUSD, the price series USD), constant over a window start; the wrapper series carries the crvUSD quote noise described in `market/README.md` (about 30% of its 12-second returns are exactly zero).
8. **Definitions that differ between the two sides**: turnover (chain: sum volume/pool value before each swap; simulator: notional/V_end), fee income (simulator proxy only), price_scale moves (chain: swaps only; the simulator counts kept moves after trades and hourly calls; `n_moves_blocks` also in csv), M2 normalisation (above), `donations` only on the chain side and in the `|don` arm.
9. **W-roll** uses the regime parameter set in force at the window start for May26 pools, although 90 d and to-end windows cross regimes; fee = realized flat fee of the window; no P2..P5. Windows ending after the market end are not run for the 30 d / 90 d horizons.
10. The on-chain tables rest on the earlier integer replay (the caveats 1 to 12 in section 8 of `onchain/README.md` apply); state times are block timestamps; the first and last day partial.
11. Legacy pools serve two LT generations on one pool address; flows are not split.
12. The A=5/A=9 P4 profiles are noisy (net move changes with sign flips); the P3/P4 tables show means and sds of (arm - P0) over 16 seeds only.
13. The legacy chain curves start with an immediate rise of about 1.5 log % in M1/M2 on the first day (first hours of a pool seeded with 2,970 LP shares and a few BTC-thousandths; see `onchain_daily_series.parquet`), which the simulator (balanced start, steady flow) does not have; it is part of every legacy chain-minus-simulator total.
14. Chain `lnM5_best` uses the rule that is best on the chain path's price series; the simulator P1/P2/P5 paths each use their own best rule.
