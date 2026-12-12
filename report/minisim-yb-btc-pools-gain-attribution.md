# Where the gains of the six YB BTC Curve pools come from: minisim contrasts and on-chain comparison

> **Notice: this is an earlier write-up, kept as a historical record. It is superseded by the top-level `README.md`, which is current.** It was written on 10 December 2026, before the accounting split and the parameter-schedule runs of README.md existed, and its text is unchanged apart from this notice. It uses the project's earlier shorthand: M1 is virtual price growth, M2 fee counter growth (`xcp_profit`), M3 marked gain, M4 LP against the 50/50 hold (written HODL here), M5 LP against rebalancing rules; P0 is the real path, P1 random signs, P2 plain shuffle; "legacy (v21)" and "May 2026 (v3)" are the two pool generations; the full vocabulary table is in the "How to read this document" block of `runs/README.md`. Numbers are points (100 x natural-log growth per LP share) unless a column says otherwise.
>
> The PDF next to this file (`minisim-yb-btc-pools-gain-attribution.pdf`) is the same earlier version and has not been regenerated.
>
> Statements below that README.md now contradicts or refines:
>
> | Statement in this report | What README.md says now | README.md section |
> |---|---|---|
> | Answer 2 and "Reading for legacy WBTC": the contrasts P0 - P1 (-7.5) and P0 - P2 (+7.0), explained by the net move and lost volatility clustering | The same two numbers, but with a decomposition: 5.8 of 7.5 and 6.8 of 7.0 points are the open loss still carried at the end date. The test measures where the pool stood when the clock stopped, so neither contrast measures mean reversion | 4 (with 3.3) |
> | Answer 4 and "On chain against simulator": chain minus donations received minus a simulator without donations; residuals of +9.0 to -8.7 | The simulator is now run with the real donations of each day and the real parameter changes, and chain and simulator are compared term by term (fees, re-peg loss, virtual price growth, open loss). Fees and virtual price end within 0.1 to 1.6 points, except the legacy tBTC fees (3.2 short). Subtracting donations is not valid because donations change the pool's behaviour | 3.1, 3.2 |
> | Method: May 2026 runs are fixed flat-fee policies over the whole window; "minisim has no parameter schedule" | A second patch gives the simulator a parameter schedule, so the May 2026 pools are replayed with their real fee, profit-share and step-cap changes (four periods, three changes) | 2, 3.2 (record: `runs/sched_README.md`) |
> | Method: "No donations in the base runs"; donations are an accounting adjustment | "Simulator" in README.md means the run with real daily donations; "simulator, no donations" is a separate run | 2, 3.2 |
> | Answer 5 and the Ceiling test: RV/8 as a ceiling on the expected marked gain; M1 above RV/8 in 132 of 180 cell means (plain cell means, no cutoff; `sim/validation/README.md` gives 128 of 180 using a 2-standard-error rule) | The ceiling of RV/8 holds for constant product only. For a concentrated pool the yardstick is depth-weighted RV/8, and virtual price growth can exceed RV/8 without any harvesting | 3.4, 5 |
> | Driving price: "the stored runs do not separate observation noise from basis moves" | The wrapper series has extra 12-second variance that is transient (its variance ratios at one hour and longer are well below those of BTC/USD; table `runs/tables/variance_ratio.csv`); against BTC/USD fees cover the depth-weighted loss to arbitrage within -0.7 to +1.3 points, against the wrapper series they fall 1 to 5 points short. Whether the wiggles are tradable is open | 3.4, 5 |
> | Table: "64 seeds" for P1 and P2 | Correct for P1 and P2. Block shuffle (P3) and block sign flip (P4) used 16 seeds and time reversal (P5) is a single deterministic run; the roll windows used 32 | 4 |
> | "The windows end in the middle of the 4 to 5 December fall" and the single-window comparisons | The dependence on the end date is quantified: the legacy WBTC pool was 7.5 points ahead of the 50/50 hold on 1 November 2026 and 12.2 behind on 5 December | 3.3 |
> | "Assertions still to be fixed" (three test assertions ended in `or True`; "what the review changed" table) | Fixed later; the suite now has 84 tests; the 53 schedule tests were each first shown to fail against a deliberately broken build | 6 |
> | Legacy tBTC: mechanism "not decomposed" | Described but not explained: after LPs withdrew nine tenths of the pool in early November 2026 its turnover per share was almost four times that of its siblings and it re-pegged in 839 blocks. Cause and effect are not separated, and who supplied the volume is open. | 3.3, 5 |
>
> Wording of this report that a newcomer may not follow: "the owner" is the project owner (the person who commissioned the study); "the review" and "Codex (gpt-6.1-sol)" are an independent adversarial review by another model (`review/`); "life" is a pool's window from first liquidity to 5 December 2026 08:48 UTC; "Regime 4" is the fourth parameter period of a May 2026 pool, from 21 November 2026.

