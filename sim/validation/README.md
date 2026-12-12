# minisim test harness: validation results (T0 to T6) and the run on a real BTC window (17 August to 7 December 2026)

## How to read this document

**What it is.** The results of the simulator's validation on synthetic and real price paths: whether the arbitrage-only simulator (the patched minisim of README.md section 2) behaves as the theory says where the answer is known (random walks, planted mean reversion and trend, donations, a constant-product identity), and what the sign-randomised and shuffled paths do. It was written around 10 December 2026 and is the source of the synthetic-path checks cited in README.md section 6 and of the behaviour of the altered paths discussed in README.md section 4. Where this document and README.md differ, README.md is current; notes marked **Later finding** were added afterwards.

**What is simulated.** Sections V0 to T6 use made-up pools (constant product `CP`, or stableswap with `A2`, `A5`, `A10`, `A20`, meaning A = 2, 5, 10, 20; a stated flat fee; profit share `lpf`) on generated prices (a random walk with a stated annual volatility `vol`, or the processes below). They are not the Yield Basis pools and the numbers do not carry over to them. The last section uses a real BTC price series.

**Units and signs.** Measures are natural-log growth per LP share over the path, divided by RV/8 of that path ("units"; RV is the sum of squared 12-second log returns, so 1.00 means as much as the constant-product loss to arbitrage), unless a table says plain log growth. A positive number is a gain for the LP. `X - Y` is X minus Y. `se` is a standard error; `sd` a standard deviation.

| Shorthand here | README.md's words |
|---|---|
| M1 | virtual price growth |
| M2 | fee counter growth (`xcp_profit`) |
| M3 | marked gain: pool value at the market price relative to a fee-less constant-product position |
| M4 | LP against the 50/50 hold |
| M5 | LP against rebalancing rules (`best` is the rule that does best on that path) |
| HODL | the 50/50 hold: starting basket half crvUSD, half BTC by value, never rebalanced |
| P0 | the generated or real path itself |
| P1 | random signs: each 12-second return keeps its size and gets a random sign |
| P2 | plain shuffle of the returns |
| P3 | block shuffle (blocks of length L) |
| P4 | block sign flip |
| P5 | time reversal |
| OU | a mean-reverting (Ornstein-Uhlenbeck) log price, given by its half-life |
| trend q | a price whose drift persists for hours; q is the size of the drift in units of the hourly noise |
| VR_hold | (net log move)^2 / RV of the path |
| kappa | the share of RV/8 that a fee recovers on a random walk, eta/(1+eta) |
| c | depth: how much deeper the pool is than constant product (1 + A at the scale) |
| z | ln(market price / price scale) |
| lpf | `lp_profit_fraction`, the share of profit a re-peg must leave in the pool |
| cp (as in `CP`) | constant product |
| Tn, Vn | the numbered test sections of this file |

All numbers below come from files under `results/` (csv/parquet, every seed saved) and figures under `figs/` (PNG and PDF). No pass/fail thresholds are used; discrepancies are stated with their size. Measures are natural-log growth divided by RV/8 of the path ("units") unless marked.
Code: `../harness/` (`paths.py`, `run.py`, `measures.py`, `benchmarks.py`, `synthetic.py`, `config.py`, `minisim_io.py`, `blades.py`, `cpp/depth_probe.cpp`, tests in `harness/tests`, 31 pytest tests when this file was written; the suite now has 84, see README.md section 6). Run `./py -m pytest harness/tests` from `sim/`.

## V0. Facts about the binary (`v0_binary.py` -> `results/v0_binary.json`)

