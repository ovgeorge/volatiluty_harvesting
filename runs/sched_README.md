# Parameter-schedule runs: one run per pool that carries pool state through the parameter changes


> **Correction, 12 December 2026.** The patch described below originally applied the `lp_profit_fraction` in force to the pool's whole profit history. The contract of the May 2026 pools instead raises its floor by the fraction in force at each profit increment. The patch now carries the floor across a change of fraction (`lpf_floor_offset` in `minisim.cpp`), the two tests of the rule were rewritten, and all runs were repeated. Legacy configurations (constant fraction) are unchanged to the last digit. For the May 2026 configurations the end values moved (re-peg loss up by 0.7 to 0.8 points on BTC/USD with daily donations); numbers quoted in the text below for those configurations are from before the correction where they differ from `runs/tables/`. README.md section 3.2 has the current values.

## How to read this document

**What it is.** The record of the parameter-schedule runs: one simulator run per pool over the pool's whole life, in which the simulator changes its fee, profit share, re-peg step cap and donation rate on the dates the real pool changed them, carrying the pool's state across each change. It was written around 10 December 2026. These are the runs that README.md calls "the simulator" (README.md section 2, with the results in sections 3.1 to 3.4 and the tests in section 6). The older sweep in `runs/README.md` instead holds one parameter set fixed for the whole window.

**Units and signs.** Results are natural-log growth per LP share over the window. Columns named `lnM1` to `lnM5_*` are plain log fractions (multiply by 100 for points); columns ending `_u` are the same divided by RV/8 of the driving price (RV is the sum of squared 12-second log returns). Gains are positive and losses negative. `fee_now`, `lpf_now`, `step_now` and `boost_annual_now` are the parameters in force at that row: fee as a fraction (0.0146 is 146 basis points), profit share, step cap, and donation rate as annual log growth.