10 December 2026. Revised after an adversarial review by Codex (gpt-6.1-sol); the review is in `review/codex-gpt-6.1-sol-adversarial-review.md` and its effect on this report is listed at the end.

## Question

Split the gain of a plain two-coin pool (stableswap invariant with a moving price scale, no Yield Basis leverage, arbitrage only) into volatility harvesting, mean reversion and the rest, using minisim, and compare with the on-chain record of the six YB BTC pools.

## Answer in brief

1. **This design does not give a unique three-way split.** It gives contrasts between the actual path and two kinds of counterfactual path, and the two disagree in sign for the legacy pools. Each answers a different conditional question.
2. **Against sign-randomized paths (net move randomized), the actual legacy path is 7.5 points worse** on the marked measure. **Against plain shuffles (same net move), it is 7.0 points better**, above 59 of 64 shuffles. The difference between the two nulls, -14.5 points, is the effect of the net move of -0.92 together with the loss of volatility clustering.
3. **The expected marked gain on sign-randomized paths is not pinned down for the concentrated pools.** Legacy configuration: +1.2, -0.5 and +1.7 points for the three pools, each with a Monte Carlo standard error of about 1.3. Constant product at the same fee: 3.02 points (standard error 0.01) against RV/8 of 3.22.
4. **The on-chain residual is not explained.** Legacy WBTC and cbBTC end within 0.6 points of the simulator after subtracting donations, but the same residual was +9.5 points on 30 June 2026, legacy tBTC ends at +9.0, and the May 2026 pools end at -5.8 to -8.7. The end-point agreement is a cancellation.
5. **The σ²/8 ceiling is a statement about an expectation of the marked gain, and cannot be applied to one path.** Net virtual price and gross xcp_profit exceed RV/8 on a random walk with no donations; single random-walk paths of constant product reach 1.3 RV/8 on the marked measure too.

"Points" are 100 times natural-log growth over the window.

## Measures

| Measure | Definition |
|---|---|
| M1 net virtual price | xcp per LP share, valued at the pool's own price scale. Net of re-peg losses already taken. |
| M2 gross xcp_profit | The fee counter. Not reduced by re-pegs. On chain it also rises on liquidity operations. |
| M3 marked gain | Pool value at the market price divided by a fee-less constant-product position started with the same value. |
| M4 LP against HODL | Pool value against the untouched 50/50 basket of the window start. Exactly M3 minus ln cosh(net log move / 2). |
| M5 LP against rebalancing | Pool value against a 50/50 portfolio rebalanced at 5 bp of traded notional (one leg), for ten rules: every 1 h, 4 h, 1 d, 1 w, 30 d, and weight bands of 0.5, 1, 2, 5, 10 points. |

M1 differs from M3 by the loss not yet locked in while the price scale is away from the market.

## Method

**Simulator.** minisim at upstream commit e23ff47, pool logic unmodified; an output-only patch reproduces upstream results byte for byte. One arbitrageur trades once per 12 seconds at the supplied mark, with no cap on size, no gas and no external cost. Liquidity is fixed and the pool starts balanced. No donations in the base runs.

**Pool parameters, read on chain.** minisim's A equals the on-chain A: 300 real swaps per pool are reproduced to a median relative error of 1e-22.

| | Legacy (v2.1), from 24 Sep 2025 | May 2026 (v3), from 25 May 2026 |
|---|---|---|
| A (depth at balance 1 + A) | 9 | 5 |
| Fee | flat 100 bp | 146/170 bp; 128/328 bp from mid-August; flat 130 bp from 7 Sep; oracle policy from 21 Nov |
| Profit share reserved from re-pegs | 0.5 | 0.301, 0.36, 0.30, then 0.4875 (0.45 cbBTC) |
| Re-peg step | one fifth of the gap, uncapped | capped at 0.5%, 0.6% from 7 Sep |

minisim has no parameter schedule. For the May 2026 pools each parameter set (R1 to R4) is run over the whole window with one flat fee equal to the volume-weighted on-chain fee of the whole window (115 to 133 bp), which is not the fee any regime charged (WBTC regimes averaged about 153, 226, 130 and 61 bp). These runs are fixed hypothetical policies, not a replay.

