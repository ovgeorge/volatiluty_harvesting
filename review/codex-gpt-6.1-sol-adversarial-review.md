> Header added later; the text below is unedited. This is the output of the independent adversarial review (by another model, Codex gpt-6.1-sol) of the earlier write-up in `report/`, in December 2026; "points" are 100 x log growth, HODL is the 50/50 hold, M1 to M5 and P0 to P5 are explained in `runs/README.md` ("How to read this document").
> It found that P0 minus the mean of P1 does not measure mean reversion, that the plain shuffle gives the opposite sign, and that donations are not additive; section 4 and section 3.2 of the top-level `README.md` are the outcome, and the earlier write-up lists what it changed.
> `README.md` is current; some points here were fixed later (the vacuous test assertions, the 2-standard-error cutoff), so read this file as history.

The draft does not establish a three-way economic attribution. It establishes contrasts between selected counterfactual paths, plus an unexplained on-chain residual.

Below, “points” means 100 × natural-log growth, matching the report’s convention. I made no file changes.

**Confirmed by my own check**

1. **P0−mean(P1) does not identify mean reversion, and its sign cannot classify mean reversion versus trend.**

   **Where:** [Report, split definition](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:57), [paths.py](/home/george/tmp/minisim-gain-attribution/sim/harness/paths.py:35), and `runs/tables/comparison_long.parquet`.

   P1 changes the endpoint, return skewness, sign-dependent volatility relationships, inventory exposure and the terminal scale gap. Preserving absolute returns does not isolate autocorrelation’s contribution.

   My recomputation for legacy WBTC, BTC/USD, `A|real|L|b0`, M3:

   - P0−mean(P1): **−7.518 points**.
   - P0−mean(P2): **+7.002 points**.

   Every legacy pool shows this sign reversal between P1 and P2 on both drivers. The choice of counterfactual changes the economic story.

   The synthetic results directly contradict the proposed sign interpretation: constant product at 60 bp has a planted OU mean-reversion effect of **−0.441 RV/8**, while the strongest planted trend produces **+1.002 RV/8**.

   Benchmark choice also changes the supposed attribution. For legacy WBTC, the P0−P1 contrast is **−7.518 points in M3**, but **−14.295 points against HODL**. The exact identity is:
   `lnM4 = lnM3 − ln cosh(net log return / 2)`.

   **Why it matters:** “Mean reversion contributed nothing” does not follow. Neither does calling every negative contrast “trend.”

   **Fix:** Call this a *sign-randomization contrast*. Specify separate return models for drift, serial dependence, skewness and sign-dependent volatility; report endpoint and terminal-state contributions separately. An endpoint-conditioned experiment would answer another conditional question, not supply a unique causal split.

2. **Donations are not additive. Subtracting their incoming value does not recover the no-donation pool.**

   **Where:** [Report, donation treatment](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:61), [simulator donation implementation](/home/george/tmp/minisim-gain-attribution/sim/upstream-minisim/minisim.cpp:277), and `runs/tables/donation_arm_rows.csv`.

   I joined the saved donation and base runs on pool, driver and parameter set:

   | Configuration | Donation input | Change in simulated M3 |
   |---|---:|---:|
   | Legacy WBTC, BTC/USD | +4.187 | **+5.868** |
   | Legacy WBTC, wrapper | +4.187 | **+6.016** |
   | May WBTC R3, BTC/USD | +0.379 | **−8.661** |
   | May WBTC R3, wrapper | +0.379 | **+6.418** |
   | May tBTC R3, wrapper | +0.350 | **−8.095** |

   Donations change the re-peg budget and therefore subsequent trades, inventory and terminal losses. These interactions exceed the direct transfer in several saved runs.

   Moreover, simulated donations proportionally increase both balances continuously. Actual donations mint shares subject to release and protection rules. The on-chain subtraction instead sums incoming value at `price_scale`; it does not measure the contribution released to holders during the window.

   **Why it matters:** The report’s “on chain net of donations” is an accounting adjustment, not an identified no-donation counterfactual.

   **Fix:** Show direct receipts, share-release accounting and donation-induced strategy changes separately. Put these existing donation-arm results in the main report. A stronger causal claim requires modelling the actual donation mechanism and timing.