| fact | result |
|---|---|
| `--out-skip` in the upstream JSON writer | **ignored**: 100000 rows written for `--out-skip 7200` (only the unused Parquet writer honours it; the binary is built without Parquet). |
| JSON field precision upstream | `%.6Le`: 7 significant digits. Relative error up to 5.0e-7 on balances, 5.0e-7 absolute on the `xcp` counter (5e-5 relative to a 0.01 profit), 5.0e-10 on `profit`. |
| patch `patches/0001-output-only-skip-precision-diagnostics.patch` | honours `--out-skip` (indices 0, k, 2k, ... and always the last point), appends full-precision fields (`x0,x1,s,p,xcp_real,xcp_profit`) and observation-only counters (trades, notional, scale moves, sum abs log move, integral of abs ln(p/s), integral of fee, donation log, largest trade). Original 8 fields are byte-identical. |
| patched vs upstream, same input (3 configs, 100k points) | `-r` results JSON byte-identical (skip 1 and skip 7200); all original row fields identical at skip 1; strided rows equal upstream rows at the same indices; first row i=0, last row i=n-1 and its t equals the last input t. Rebuilt unpatched binary reproduces upstream outputs byte for byte. |
| **upstream threading bug** | `sim-threading.cpp` takes its queue lock with an unnamed temporary (`TakenMutex(param->lock_queue);`), which unlocks at once. With `--threads 16` and 120 short configs, 27 of 100 repeats lost at least one configuration (1220 empty output files in total; the task is skipped and its output left empty, exit code 0). It was hit in the first real batch (KeyError on an empty file). The harness therefore always runs `--threads 1` and parallelises over processes. Upstream sources are untouched. |
| volume cap | 1e12 and 1e15 give identical results (final state, counters). Largest single trade 5.2e4 (CP, 60 bp) to 2.9e5 (A20), against a cap of 1e12*p/2 = 3e16. With volume=1 the cap does bind (xcp_profit 1.00035 vs 1.00035 CP, 1.00149 vs 1.00160 A5). |

Other facts read from the code: the first row sets pool price and scale to the first input price; `D=2e7`, so V0=D; trade size resolution is D*1e-8; the oracle is fed the pool's own post-trade spot; constant product ignores the price scale (its re-pegs move a number that does not enter its value); `xcp_profit` counts only trade growth; the hourly re-peg call can move the scale without a trade.

## T0. Depth (`t0_depth.py`; probe links the unmodified `libminisim.a`; `results/t0_depth_table.csv`, `figs/t0_depth`)

Depth c = (dx0/d ln q)/(V/4), the same quantity for xy=k of equal value; state found with `computeXforP` at reduced price e^z, z = ln(p/s). Marginal price of the found state matches e^z to 3e-17. Constant product gives c = 1 at every z (probe check).

| z | CP | A=2 | A=5 | A=10 | A=20 |
|---|---|---|---|---|---|
| 0 | 1 | 3.000 | 6.000 | 11.000 | 21.000 |
| 0.05 | 1 | 2.958 | 5.508 | 8.217 | 9.667 |
| 0.1 | 1 | 2.841 | 4.510 | 5.144 | 4.630 |
| 0.2 | 1 | 2.486 | 2.892 | 2.562 | 2.008 |
| 0.3 | 1 | 2.114 | 2.025 | 1.647 | 1.248 |
| 0.5 | 1 | 1.568 | 1.263 | 0.976 | 0.728 |
| 1.0 | 1 | 1.002 | 0.746 | 0.574 | 0.433 |
| 1.5 | 1 | 0.828 | 0.627 | 0.493 | 0.380 |