**Windows.** "Life" runs from first funding to the end of the stored market series, 5 December 2026 08:48 UTC, in the middle of the 4 to 5 December fall. The pools are still live and chain data continues for 1.9 days.

**Driving price.** Each pool is driven by its wrapper/crvUSD mark and by BTC/USD. The BTC/USD rows value the wrapper at the BTC price and crvUSD at one dollar, so they are a parity scenario, not a valuation of the actual assets. The wrapper marks are coarse (30.5% of 12-second returns are exactly zero).

**Path arms.**

| Arm | What it does | What it keeps | What it changes besides autocorrelation |
|---|---|---|---|
| P0 | actual path | everything | |
| P1 sign randomization, 64 seeds | each 12-second return gets a random sign | every absolute return in place | the net move, skewness, any link between the sign of a return and later volatility, the end-of-window distance from the scale |
| P2 plain shuffle, 64 seeds | permutes the returns | the set of returns and the net move | volatility clustering; turns the net move into a steady drift |

Block variants and time reversal were run and are in `runs/README.md`; the block-length profile did not locate a planted half-life in synthetic tests and is not used.

**Donations.** They are paid from the interest YB holders pay (taken as settled by the owner). At pool level they are an inflow. The "net of donations" rows subtract the value received, summed at the pool's price scale. That is an accounting adjustment, not a no-donation counterfactual: see the donation arm below.

## Validation on synthetic paths

| Test | Result |
|---|---|
| Random walk, constant product | Mean M3 is 0.001 to 0.046 RV/8 above κ = η/(1+η). |
| Random walk, M3 against RV/8, 180 cells of 64 paths | 13 cell means are above 1 (largest 1.11, standard errors 0.01 to 0.96; largest excess in standard errors 1.65). Single constant-product paths reach 1.30. |
| Random walk, M1 against RV/8 | 132 of 180 cell means are above 1, up to 6.4. |
| Donations | Constant-product M3 rises by exactly the donation. For A = 5, M1 captures much less. |
| Ornstein-Uhlenbeck (1 h half-life) and trending paths, constant product | P0 minus mean P1 matches the difference of ensemble means from the same simulator (-0.442 against -0.441; trends +0.13, +0.44, +0.96 against +0.13, +0.45, +1.00). This checks the estimator, not the economics. Note the sign: on M3, mean reversion lowers fee income and trends raise it. |
| Same, A = 5 | Same sign in all 14 cases; size differs by up to a factor of two. |
| Stochastic volatility, symmetric, no autocorrelation | P1 leaves every measure's distribution unchanged (by construction). P2 shifts constant-product M3 by +0.012 to +0.024 RV/8 and shrinks the A = 5 spread to 43 to 51%. |

Not tested: skewed returns, or volatility that responds to the sign of past returns. Both can have no autocorrelation and still fail the assumption behind P1.

## Results, points

Legacy window: 24 Sep 2025 to 5 Dec 2026, net log move -0.92, realized VR_hold 2.6 to 3.3. May 2026 window: 25 May to 5 Dec 2026, net log move -0.53, VR_hold 1.9 to 2.8.

### Constant product at the realized fee

| Window | Path | RV/8 | M3 actual | M3 P1 mean (sd) | M4 actual | M4 P1 mean (sd) |
|---|---|---:|---:|---:|---:|---:|
| Legacy | BTC/USD | 3.22 | 3.13 | 3.02 (0.08) | -7.08 | -0.41 (4.96) |
| Legacy | wrapper | 3.93 | 3.03 | 3.64 (0.09) | -7.09 | -1.79 (6.56) |
| May 2026 | BTC/USD | 1.31 | 1.32 | 1.24 (0.05) | -2.23 | +0.26 (1.12) |
| May 2026 | wrapper | 1.83 | 1.31 | 1.69 (0.06) | -2.15 | -0.45 (3.13) |

For constant product the picture is clean: fees are 0.94 to 1.01 of RV/8 of BTC/USD, the actual path earns 0.1 point more than its sign-randomized mean on BTC/USD, and the loss against HODL is the net move. On the wrapper path the actual M3 is below every seed and lands on the BTC/USD value; the two series differ in 12-second RV, but the stored runs do not separate observation noise from basis moves.

### Legacy pools (A = 9, 100 bp), M3