3. **“The rest is donations” is contradicted by the report’s own residuals. The legacy endpoint match is a cancellation.**

   **Where:** [Report’s headline conclusion](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:13), `comparison_long.parquet`, and the saved lifetime series.

   Using the draft’s own subtraction, legacy tBTC’s residual is **+9.037 points on BTC/USD** and **+8.823 on the wrapper driver**. May R3 BTC/USD residuals are **−5.755 WBTC, −8.706 cbBTC and −6.417 tBTC**.

   I also recomputed chain-minus-simulator residuals directly at the simulator’s hourly timestamps, avoiding the daily table’s interpolation. Legacy WBTC reaches **+9.518 points on 30 June 2026**, then finishes at **+0.205**. cbBTC reaches **+9.374**, then finishes at **−0.567**.

   The endpoint match also depends on the supply convention: replacing effective supply with total supply changes legacy WBTC’s M3 by approximately **−0.432 points**, comparable to the advertised agreement.

   **Why it matters:** Two near-zero terminal residuals do not identify the mechanism producing returns. Large offsetting errors remain compatible with them.

   **Fix:** Replace “equals the simulator” with the numerical endpoint residual. Show cumulative residual curves, all six pools and supply/mark variants. Keep the residual economically unidentified.

4. **The ceiling conclusion overstates the evidence and silently uses an arbitrary two-standard-error gate.**

   **Where:** [Report’s ceiling result](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:70), [t1_analysis.py](/home/george/tmp/minisim-gain-attribution/sim/validation/t1_analysis.py:28), and `sim/validation/results/t1_ceiling_by_config.csv`.

   The report says no configuration has mean M3 above RV/8. I counted **13 cells whose sample mean exceeds it**, including:

   - CP, 30% volatility, 200 bp: **1.01229 RV/8**.
   - A5, 50%, 100 bp: **1.06412 RV/8**.
   - A20, 50%, 60 bp: **1.11004 RV/8**.

   The actual code selects violations using `mean − 2*se > 1`. That is the undeclared gate behind the headline. Likewise, **132** M1 means exceed one; **128** survive that gate. The denominator of 180 includes constant-product cells, despite the report calling them “stableswap cells.”

   Individual no-donation CP paths reach **1.301 RV/8**. Thus M3 does not support the owner’s proposed pathwise diagnostic either.

   **Why it matters:** A result above the ceiling on one replay cannot establish mean reversion or donations. Failure to cross a two-SE cutoff does not establish a bound.

   **Fix:** State the bound as an expectation claim under explicit assumptions about conditional log returns, self-financing and execution. Separate that claim from sample means and path distributions. Remove the gate and report uncertainty directly.

5. **The May-pool comparison substitutes fixed hypothetical policies for the actual strategy. Starting each regime balanced compounds the mismatch.**

   **Where:** [Configuration construction](/home/george/tmp/minisim-gain-attribution/runs/scripts/s01_make_units.py:56), [rolling-window parameter selection](/home/george/tmp/minisim-gain-attribution/runs/scripts/s01_make_units.py:162), and [report method](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:43).

   Every lifetime parameter set uses a flat fee calibrated from the **entire window’s realized on-chain flow**. For example, WBTC’s lifetime “real” fee is **114.657 bp**, although regime fees average approximately **153, 226, 130 and 61 bp**. R3-labelled headline runs therefore do not necessarily charge R3’s native 130 bp.

   Replacing an oracle-conditioned fee with its volume-weighted average loses the association between fee, direction, edge and market state. Applying that average to randomized paths is another counterfactual.

   The starting-state mismatch is economically large. At regime 4, the actual pools’ BTC/USD marked risky weights are approximately **64%, 70% and 65%**, versus the simulator’s 50%. Merely changing the untouched starting basket from 50/50 to those actual weights changes the regime’s benchmark return by approximately **4.0–5.7 points**.

   **Why it matters:** A chain result falling inside a range of hypothetical fixed-policy outcomes does not validate a replay.

   **Fix:** Replay parameter and policy schedules while carrying simulator state forward. Match initial inventory, scale, oracle and profit budget for conditional comparisons. Retain liquidity movements as an explicit source of unexplained differences, consistent with the requested scope.

6. **The fee and turnover comparison mixes incompatible accounting objects.**

   **Where:** [measures.py](/home/george/tmp/minisim-gain-attribution/sim/harness/measures.py:115), [s04_collect.py](/home/george/tmp/minisim-gain-attribution/runs/scripts/s04_collect.py:63), [on-chain flow accounting](/home/george/tmp/minisim-gain-attribution/runs/scripts/s03_onchain.py:127), and [report’s gross-fee claim](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:120).

   Chain turnover is `Σ(volume / pool value before swap)`. Simulator turnover is `Σnotional / final pool value`. These differ substantially during a falling market. The simulator fee proxy then multiplies that quantity by a time-average fee.

   For legacy WBTC BTC/USD, the stored simulator proxy is **19.654%**, while chain normalized swap fee income is **18.459%**. Their incompatible denominators prevent interpreting this as a fee comparison.

   The headline’s 19.1 versus 12.8 instead compares log `xcp_profit` counters. On chain, that counter includes liquidity-operation increments. I summed the lifetime operation tape: legacy WBTC has **0.012402** of counter growth from liquidity operations, alongside **0.197606** from swaps. Excluding the liquidity increments changes its log counter measure from **19.063 to approximately 18.033 points**.

   **Why it matters:** The stated “extra 6% of gross fees” is not established by like-for-like cash-fee accounting.

   **Fix:** Accumulate actual simulator fee receipts and turnover per trade, using the same mark and contemporaneous denominator as chain. Separate swap and liquidity-operation contributions to M2. Normalizing by LP supply does not remove liquidity-operation fees or inventory effects.