At balance **c = 1 + A** (minisim's A), to 8 digits. Depth falls below constant product at z = 1.01 (A=2), 0.66 (A=5), 0.49 (A=10), 0.37 (A=20). The gain from a stableswap is therefore confined to a narrow band round the scale; in the 17 Aug to 7 Dec 2026 window (last section) the A=5 pool sat at mean |ln(p/s)| = 0.17.

## T1. Random walk, constant sigma (`t1_analysis.py`, `stage_t1.sh`; 3 vols x 64 paths x 120 days x 120 configs = 23040 runs)

Constant product, no donation, lpf 0.45: mean of ln M3/(RV/8) over 64 paths against kappa (full table `results/t1_cp_m3_vs_kappa.csv`, `figs/t1_cp_m3_vs_kappa`):

| vol | fee bp | M3 mean | 95th pct of paths | kappa (window sigma) | kappa (daily sigma) | M3 - kappa |
|---|---|---|---|---|---|---|
| 30% | 5 | 0.823 | 0.827 | 0.793 | 0.793 | +0.030 |
| 30% | 30 | 0.963 | 0.994 | 0.958 | 0.958 | +0.005 |
| 30% | 200 | 1.012 | 1.234 | 0.993 | 0.993 | +0.019 |
| 50% | 5 | 0.736 | 0.738 | 0.696 | 0.696 | +0.039 |
| 50% | 10 | 0.848 | 0.853 | 0.821 | 0.821 | +0.027 |
| 50% | 60 | 0.965 | 1.000 | 0.965 | 0.965 | +0.0004 |
| 50% | 200 | 0.990 | 1.114 | 0.989 | 0.989 | +0.001 |
| 80% | 5 | 0.635 | 0.636 | 0.589 | 0.589 | +0.046 |
| 80% | 30 | 0.912 | 0.926 | 0.896 | 0.896 | +0.017 |
| 80% | 100 | 0.966 | 1.005 | 0.966 | 0.966 | -0.0007 |
| 80% | 200 | 0.977 | 1.069 | 0.983 | 0.983 | -0.005 |

kappa tracks the constant-product mean to 0.001 to 0.046 (units), always slightly under at low fee; window and daily sigma agree to 1e-4 because sigma is constant here (they will differ on real data). Individual paths reach 1.79 (max over all CP runs), the 95th percentile exceeds 1 for fee >= 60 bp at 30%: the ceiling holds in expectation, not path by path (sampling noise of RV and of the net move).

Ceiling for every configuration (`results/t1_ceiling_by_config.csv`): **no configuration has mean M3 above 1 by more than 2 standard errors** (without donations). **M1 does exceed it**: mean M1 over paths is above 1 (by more than 2 se) in 128 of 180 no-donation (vol, curve, fee, lpf) cells, every A=5,10,20 cell at 30% vol (e.g. A20, 60 bp, lpf 0.5: M1 = 6.36; A10, 30 bp: 3.9 to 4.3; A5, 30 bp: 2.4 to 2.7), A=2 up to 1.40, but never for constant product (max mean 1.012 at 200 bp, equal to M3 within 0.005). Same cells have mean M3 between -2.1 and 1.1: the M1-M3 gap is the loss not yet locked in because the scale lags (mean |ln(p/s)| 0.01 to 0.14, table `results/t1_m1_vs_m3_gap.csv`). Worst individual runs: M3 down to -29.8 (A20) and up to 9.2 (A20) RV/8 units.

**Later finding (README.md sections 3.4, 5 and 6):** two counts are in circulation for M1 above 1, and they use different rules. The 128 of 180 above uses a 2-standard-error rule (mean above 1 by more than twice its standard error). Counting plain cell means with no cutoff gives 132 of 180 (`report/minisim-yb-btc-pools-gain-attribution.md`, validation table). The 2-standard-error cutoff was an arbitrary threshold and was dropped in the later account; without it 13 cell means of M3 are also above 1 (the largest 1.11), so the sentence about M3 above holds only under that cutoff. README.md section 5 states the consequence: for a concentrated pool the yardstick is depth-weighted RV/8, and virtual price growth can exceed RV/8 without any harvesting.
Stableswap M3 is not bounded by 1: the ceiling c*kappa*RV/8 with c up to 1+A applies, and with c below 1 far from balance the stableswap is both above and below in single paths. `ref_c_kappa_window_u` (c averaged over recorded rows) is saved with every run; it explains the sign of the A=2 and A=5 deviations at high fee but not the large negative A=20/low-fee cells (see `figs/t1_ceiling_distributions`).

## T2. Donations (`t2_analysis.py`, `stage_t2.sh`; 64 paths at 50% vol)

Excess of ln M over the no-donation run on the same path. Here the donation and excess columns are plain log growth (0.0018 is 0.18 points), not units of RV/8:

| config | rate/yr | donation received (log) | M3 excess mean (sd over paths) | ratio |
|---|---|---|---|---|
| CP, 10 or 60 bp | 0.0055 to 0.1 | 0.00181 to 0.03288 | equal to donation, sd 0 | 1.0000 |
| A5, 60 bp | 0.0055 | 0.00181 | 0.00274 (0.0086) | 1.52 |
| A5, 60 bp | 0.01 | 0.00329 | 0.00333 (0.0111) | 1.01 |
| A5, 60 bp | 0.05 | 0.01644 | 0.01685 (0.0263) | 1.03 |
| A5, 60 bp | 0.1 | 0.03288 | 0.03323 (0.0263) | 1.01 |

For constant product the excess is exactly the donation (donation = rate x 120/365 in log, trade path unchanged to the digit). For A5 the mean excess equals the donation within noise, but M1 excess is far below it (0.0002 vs 0.0018 at 0.0055; 0.019 vs 0.033 at 0.1): donations raise the re-peg allowance, the scale then moves and spends part of it. Full table `results/t2_donation_excess.csv`, `figs/t2_donation`. **Later finding (README.md section 3.2):** the mean excess equalling the donation is a mean over paths. On a single real path donations change when the pool re-pegs and how much it earns in fees (for legacy WBTC, 4.2 points of donations raised simulated fees by 5.1 points), so donations cannot be subtracted from a result to recover the no-donation pool.

## T3 and T4. Planted effects (`t34_analysis.py`, `stage_t3t4.sh`)

OU log price with half-lives 1 h, 1 d, 7 d, 30 d; trend: hourly-aggregated drift AR(1) (rho 0.9, half-life 6.6 h) with q = 0.3, 0.6, 1.0 (drift std in units of hourly noise std). All at 50% vol per step (sampled RV matched), 120 days. Ground truth of the planted effect = mean over 64 paths with the structure minus mean over 64 paths without (`planted`), in M3 units. Arms: 8 realizations x 16 seeds per arm. Table: constant product, 60 bp (full table incl. 10 bp, A5, M4, M1, M5: `results/t34_planted_truth.csv`, `t34_p0_minus_p1.csv`).

| setting | VR_hold (planted / none) | planted effect (se) | P0 - mean(P1) (se, 8 realizations) | realizations with right sign |
|---|---|---|---|---|
| OU 1 h | 0.0005 / 0.97 | -0.441 (0.004) | -0.442 (0.006) | 8 of 8 |
| OU 1 d | 0.007 / 1.4 | -0.025 (0.004) | -0.035 (0.012) | 7 of 8 |
| OU 7 d | 0.05 / 0.93 | +0.002 (0.004) | -0.003 (0.010) | 4 of 8 |
| OU 30 d | 0.29 / 1.04 | -0.003 (0.004) | -0.001 (0.012) | 4 of 8 |
| trend 0.3 | 2.4 / 0.74 | +0.132 (0.005) | +0.134 (0.011) | 8 of 8 |
| trend 0.6 | 6.5 / 0.94 | +0.452 (0.006) | +0.441 (0.017) | 8 of 8 |
| trend 1.0 | 20.5 / 0.83 | +1.002 (0.010) | +0.958 (0.029) | 8 of 8 |

(VR_hold shown is the first config row of `t34_planted_truth.csv`; it is path-level.) For constant product P0 - mean(P1) recovers the planted effect in sign and size wherever the effect is distinguishable from noise (OU 1 h, trends); for half-lives of 1 d and longer the planted effect on constant product is itself zero within 0.004 to 0.03, so there is nothing to recover. Mean reversion at short half-life **lowers** CP M3 (fewer net band crossings per unit RV, fees fall below kappa); trend **raises** it, toward the level of the 50/50 hold.
**Later finding (README.md section 4):** this recovery holds for constant product on generated paths where only autocorrelation is planted. On the real BTC path with a concentrated pool, P0 - mean(P1) does not measure mean reversion: for legacy WBTC it is -7.5 points and P0 - mean(P2) is +7.0, opposite signs, and most of each is the open loss still carried at the end date. The estimator also changes things the planted paths do not have (the net move, skew, volatility that depends on the sign of past returns).

Stableswap A5 (fat-tailed, se 0.1 to 4): OU 1 h planted +2.12 (0.38) vs P0-P1 +2.10 (0.13); OU 1 d +3.13 (0.50) vs +2.07 (0.35); OU 7 d +1.90 vs +1.87; 30 d +1.36 vs +0.96; trend 0.3: -4.06 vs -1.73 (se 1.6); trend 0.6: -10.6 vs -12.8; trend 1.0: -24.8 (2.3) vs -14.1 (2.8). The sign is right in all 14 A5 cases; the size is off by up to a factor 2 for strong trends because P1 also changes the net move's path-dependence of the scale lag.

**Block-length profile does not turn over; it decays monotonically.** For P3 (CP 60 bp, M3_arm - M3_P0, units; `results/t34_block_profiles.csv`, `figs/t34_block_profiles`):

| setting | L=1m | 5m | 1h | 4h | 1d | 7d | 30d |
|---|---|---|---|---|---|---|---|
| OU 1 h | 0.431 | 0.417 | 0.252 | 0.093 | 0.017 | 0.002 | 0.000 |
| OU 1 d | 0.032 | 0.035 | 0.020 | 0.010 | 0.001 | 0 | 0 |
| trend 0.6 | -0.437 | -0.414 | -0.239 | -0.078 | -0.014 | -0.001 | 0 |
| trend 1.0 | -0.941 | -0.890 | -0.451 | -0.141 | -0.021 | -0.003 | 0 |

The difference is largest at the shortest block and goes to zero as L passes the persistence time (half of the 1-minute value is reached between 1 h and 4 h, i.e. 1 to 4 half-lives for OU 1 h; for trend near the 6.6 h drift half-life). This is the expected behaviour of an effect that is destroyed by shuffling (it vanishes when blocks exceed the dependence length) and not a peak at the half-life; the claim "turns over near the half-life" does not hold in that form. P4 (block sign) profiles for CP match P3 within 0.01 to 0.02; for A5 they are noisy and large (up to 14 units) because sign flips also change the net move, which the scale lag turns into a big M3 change.

## T5. Stochastic-volatility random walk (`t5_analysis.py`, `stage_t5.sh`)

log-vol OU (vol of vol 1.0, half-life 2 d, mean vol 50%), 32 realizations x 64 seeds for P1 and P2. `z = (P0 - mean P1)/sd P1` across realizations should be mean 0, sd 1 if P1 leaves the law unchanged.

| config | z mean | z sd | P2 - P1 mean shift (se) | shift in P1 sd | P2 sd / P1 sd |
|---|---|---|---|---|---|
| CP 10 bp, M3 | -0.17 | 1.10 | +0.0238 (0.0007) | 6.5 | 0.96 |
| CP 60 bp, M3 | -0.07 | 1.00 | +0.0119 (0.0015) | 0.52 | 1.05 |
| A5 10 bp, M3 | +0.05 | 1.03 | +0.37 (0.42) | 0.06 | 0.43 |
| A5 60 bp, M3 | +0.11 | 1.01 | +0.20 (0.35) | 0.03 | 0.51 |

P1 preserves the distribution: z mean within 0.17 of 0 and sd 0.75 to 1.16 over all 20 (config, measure) pairs (`results/t5_p1_p2_vs_p0.csv`). **The plain shuffle P2 does change it**: for CP it adds +0.024 (10 bp) and +0.012 (60 bp) units to M3 on average (28 to 32 of 32 realizations above P1), 2.4% and 1.3% of the ceiling; for A5 the mean shift is within noise but the spread shrinks to 43 to 51% of the P1 spread, because shuffling removes the volatility clusters that drive the scale lag. For M4 and M5, P2 keeps the net move and P1 does not, so the two differ by construction (M4 sd of P1 1.37 units).

## T6. Constant-product identity (`t6_identity.py`, `results/t6_identity_residuals.csv`, `figs/t6_identity`)

Exact form (algebra on pool state, constant product, any path): with q = x0/x1, z = ln(p/q), x = ln(p_t/p_0),

ln M4 = ln M1 + ln cosh(z/2) - ln cosh(x/2),  and  ln M3 = ln M1 + ln cosh(z/2).

Residual over 276,480 rows (T1 random walks, daily rows) and 32,256 rows (the 17 Aug to 7 Dec 2026 window, hourly rows), with and without donations (M1 includes donations): max |residual| 7.0e-16 (machine precision), no row larger. The approximation "ln M2 - x^2/8" misses: median 4.3e-6 / 1.6e-5, 99th percentile 2.1e-3 / 8.3e-5, maximum 1.2e-2 (random walk with |x| near 0.28, 80% vol) with the quartic term of ln cosh(x/2) as the main part (max 1.2e-2); the mispricing term ln cosh(z/2) is at most 5.1e-5. With donations the approximation also omits the donation (median 9.5e-4 over 120 days).

## The 17 Aug to 7 Dec 2026 window, BTC, 12 s (`stage_readme_window.sh`; `readme` in file names refers to this window, which an earlier project README used)

Outputs (`out/readme_full`, `out/readme_q0..q3`): `terminal.parquet` (one row per run: 6 arms x seeds x 120 configs, all measures, all 10 M5 rules, best rule), `series_<arm>.parquet` (hourly rows for P0, daily rows for others), `meta.json` (command, binary sha256, seeds, config ids). Summaries: `results/readme_summary_by_arm.parquet/csv`, `readme_window_path_facts.csv`, `readme_best_rule_counts.csv`, `figs/readme_window_m3_by_arm`. Quarters are the four 28-day windows from the first timestamp; P3/P4 with L = 30 d (and 7 d for P4 sign) are degenerate in a 28-day window (one block) and are kept for completeness.

Path facts: full window RV/8 = 0.010276 (matches 1.0276%), net log move -0.30302, VR_hold 1.12. Quarters: RV/8 0.00149, 0.00104, 0.00109, 0.00665; net move +0.200, +0.086, -0.113, -0.476; VR_hold 3.37, 0.89, 1.47, 4.26. Best rebalancing rule on the actual path: full per30d; q0 per1w; q1 per1d; q2, q3 per30d.

Reproduction of the earlier probe (full window, 60 bp, lpf 0.45, no donation): CP xcp_profit M2 = 0.914 units, A5: ln M2 = 0.037739 (xcp_profit 1.03846), ln M1 = 0.017883 (xcp growth 1.01804): both match the probe values 1.038460 and 1.018044.

Selected cells, full window, units (mean over 64 seeds, sd in brackets for seeded arms; all configs in `readme_summary_by_arm.csv`). P1 and P2 use 64 seeds here; the harness default of 64 seeds applied to every seeded arm in this run, whereas the lifetime runs of `runs/README.md` use 16 seeds for P3 and P4, 32 in the roll windows, and P5 is a single deterministic run:

| config | arm | M3 | M4 | M1 | M5 (best rule) |
|---|---|---|---|---|---|
| CP 60 bp | P0 | 0.914 | -0.199 | 0.914 | -1.589 |
| CP 60 bp | P1 | 0.903 (0.024) | -0.115 | 0.903 | -0.808 |
| CP 60 bp | P2 | 0.922 (0.024) | -0.190 | 0.922 | -0.617 |
| CP 60 bp | P5 | 0.914 | -0.199 | 0.914 | -2.752 |
| A5 60 bp | P0 | -0.083 | -1.196 | 1.740 | -2.586 |
| A5 60 bp | P1 | 0.756 (1.90) | -0.261 | 2.101 | -0.955 |
| A5 60 bp | P2 | 0.601 (1.82) | -0.512 | 2.158 | -0.939 |
| A5 60 bp | P5 | -1.995 | -3.108 | 1.196 | -5.661 |

In the actual window the A5 pool has M1 = 1.74 but M3 = -0.08 RV/8: the virtual price hides a mark-to-market loss of 1.8 units (mean |ln(p/s)| = 0.17 and 1943 scale moves, mean depth c = 3.45, c*kappa*RV/8 = 3.33 units). The actual-path M3 (-0.083) has 27% of the P1 seeds and 33% of the P2 seeds below it. The CP value is the same under P5 as P0 (0.914), and 0.90 to 0.92 in P1/P2: constant product on this window is within 2% of kappa, with kappa(window) = 0.964, kappa(daily) = 0.934.
Quarter by quarter A5 at 60 bp: M3 -9.7 (q0), +2.7 (q1), +2.2 (q2), -9.2 (q3) against P1 means +0.17, +1.08, +1.07, +0.15; the two quarters with a large net move (q0 +0.20, q3 -0.48) show the scale-lag loss (P2, which keeps the net move, gives -4.2 and -6.3), whereas the 28-day constant-product value is 0.86 to 1.05 in every quarter.

## Commands and seeds

All stages: `validation/stage_t1.sh`, `stage_t2.sh`, `stage_t3t4.sh`, `stage_t5.sh`, `stage_readme_window.sh` (fan out over a cluster of machines sharing one disk, with `harness/blades.py`; one detached tmux session `mgain-<name>-<k>` per machine); analysis `t0_depth.py`, `t1_analysis.py`, `t6_identity.py`, `t34_analysis.py`, `t5_analysis.py`, `t2_analysis.py`, `readme_window_summary.py`, `v0_binary.py`. Seeds: path generators `SeedSequence([20261210, kind, setting*1000, index])`; arms `SeedSequence([20261210, arm_code, L_steps, seed_index])`, seed index 0..N-1 (64 default; 16 in T3/T4). Every row records source, arm, L, seed and base seed.
Logs: `logs/`. Single-run CLI: `./py harness/run.py --prices X.npz --config harness/configs/default.json --arms P0,P1,P2,P3,P4,P5 --seeds 64 --outdir out/x [--start --end] [--shard k/n]` then `--collect-only`.