| Pool | Path | On chain | Donations received | Simulator P0 | P1 mean (s.e.) | P2 mean | P0 - P1 | P0 - P2 | Seeds below P0: P1, P2 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| WBTC | BTC/USD | -1.96 | 4.19 | -6.35 | +1.17 (1.37) | -13.35 | -7.52 | +7.00 | 15, 59 |
| WBTC | wrapper | -1.82 | 4.19 | -6.02 | +0.27 (1.75) | -12.38 | -6.29 | +6.36 | 18, 49 |
| cbBTC | BTC/USD | -2.63 | 4.17 | -6.24 | -0.48 (1.27) | -13.78 | -5.76 | +7.54 | 19, 52 |
| cbBTC | wrapper | -2.42 | 4.17 | -5.92 | +0.20 (1.60) | -10.16 | -6.12 | +4.24 | 16, 46 |
| tBTC | BTC/USD | +6.92 | 4.16 | -6.28 | +1.73 (1.37) | -13.81 | -8.01 | +7.53 | 12, 54 |
| tBTC | wrapper | +7.03 | 4.16 | -5.96 | +0.78 (1.67) | -12.02 | -6.74 | +6.06 | 16, 50 |

M4 is M3 minus 10.2 points on the actual path (the net move). M4 P0 - P1 is -14.3 for WBTC on BTC/USD; M4 P0 - P2 equals the M3 figure because the shuffle keeps the net move.

Reading for legacy WBTC, BTC/USD:

- With the same returns in random order and the same end price, the pool would have ended 7 points lower. A shuffled path is a steady drift, and the actual path did its falling in a few episodes with ranges between them.
- With the same absolute returns and random directions, the pool would on average have ended 7.5 points higher, with a seed standard deviation of 10.9.
- Neither number is "the mean-reversion gain". The first conditions on the net move and removes volatility clustering; the second removes the net move and every sign-dependent feature.

Other measures, WBTC, BTC/USD: M1 on chain 10.97, simulator 7.10, P1 mean 8.81; M2 on chain 19.06 (18.03 without liquidity-operation increments), simulator 12.76, P1 mean 15.83. The two M2 figures are counters and are comparable; the turnover and fee-income columns in the run tables use different denominators on the two sides (pool value at each swap on chain, final pool value in the simulator) and are not.

LP against rebalancing with 5 bp, WBTC on chain: -4.89 (daily), -6.14 (5-point band), -6.64 (the rule best for the rebalancer); simulator P0: -9.28, -10.53, -11.04.

### Donation arm, simulator

The simulator's donation is a continuous proportional addition to both balances at the on-chain average rate; on chain, donations mint shares released over seven days.

| Configuration | Donation input | Change in simulated M3 |
|---|---:|---:|
| Legacy WBTC, BTC/USD | +4.19 | +5.87 |
| Legacy WBTC, wrapper | +4.19 | +6.02 |
| May 2026 WBTC R3, BTC/USD | +0.38 | -8.66 |
| May 2026 WBTC R3, wrapper | +0.38 | +6.42 |
| May 2026 tBTC R3, wrapper | +0.35 | -8.10 |

Donations change the re-peg budget and through it the later trades and the end state. For the May 2026 configuration a 0.4-point donation moves the single-path result by 6 to 9 points in either direction. Subtracting donations received does not give the pool without them.

### On chain against simulator

End-of-window M3, on chain minus donations received minus simulator P0: legacy WBTC +0.2, cbBTC -0.6, tBTC +9.0 (BTC/USD); May 2026, R3, BTC/USD: -5.8, -8.7, -6.4.

- The legacy WBTC residual was +9.5 on 30 June 2026 and the cbBTC residual +9.4, so the small end values do not show that the simulator explains the pools.
- Replacing the effective LP supply (total minus unlocked donation shares) by total supply moves legacy WBTC M3 by about -0.4, the size of the end-point agreement.
- Legacy tBTC ended 0.25 from its scale against 0.54 and 0.55 for WBTC and cbBTC, after shrinking to 0.6 million crvUSD in November. The mechanism (composition of withdrawals, donation release, re-peg budget) has not been decomposed.
- Each legacy pool was seeded with about 2,000 crvUSD and grew a thousandfold the next day; per-share measures jump 0.5 to 1.6 points that day, inside the on-chain figures.
- May 2026: the simulator's single-path M3 moves between about +1.7 and -4 to -7 with the driving series, the parameter set or a neighbouring fee level. Regime 4 on chain started with 64% to 70% of value in the wrapper, the simulated pool with 50%; that alone moves the benchmark by 4.0 to 5.7 points.