7. **The BTC/USD on-chain rows silently change the asset and numeraire assumptions.**

   **Where:** [market construction](/home/george/tmp/minisim-gain-attribution/market/scripts/build_series.py:26) and [on-chain valuation](/home/george/tmp/minisim-gain-attribution/runs/scripts/s03_onchain.py:112).

   The BTC driver is USD per BTC. The valuation code nevertheless computes:
   `bal_crvusd + bal_wrapper * BTC_USD`.

   This assumes both crvUSD/USD parity and wrapper/BTC parity. The wrapper driver includes both actual bases. Consequently, changing drivers alters the economic instrument and cash valuation, as well as observation quality.

   **Why it matters:** The large simulator differences between drivers cannot be attributed solely to noisy wrapper marks. The BTC/USD rows are parity scenarios, not literal valuations of the actual two assets.

   **Fix:** Label the assumptions explicitly. Construct a BTC/crvUSD parity driver and a consistent USD valuation of both actual holdings, separating wrapper basis, crvUSD basis and observation effects.

8. **The report turns uncertainty into evidence of absence, and several universal statements are numerically false.**

   **Where:** [Report’s first two conclusions](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:11) and [limits](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:164).

   My legacy BTC/USD P1 means and Monte Carlo standard errors are:

   | Pool | Mean M3 | Standard error |
   |---|---:|---:|
   | WBTC | +1.170 | 1.365 |
   | cbBTC | −0.477 | 1.274 |
   | tBTC | +1.729 | 1.368 |

   These do not substantiate a precisely measured, positive harvesting component.

   “Actual minus sign-randomized is negative for every pool” is false: May R3 BTC/USD contrasts are **+0.356, +0.957 and +1.094 points**. May tBTC’s wrapper contrast is also positive.

   “The path term is not distinguishable from zero for any pool” also suppresses materially different ranks: May WBTC R3 wrapper has **only 1 of 64 seeds below actual**, versus 15 for legacy WBTC BTC/USD. These are not equivalent empirical situations, even before questioning the null.

   **Why it matters:** Being inside a seed range neither establishes zero contribution nor supplies an equivalence argument. Monte Carlo uncertainty and uncertainty about the historical return process are different.

   **Fix:** Report signed estimates, distributions and Monte Carlo errors without converting them into “nothing measurable.” Correct the headline ranges and universal statements.

9. **The synthetic “closed-form expectation” is not closed form, and the validations do not establish the claimed identification.**

   **Where:** [Report’s synthetic claims](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:73), [t34_analysis.py](/home/george/tmp/minisim-gain-attribution/sim/validation/t34_analysis.py:14), and [synthetic generators](/home/george/tmp/minisim-gain-attribution/sim/harness/synthetic.py:47).

   T3/T4 define “planted truth” as the difference between two **ensemble means produced by the same simulator**. They do not compute a closed-form concentrated-pool expectation. The factor-of-two discrepancy therefore cannot be described as failure to reproduce that formula.

   T5 generates volatility independently of symmetric Gaussian innovations. Sign randomization preserves that law by construction. It does not validate P1 for a process with asymmetric jumps or volatility responding to past return signs. Those processes can lack return autocorrelation while failing the sign-exchangeability assumption.

   There are also vacuous test assertions: [test_harness.py:64](/home/george/tmp/minisim-gain-attribution/sim/harness/tests/test_harness.py:64) and [line 222](/home/george/tmp/minisim-gain-attribution/sim/harness/tests/test_harness.py:222) end with `or True`.

   **Why it matters:** These tests establish behavior under selected synthetic models, not the economic interpretation assigned to historical contrasts.

   **Fix:** Correct the description. Add skewed independent returns and sign-dependent volatility nulls, independently derived accounting examples, and explicit tests of controller dynamics. Remove the vacuous assertions.