**Price series.** Each pool is run on two driving prices: `wrapper` (the pool's wrapper token priced in crvUSD) and `btc_usd` (BTC/USD). README.md uses BTC/USD unless it says otherwise.

| Shorthand here | README.md's words |
|---|---|
| M1 | virtual price growth. Caution: in section 2 (tests) M1 to M10 are the names of the broken-build mutants, not these measures |
| M2 | fee counter growth (`xcp_profit`) |
| M3 | marked gain (pool value at the outside price relative to a fee-less constant-product position) |
| M4 | LP against the 50/50 hold |
| M5 | LP against rebalancing rules (`best` is the rule that does best on that path) |
| HODL | the 50/50 hold (starting basket half crvUSD, half BTC by value, never rebalanced); kept only in column and code names |
| P0, P1 | the real price path, and random signs (every 12-second return keeps its size and gets a random sign; 64 seeds). No other path types are run here |
| v21, v3 | legacy pools (Twocrypto v2.1, A = 9) and May 2026 pools (Twocrypto v3, A = 5); `May26` means the May 2026 pools |
| L | parameter set of the legacy pools (profit share 0.5, no cap on the re-peg step) |
| R1 to R4 | the four periods of the May 2026 pools (four periods, three changes: 17 Aug, 7 Sep, 21 Nov 2026) |
| S | the parameter set of a May 2026 scheduled run: R1 at the start, then the changes of R2, R3, R4 on the real dates |
| life | the pool's window from first liquidity to 5 Dec 2026 08:48 UTC |
| b0 | no donations |
| donflat | donations at one constant annual rate over the whole life (the life's total donation growth spread evenly); the stored `don` configuration of `runs/README.md` is the same |
| dondaily | donations at the real rate of each UTC day. This is the configuration README.md calls "the simulator" |
| cid | configuration id, `A|<fee>|<parameter set>|<donations>`: the pool's own curve, the fee variant (`nat` the pool's native fee schedule, `real` the realised flat fee), the parameter set, and the donation variant |
| `_u` suffix | in units of RV/8 |
| lpf | `lp_profit_fraction`: the share of profit a re-peg must leave in the pool |
| boost, `boost_rate` | the simulator's name for the donation rate (annual log growth of pool value) |
| mutant | a deliberately broken copy of the simulator used to confirm that a test can fail |

Derived data only; no primary data was downloaded or written for these runs (primary data is not part of this repository). No thresholds or pass/fail gates: counts and differences are reported as found.

## 1. Simulator patch `sim/sched-minisim` (diff: `sim/patches/0002-parameter-schedule.patch`, against `sim/patched-minisim`)
New optional per-configuration key `"schedule": [{"t": <unix s>, "fee": {fee model json}, "lp_profit_fraction": x, "adjustment_step": y, "boost_rate": r}, ...]`, entries ascending in `t` (descending input throws), every field optional. An entry is applied at the first data step with `d.t >= t`, before that step's arbitrage trade (entries with `t` before the first row apply at row 0; several due entries apply in order). `fee` replaces the fee model (with its own `boost_rate`); `boost_rate` (annual) alone calls the new `Fee::setBoostRate` on the current model (`(double)annual/(86400*365)`, the same double division as the JSON constructors). Balances, price_scale, xcp_profit, oracle and the `not_adjusted` flag are untouched. Output: for configurations with a `schedule` key four columns are appended after `ln_boost`: `fee_now` (fee at the current balance), `lpf_now`, `step_now`, `boost_annual_now` (local boost rate x 86400 x 365, includes `boost_mul`); configurations without the key produce byte-identical files to `sim/patched-minisim`. Build: `cd sim/sched-minisim && make minisim` (binary sha256 `153f89688f45...`, `runs/logs/sched_sweep_meta_shard*.json`). Always `--threads 1`.

## 2. Tests: `sim/harness/tests/test_schedule.py` (`cd sim && ./py -m pytest harness/tests/test_schedule.py`; 53 passed, `logs/sched_tests_pytest.txt`)
The binary under test can be swapped with `MINISIM_SCHED_BIN`; each test was run against deliberately broken builds (mutants of `sim/sched-minisim`, built in a temporary directory outside the repository, not stored, `logs/sched_tests_break_checks.txt`). Tolerances are derived in the test file (JSON output is `%.19Lg`, relative print rounding 5e-19; long-double eps 1.08e-19); everything else is exact equality.

| test | what it checks | mutant that made it fail |
|---|---|---|
| 1 `test_1_no_schedule_byte_identical` (7 configs x skip 1,7 = 14) | no `schedule` key: file bytes equal to patched-minisim: std_fee, std_fee+boost(mul 2), flat, flat+boost, constant product, cp+boost, A=9 style cap | M1 (parameter columns always written): 14 of 14 fail |
| 2 `test_2_repeated_parameters_identical`, `..._before_first_row_and_unsorted_input_rejected`, `test_2_dense_repeat_entries_carry_not_adjusted_flag` | schedule repeating base parameters (all fields or one kind, entries at first row, last row, neighbours, every 4th row) equals no schedule on all 23 base columns; entry before row 0 equals none; unsorted entries throw; dense entries with `allowed_extra_profit` 1e-5/3e-5 (the `not_adjusted` flag matters) | M2 (boost not divided by year), M10 (fee replacement resets boost), M6 (`not_adjusted` cleared at a switch: only the dense test catches it) |
| 3 `test_3_prefix_equals_unscheduled` (fee, lpf, step, boost, all) and `..._between_grid_times` | rows with t < T equal the unscheduled run exactly; the switch changes the state from T on; T off the grid applies at the first row with t >= T | M3 (applied one step early): 4 fail |
| 4a `test_4a_fee_replaced_*` | constant-product pool: fee charged by each trade recovered from balances before/after (f = 1 - net/gross) equals the old flat fee before T and the new fee after T (flat to flat, flat to std_fee, std_fee to flat; std_fee evaluated by formula at the gross post-trade state and price_scale) | M5 (fee ignored), M3 |
| 4b `test_4b_lpf_rule_after_switch` (0.1 to 0.4, 0.4 to 0.1), `test_4b_lpf_one_freezes_price_scale`, `test_4b_step_cap_after_switch` | every kept re-peg satisfies xcp_real > xcp_profit*lpf + (1-lpf) with the fraction in force (and, in the data, some kept moves would violate the other fraction); lpf = 1 gives zero kept moves after T while the unscheduled run keeps moving; cap 1e-4 after T: every move <= -ln(1-1e-4), before T moves up to the 6e-3 cap occur | M4 (lpf ignored), M7 (step ignored), M3, M9 |
| 4c `test_4c_boost_rate_switch_exact_growth`, `test_4c_boost_alone_keeps_fee_model` | on steps without a trade the per-step balance growth equals 1 + 12 s x (rate/year) of the entry in force, for rates 0.4, 0.02, 0.75, 0 (zero growth exactly); std_fee with boost_mul 3: the rate scales with the reported fee; boost alone keeps the fee model | M2, M8 (boost ignored), M3, M9 |
| 5 `test_5_daily_donation_schedule_sum` | 10 entries with random rates (one is 0): final `ln_boost` equals the independently computed sum of ln(1 + dt r_i) (the C++ operations, bound N x eps x value); equals the exact sum of ln1p within N 2^-64 (rounding of `1 + dt r`, 1e-12 relative per step but 1e-15 in total); the linear sum of rate x dt differs from it by the second-order term sum (dt r)^2/2 (checked; about 1e-7 relative here, so "the sum of rate x dt" holds only to second order); per segment increments match | M8, M2, M3, M9 |

Mutants run: M1 parameter columns always written; M2 `setBoostRate` without `/year`; M3 switch at `d.t + 12 >= t`; M4 `lp_profit_fraction` ignored; M5 `fee` ignored; M6 `not_adjusted = false` at every switch; M7 `adjustment_step` ignored; M8 `boost_rate` ignored; M9 switch at `d.t > t`; M10 fee replacement sets its boost to 0. Every mutant fails at least one test; the unmutated binary passes all 53. Two details found while writing tests: `%.19Lg` does not round-trip a long double (21 digits are needed) so exact value comparisons cannot be used on printed fields; and `0` is printed as `0`, which the loader reads as an integer.

## 3. Runs
Units (`scripts/s10_sched_units.py` writes `units_sched/sched__<pool>.json`, `tables/sched_unit_configs.csv`, `sched_regime_fees.csv`, `sched_daily_donation_rates.csv`). Window = `life` of the pool (same start/end slots as `units/life__<pool>.json`); drivers: wrapper/crvUSD of the pool's wrapper and btc_usd; arms P0 and P1 seeds 0..63 (harness `paths.py`, base seed 20261210, same seed scheme as `sweep.py`); curve = pool A (9 legacy, 5 May26). `cid = A|<fee>|<parameter set>|<donation>`:
* May26 pools (6 configurations, parameter set `S`): schedule entries at the four on-chain regime start timestamps (R1 = first liquidity; the R1 entry repeats the base), each carrying lp_profit_fraction and step cap of the regime (R1 0.3010101009/0.005, R2 0.36/0.005, R3 0.30/0.006, R4 0.4875 wbtc, tbtc and 0.45 cbbtc/0.006). Fee `nat`: R1 std_fee 146/170 bp gamma 0.0542, R2 std_fee 128/328 bp gamma 0.03, R3 flat 130 bp, R4 flat realized volume-weighted fee of the regime; fee `real`: realized fee of each regime, flat (`common.realized_fee` over the `reg<k>__<pool>` window of `windows.csv`; values in `tables/sched_regime_fees.csv`, e.g. wbtc 152.98, 225.54, 129.9999, 61.11 bp).
* Legacy pools (3 configurations, parameter set `L`): lp_profit_fraction 0.5, no step cap (1e9), fee `real` = the stored realized fee of the window (0.009999991046522626 for wbtc_v21, 99.99991 bp, not exactly 100 bp; see reproduction below).
* Donation variants (**Later finding, README.md sections 3.1 and 3.2:** donations are not additive, so the `b0` row is not the `dondaily` row minus the donations; the two differ in how often the pool re-pegs and how much it earns in fees): `b0`; `donflat` (annual rate = life donation log growth / years, same number as the stored `don` arm); `dondaily` (a `boost_rate` entry at every UTC midnight, annual rate = that day's donation log growth / (covered seconds / YEAR_S); donations of an interval t0 < ts <= t1 as `donation_log_growth`; days without donations get 0). The first and last day are partial: their rate divides by the seconds actually covered (86400 would lose part of the total). Because replacing the fee model also replaces its boost, every regime fee entry of a `dondaily` configuration carries the day's rate in force. The entry at midnight is applied at the first 12 s step with t >= midnight, so each rate acts from up to 12 s later than the calendar day (the interval ending at that step still carries the previous rate).
* 6 pools x 2 drivers x 65 tasks = 780 tasks (390 P0/P1 per driver, `s11_sched_sweep.py`, one task = all configurations of the unit on one path), 3510 terminal rows (legacy 3 cfg x 390, May26 6 cfg x 390 tasks per driver).

Commands (from `sim/`):
```
./py ../runs/scripts/s10_sched_units.py
python3 ../runs/scripts/launch_sched.py                  # 19 cluster machines (a2..a10, b1..b10) sharing one disk, tmux session mgain-sched-<k> on each, logs/receipts runs/logs/sched.<k>.log/.done, claims runs/out_sched/<unit>/claims
./py ../runs/scripts/s12_sched_collect.py
./py ../runs/scripts/s13_sched_repro_check.py wbtc_v21 wrapper
```
The cluster machines had a one-minute load average of 0 to 39 at launch; all 19 shards finished with exit code 0 (`logs/sched.*.done`), each task took 12-34 s. The 780 tasks were claimed by shards as 52 49 41 40 36 41 41 55 39 49 47 45 38 33 38 38 34 34 30 (a2..b10 order, `grep 'done sched' logs/sched.<k>.log`). Raw outputs `out_sched/<unit>/parts` (179 MB).

Result: 780 of 780 tasks done, 0 crashed configurations, 0 `ALL_FAILED` rows, failure table `tables/sim_sched_failures.csv` is empty. Non-finite values in the terminal table: only `c_local`, `c_bar`, `ref_c_kappa_window(_u)` for the legacy A = 9 rows (the harness depth table has no A = 9; also NaN in `sim_terminal_life.parquet`), 1170 rows each; nothing else.

Tables: `tables/sim_sched_series.parquet` (356,400 hourly P0 rows; the columns of `sim_P0_series_life.parquet` plus `price_scale`, `fee_now`, `lpf_now`, `step_now`, `boost_annual_now`, `pool`, `driver`, `fee_variant`, `paramset`, `donation_variant`; legacy configurations without a schedule have those parameter columns filled from their configuration), `tables/sim_sched_terminal.parquet` (3510 rows x 110 columns: `sim_terminal_life` definitions, plus fee_variant, paramset, donation_variant, n_schedule_entries; arms P0 and P1 seeds 0..63). Hourly stride = 3600 s as in the life units.

Checks of the runs themselves (`tables/sched_checks_*.csv`): parameters in force at the first hourly row at/after each regime start equal the schedule exactly (lp_profit_fraction, step cap: 0 difference in all 144 rows; `real` flat fees: 0 difference; `nat` fees: R1 0.0146 at balance = std fee, R3 0.013, R4 realized). Final `donation_log` of P0 minus the life donation log growth: `donflat` between -2.79e-10 and -4.3e-12 (second-order term of ln(1 + dt r), expected), `dondaily` between -4.2e-10 and +5.1e-10, `b0` equals minus the life value.

## 4. Reproduction of the stored `A|real|L|don` P0 row (wbtc_v21, wrapper; `s13_sched_repro_check.py`, `tables/sched_repro_check_wbtc_v21_wrapper.csv`, `logs/sched_repro_check_wbtc_v21_wrapper.log`)
Compared all 86 numeric terminal columns (lnM1..lnM5, turnover, mean_fee, counts, reference estimates, `_u` columns, benchmarks) with `sim_terminal_life.parquet`:
* stored configuration run with `sim/sched-minisim`: difference exactly 0 in every column; the same with `sim/patched-minisim`: exactly 0.
* `A|real|L|donflat` of the scheduled units (no schedule): exactly 0.
* The stored fee is 0.009999991046522626, not 0.01. With a flat 100 bp exactly (what an earlier plan had called the legacy realised fee) the run is different: lnM1 +1.703e-9, lnM2 +4.451e-8, lnM3/lnM4/lnM5_* about -7.39e-11, turnover -1.539e-5, n_trades +9, max_trade_notional -0.794; so the sweep used the stored realized fee to stay on the stored row. **Changed on 13 December 2026:** the legacy configurations now charge exactly 100 bp, the contract's fee (`s10_sched_units.py`); the configuration name `A|real|L` is kept. With daily donations the WBTC run then ends with open loss 10.45 in place of 9.38 (README.md section 3.3); the numbers in this file predate the change.
* c_local, c_bar, ref_c_kappa_window are NaN in both (no depth table for A = 9).

## 5. Things noticed
* `%.19Lg` output cannot round-trip long doubles; test tolerances use the print precision.
* In a constant-product pool at lp_profit_fraction 0.3 and a 12 s path with sigma 1.5e-3 every trade is followed by a kept re-peg (n_moves = n_trades - 1).
* `1 + dt*rate` is rounded to long double before `logl`: a relative error of order 1e-11 to 1e-12 in each step's donation increment (at most N x 2^-64 = 1.3e-15 absolute over 24,000 steps in the test). The second-order term sum (dt r)^2/2 is what separates the simulated total from the sum of rate x dt; in the life runs it makes `donflat` runs end 4e-12 to 2.8e-10 below the intended donation log growth, and `dondaily` runs between 4.2e-10 below and 5.1e-10 above it.
* Stored run `wbtc_v3|donflat` ends at lnM3 -0.076 (b0: -0.003, dondaily: -0.002) with about twice the re-peg count; this single-path difference was not investigated here. **Later finding (README.md section 3.3):** it was looked at afterwards. Feeding the May 2026 WBTC simulator the same total donations at a constant rate instead of day by day moves its open loss at the end from 2.9 to 9.4 points (chain: 5.9), so the end state is sensitive to how donations are timed.
* Not done in this record: no figures, no comparison with the per-regime runs, no analysis of the numbers. **Later finding:** the analysis is in README.md sections 3.1 to 3.4, built from `runs/tables/terms_terminal.csv` and the daily series; the figures are in `docs/`.