### LP against HODL across windows

First-of-month starts inside each pool's life, wrapper path, M4, on chain including donations.

| Horizon | Generation | Windows | On chain: min, mean, max | Simulator mean | On chain above simulator |
|---|---|---:|---|---:|---:|
| 30 d | legacy | 42 | -4.83, +0.28, +3.22 | -0.35 | 28 |
| 90 d | legacy | 36 | -3.24, +0.91, +5.46 | -1.60 | 32 |
| to end | legacy | 45 | mean -7.75 | -11.58 | 38 |
| 30 d | May 2026 | 18 | mean -0.35 | -0.79 | 13 |
| 90 d | May 2026 | 12 | mean -0.53 | -1.78 | 11 |
| to end | May 2026 | 21 | mean -7.42 | -6.83 | 10 |

The windows overlap, the three wrappers share one BTC path, and every to-end window shares the final fall. They are repeated views of the same few episodes, not independent draws. Each simulated window starts balanced; the chain carries its state.

## The three proposed tests

| Test | Finding |
|---|---|
| Ceiling | Valid only as a bound on the expected marked gain (M3) under a martingale price, and only approximately checked here. Not valid for virtual price or xcp_profit, and not a pathwise diagnostic for any measure. |
| Shuffle | Removes autocorrelation, but also volatility clustering, and replaces the realized trend by a steady drift. For the legacy pools what "disappears" is +7 points; the sign-randomized null gives -7.5. The test's answer depends on which features the null is allowed to keep. |
| One path | Stronger than stated. For the concentrated pools the spread across seeds of either null (10 to 15 points for legacy) is larger than every contrast, and the May 2026 single-path result changes sign with small input changes. |

## What a design that answers the question would need

- Parameter and fee-policy schedules replayed with state carried forward, starting from the pool's actual inventory, scale, oracle and profit budget.
- Fee receipts and turnover accumulated per trade in the simulator with the same mark and denominator as on chain; swap and liquidity-operation parts of xcp_profit separated.
- The donation mechanism as deployed (share minting, seven-day release, protection rules) and its timing.
- Nulls that separate drift, serial dependence, skewness and sign-dependent volatility, with the end-state contribution reported separately.
- Execution sensitivity: finer grid, synchronized marks, execution cost; a BTC/crvUSD parity driver to separate basis from observation noise.
- The window extended past 5 December, and the final fall reported separately.

## What the review changed

| Review finding | Status | Change |
|---|---|---|
| P0 - P1 does not identify mean reversion; P1 and P2 give opposite signs | confirmed by my recomputation | "mean reversion" and "trend" labels removed; both contrasts shown |
| Donations are not additive | confirmed from the donation-arm table | donation arm moved into the results; "net of donations" described as an adjustment |
| "The rest is donations" is an end-point cancellation | confirmed | claim withdrawn; residuals for all six pools shown |
| Ceiling statement used a two-standard-error cutoff; 13 cells exceed 1 | confirmed | counts reported without the cutoff; "stableswap cells" corrected |
| May 2026 runs are fixed hypothetical policies with a whole-window fee | confirmed | stated in the method |
| Fee and turnover comparison mixed denominators; chain M2 includes liquidity operations | confirmed in the code | "extra 6% of fees" withdrawn; only the counters compared |
| BTC/USD rows assume parity | confirmed | labelled |
| Universal statements false; uncertainty read as absence | confirmed | corrected with signed values and standard errors |
| "Closed-form expectation" was an ensemble mean from the same simulator; three test assertions end in `or True` | confirmed | wording corrected; assertions still to be fixed |
| Harvestable variance inferred from an unresolved observation model | accepted | claim reduced to what the runs show |
| Window summary hides dispersion and dependence; "life" ends 5 December | accepted | ranges and the cutoff stated |
| tBTC explanation unsupported | accepted | stated as not decomposed |
| Holder neutrality of donations unverified | not adopted | the owner treats the donation source as settled |

The review also recomputed all six lifetime M3 and M4 end values, the virtual-price identity, the path-arm properties and the rebalancing benchmarks independently and found them correct.

## Files

Under `/home/george/tmp/minisim-gain-attribution/`: `market/` (price series), `onchain/` (pool panels), `sim/` (simulator, harness, synthetic validation), `runs/` (replays; `runs/README.md` has every table), `review/` (review brief and findings).