10. **“Harvestable variance” is being inferred from an unresolved observation-and-execution model.**

   **Where:** [Market input documentation](/home/george/tmp/minisim-gain-attribution/market/README.md:25), [report’s variance interpretation](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:91), and [simulator execution loop](/home/george/tmp/minisim-gain-attribution/sim/upstream-minisim/minisim.cpp:235).

   I recomputed legacy WBTC RV/8 across every sampling offset:

   - Wrapper: **3.931 points at 12 s**, versus **3.578–3.678 at 1 minute**.
   - BTC/USD: **3.219 at 12 s**, versus **3.373–3.436 at 1 minute**.

   The discrepancy is not a uniform excess-variance correction. Sparse observations, asynchronous legs, basis movements and reversals interact with the fee band.

   The simulator permits one arbitrage opportunity per slot, at the supplied mark, with no gas, external execution cost or binding size constraint. Re-pegs can create subsequent opportunities. Neither a finer execution grid nor executable-price sensitivity is presented.

   **Why it matters:** Similar CP actual returns under two drivers do not prove that their RV difference is unharvestable noise. Nor do these assumptions isolate the real arbitrage leak.

   **Fix:** Separate observation frequency from execution frequency. Test synchronized marks, source-level prices, grid offsets and execution costs, reporting their effects on the components. The required comparison needs additional replay runs; the saved results do not resolve it.

11. **The window summary understates variation and does not provide independent repetitions or complete observed lifetimes.**

   **Where:** [Report’s window summary](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:139), [window construction](/home/george/tmp/minisim-gain-attribution/runs/scripts/s01_make_units.py:155), and `roll_compact_wrapper.csv`.

   I reproduced the report’s counts and averages. But legacy on-chain 30-day M4 ranges from **−4.827 to +3.219 points**; 90-day M4 ranges from **−3.240 to +5.459**. Means and counts conceal that dispersion.

   Windows overlap, wrappers share the BTC path, and every to-end window shares the final fall. These are repeated exposures to substantially the same episodes, not independent historical draws. Each simulator window also restarts balanced while chain retains its inherited state.

   Finally, “whole life” ends at **5 December 08:48:23**, although stored chain observations continue for approximately **1.91 more days**, and the pools remain live.

   **Why it matters:** Window counts exaggerate the apparent breadth of evidence, and the shared endpoint strongly affects the result.

   **Fix:** Show per-pool window distributions and timelines, identify shared episodes, expose inherited states, and call these “since-funding returns through the common market cutoff.”

**Suspected; not established by the stored comparisons**

12. **The explanation that tBTC differs “because its pool shrank” is unsupported.**

   **Where:** [Report’s tBTC explanation](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:121).

   Proportional resizing alone cannot change dimensionless returns in this homogeneous simulator. Shrinking size could matter through unbalanced withdrawals, donation protection, fixed-size external flow or changed arbitrage conditions. The report does not identify which mechanism operated.

   **Why it matters:** This explanation disposes of the largest legacy residual without accounting for it.

   **Test/fix:** Decompose the operation tape around the withdrawals into inventory changes, liquidity fees, donation release and scale-budget changes. Separate proportional resizing from composition changes. The stored operation tables make the accounting part manageable; causal controller effects require additional replays.

13. **“Donations are neutral for the holder” is an unverified consolidation claim.**

   **Where:** [Report’s holder interpretation](/home/george/tmp/minisim-gain-attribution/report/minisim-yb-btc-pools-gain-attribution.md:63).

   Identifying the donor as a Yield Basis contract does not establish that each LP beneficiary bears the corresponding interest cost in the same proportion or period. Pool-level percentages also do not automatically equal holder-level costs.

   **Why it matters:** The report removes a material transfer using holder-level reasoning while explicitly excluding leverage from its simulator.

   **Test/fix:** Reconcile the payer, beneficiary, ownership weights, timing and denominator in holder-level accounting. Until that is done, report donations as pool inflows and leave holder neutrality unresolved.

The three findings that most change the conclusions are **1: the contrast does not identify mean reversion; 2: donations materially change the strategy and cannot simply be subtracted; and 3: the claimed simulator/on-chain agreement is an endpoint cancellation with large unexplained residuals elsewhere.**

Checks I found sound:

- Independently recomputed all six lifetime M3/M4 endpoint measures from balances, marks and effective supplies; discrepancies were below **2 × 10⁻¹⁶**.
- Verified the stored `D`, scale, supply and virtual-price identity across all funded event rows.
- Verified path-arm preservation properties on stored returns.
- Independently simulated explicit holdings for periodic and all five band rebalancers under the documented fee convention; values matched to floating-point precision.
- Reproduced the rolling summary’s counts and means.
- Found all **462,744 expected terminal rows**, no duplicate run keys, and no non-finite primary return measures.