# Volatility harvesting in Yield Basis BTC pools: what the simulator and the chain say

![Where the LP's result came from: legacy WBTC pool on chain](docs/anatomy_legacy_wbtc_chain.png)

*One pool, fourteen months. Above zero: what the LP earned (fees, donations). Below zero: what it gave up (loss booked when the pool re-pegged, loss not yet booked, and the cost of BTC's 60% fall against simply holding). The thick line is the LP against HODL; the dashed line is the pool's virtual price. Every band is measured, not modelled. The rest of this page explains the bands, shows that a simulator reproduces most of them, and shows which of them you cannot trust on a single price path.*

December 2026. This repository holds a set of experiments on six Yield Basis (YB) BTC/crvUSD pools on Ethereum. The question was: **when such a pool earns money, how much comes from volatility harvesting, how much from mean reversion of the price, and how much from everything else?** We tried to answer it with an arbitrage-only simulator and compared the simulator with what the pools did on chain.

This page is the review. It is written for someone new to Curve and YB who wants to understand what was tried, what held up, what did not, and why. The detailed records are linked from each section.

**The short answer**

- Over one historical path there is no trustworthy way to say "this much was mean reversion". The shuffle tests we started with do not measure it. Two reasonable versions of the test gave opposite signs.
- What can be measured exactly is an accounting split of the pool's result into fees, donations, loss booked at re-pegs, and loss not yet booked. The simulator reproduces three of the four to about one point over the pool's life.
- The fourth, the unbooked loss at the day you stop the clock, depends on where the pool happened to be concentrated when the last big move began. It is not predictable from parameters on one path.
- Donations are not a separate add-on. They pay for re-pegs, which keep the pool near the market price, which earns more fees.

---

## 1. Background in ten minutes

Skip this if you already know how Curve cryptoswap pools work.

**A pool and a liquidity provider (LP).** A pool holds two assets, here crvUSD and a BTC wrapper (WBTC, cbBTC or tBTC). LPs own shares of the pool. Traders swap against it and pay a fee.

**HODL.** The comparison "what if the LP had kept the two assets in a wallet". We use the 50/50 basket by value at the start.

**Arbitrage loss.** When the outside price moves, the pool's quote is stale. An arbitrageur trades against the pool until its price matches the outside price again. The pool sells the asset that went up and buys the one that went down, always a little late. For a constant-product pool (x·y = k), this costs the LP about **RV/8** relative to a perfectly rebalanced portfolio, where RV is the realized variance of the log price (the sum of squared log returns). RV/8 is the natural unit in this study.

**Volatility harvesting.** The same rebalancing, seen from the other side. A portfolio that keeps rebalancing to 50/50 gains from price swings that come back. A pool is such a portfolio, and the fee is what it charges for doing the rebalancing. If fees collected exceed the arbitrage loss, the pool "harvested" volatility.

**How much of RV/8 a fee can recover (κ).** With a fee f the pool only trades when the outside price leaves a band of width about f around the pool price. For a random walk with step volatility σ per block, the fraction of RV/8 recovered as fees is roughly κ = η/(1+η) with η = √2·f/σ. A larger fee recovers more per trade but trades less.

**Mean reversion.** If the price tends to come back, the LP gains twice: fees were collected on the way out and on the way back, and the net move (which costs the LP against HODL) is small. If the price trends, the net move is large and the LP loses against HODL. On a single path you cannot tell a real tendency to come back from luck.

**Concentration, the price scale, and re-pegs.** A Curve cryptoswap pool is deeper than constant product near one price, called the **price scale**. The pools here use a stableswap-type curve with amplification A. At the scale the pool is **1 + A** times as deep as constant product (10× for A = 9, 6× for A = 5), and the depth falls off as the market price moves away. Deeper means more fees and more arbitrage loss per unit of price movement. When the market has moved away, the pool can move its scale toward the market: a **re-peg**. A re-peg makes the loss on the old position permanent, so the contract only allows it when the pool has earned enough profit to pay for it.

**Virtual price and the two profit counters.** The pool tracks an internal value per share, the **virtual price**, measured at the price scale. `xcp_profit` is a counter of everything the pool earned in fees. The virtual price is what is left after re-pegs spent part of it. The rule: re-pegs may spend at most a set share of the profit (half in the older pools).

**Donations.** YB adds value to these pools continuously without taking shares. The money comes from interest that the YB position holders pay, so for the holder it is neutral, but for the pool it is extra budget for re-pegs.

**The simulator.** [minisim](https://github.com/Shimuuar/cryptopool-simulator/tree/minisim/minisim) replays a price series through a pool. At every step an arbitrageur trades the pool to the edge of the fee band if that is profitable. There is no other flow. It implements the price scale, the re-peg rule and donations.

---

## 2. What we measured

All numbers are in **points: 100 × natural-log growth per LP share** over the window, unless a table says otherwise.

| Name | What it is |
|---|---|
| M1, net virtual price | Growth of the pool's internal value per share. |
| M2, fee counter | Growth of `xcp_profit`: fees earned before re-pegs spent any. |
| M3, marked gain | Pool value at the outside price, divided by what a constant-product position would be worth (V₀·√(p/p₀)). Zero means "did exactly as well as a fee-less constant-product pool". |
| M4, LP against HODL | Pool value against the 50/50 basket held from the start. |
| M5, LP against rebalancing | Pool value against a 50/50 portfolio rebalanced by a simple rule, paying 5 bp per rebalance. Ten rules (hourly to monthly, and bands of 0.5 to 10 points). |

The six pools:

| Pool | Launched | A | Fee | Share of profit kept from re-pegs |
|---|---|---|---|---|
| WBTC, cbBTC, tBTC "legacy" (Twocrypto v2.1) | 24 Sep 2025 | 9 | flat 1.00% | 0.5 |
| WBTC, cbBTC, tBTC "May 2026" (v3) | 25 May 2026 | 5 | 1.46–1.70%, then 1.28–3.28%, then flat 1.30%, then an oracle-based policy | 0.30 to 0.49, changed four times |

Windows run from each pool's first liquidity to 5 December 2026. Over the legacy pools' life BTC fell by 0.92 in log terms (about 60%), and RV/8 was 3.2 points on BTC/USD.

Two price series drive the simulator: the wrapper's own price in crvUSD, and BTC/USD. Both are on a 12-second grid.

### How the measures behave

Three pictures are worth having in mind before reading any result.

**Some measures are steady, some are dominated by the path.** Each grey dot below is the simulator on a path with exactly the same sizes of 12-second returns as the real one, but with random signs: same volatility, different direction. The orange dot is the simulator on the real path, the blue diamond is the chain.

![Measures across 64 paths with the same volatility](docs/measure_stability_across_paths.png)

For the May 2026 pools, fees and virtual price sit in a tight cluster and the chain is inside or next to it. For the legacy pools the cluster is wider, but chain and simulator on the real path are close. The open loss and the marked gain spread over tens of points. A single number for marked gain says more about the path than about the pool.

**The open loss is a fixed curve.** Plot the open loss against the distance between market price and price scale, for every day, every pool, chain and simulator: all points fall on one curve per A. So "how much unbooked loss does the pool carry" is the same question as "how far is the market from the scale".

![Open loss against distance from the scale](docs/open_loss_vs_distance.png)

**The benchmark matters as much as the pool.** The LP's result on chain against HODL and against ten rebalancing rules that pay 5 bp per rebalance:

![LP on chain against HODL and rebalancing rules](docs/lp_against_benchmarks_chain.png)

In a falling market a rebalancer keeps buying the falling asset, so it does worse than HODL, and the LP looks better against it than against HODL. The spread between benchmarks is 7 to 8 points for the legacy pools: as large as the effects we wanted to attribute. Always say which benchmark a number is against.

---

## 3. The experiments, in the order we did them

### 3.1 Is the simulator the same pool as the one on chain?

Before any economics we checked the mechanics.

- **Curve parameter.** We re-computed 300 real swaps per pool with the simulator's formulas. With the on-chain A (9 or 5) the outputs match to the last unit of the token; with A off by one they miss by about 1%. So the simulator's A is the on-chain A. → `runs/scripts/s00_check_A_convention.py`, `runs/tables/A_convention_summary.csv`
- **Two simulator bugs found.** With more than one thread, upstream minisim silently drops configurations (27 of 100 in one test). Its JSON writer also ignores the output-stride option. We always run one thread per process, and `sim/patches/0001` fixes the output only. The patched binary reproduces the upstream results byte for byte.
- **On-chain data.** Every stored pool state was checked against raw contract storage: 20,351 rows, no mismatch. → `onchain/README.md`

### 3.2 Does the harness measure what it claims? (synthetic paths)

We generated price paths with known properties and checked that the measures recover them. → `sim/validation/README.md`

- On a pure random walk, a constant-product pool's marked gain lands within 0.001–0.05 RV/8 of the κ formula.
- The value identity "pool value = virtual price × a known function of distance from the scale" holds to 7·10⁻¹⁶.
- With planted mean reversion or planted trend, a constant-product pool shows the expected difference against the random walk. A concentrated pool shows the right sign but the size is off by up to a factor of two.

The last line was the first warning: **concentration interacts with the path in a way the simple formulas do not capture.**

### 3.3 The three tests we were asked to run

**Ceiling test.** *"If the arbitrage-only yield exceeds RV/8, the excess is not harvesting."* For constant product this is right. For a concentrated pool the fair ceiling is depth-weighted, not RV/8, and the virtual price can sit far above RV/8 while the marked gain does not (in 132 of 180 synthetic settings the mean virtual-price growth exceeded RV/8; the marked gain did so in 13, by at most 11%). The clean statement is in currency: for an arbitrage-only pool without donations on a driftless price, expected pool value minus HODL is at most zero, whatever A, fee or re-peg rule.

**Shuffle test.** *"Shuffle the returns to destroy autocorrelation and rerun. What survives is harvesting; what disappears was mean reversion."* We built five versions: random sign flips of each return (keeps every |return|, removes direction), a plain shuffle (keeps the net move), block shuffles, block sign flips and time reversal, 64 seeds each. For the legacy WBTC pool the marked gain was:

| Path | Marked gain |
|---|---:|
| Actual | −6.35 |
| Sign-flipped, mean of 64 (standard deviation 10.9) | +1.17 |
| Shuffled, mean of 64 | −13.35 |

![The shuffle test with two nulls](docs/shuffle_test_two_nulls.png)

So "actual minus null" is −7.5 with one null and +7.0 with the other. **The test does not identify mean reversion.** The plain shuffle keeps the whole −0.92 net move and spreads it evenly, which is a steady downtrend, not a neutral path. The sign flip removes the net move altogether. Neither is "the same market without serial dependence". Later we found that both differences are almost entirely the unbooked loss at the end date (section 3.5).

For a constant-product pool the tests behave: actual 3.13 against 3.02 ± 0.08 for sign flips. The trouble is specific to pools with a price scale.

**One-path caveat.** *"A historical replay is a single draw of the net move."* Confirmed strongly. Across sign-flipped paths with identical volatility, the marked gain of the legacy pool has a standard deviation of 9 to 12 points, several times the size of any effect we were looking for.

### 3.4 An outside review overturned the first report

We asked a different model (Codex) to attack the draft. It was right on the main points, and we checked each one ourselves before accepting it:

- the two nulls disagree in sign (above), so the "mean reversion" number in the draft meant nothing;
- "the rest is donations" was true only at the end date, where two larger gaps happened to cancel;
- the ceiling claim leaned on a 2-standard-error cutoff nobody had derived;
- a "closed-form" expected value used to validate the harness was really an average from the same simulator.

The review is in `review/`, and the earlier report in `report/` carries a table of what changed. That report predates sections 3.5 to 3.7 below; where they differ, this page is current.

### 3.5 What does work: an exact accounting split

Instead of asking what the pool *would* have earned on other paths, split what it *did* earn. These hold exactly, day by day, on chain and in the simulator:

```
net virtual price  =  fees  +  donations  −  loss booked at re-pegs
marked gain        =  net virtual price  −  open loss
LP against HODL    =  marked gain  −  ln cosh(net log move / 2)
```

The **open loss** is the gap between the pool's value at its own scale and its value at the market price. It is a pure function of A and the distance between market price and scale. A re-peg moves loss from "open" to "booked", one for one.

![Legacy WBTC pool: the four terms day by day](docs/terms_legacy_wbtc_btc_usd.png)

*Legacy WBTC pool, BTC/USD path.*

Legacy pools at 5 December 2026, BTC/USD path. "Sim" is the simulator with the realized donation rate.

| Pool | Source | Fees | Donations | Re-peg loss | Net virtual price | Open loss | Marked gain | LP vs HODL |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| WBTC | chain | 19.06 | 4.19 | 12.28 | 10.97 | 12.93 | −1.96 | −12.16 |
| | sim | 17.60 | 4.19 | 11.81 | 9.97 | 10.45 | −0.48 | −10.69 |
| | sim, no donations | 12.76 | 0 | 5.66 | 7.10 | 13.45 | −6.35 | −16.55 |
| cbBTC | chain | 18.71 | 4.17 | 12.04 | 10.84 | 13.47 | −2.63 | −12.84 |
| | sim | 17.80 | 4.17 | 11.89 | 10.08 | 10.45 | −0.37 | −10.58 |
| tBTC | chain | 20.84 | 4.16 | 13.75 | 11.26 | 4.34 | +6.92 | −3.29 |
| | sim | 17.78 | 4.16 | 11.87 | 10.07 | 10.45 | −0.38 | −10.59 |

What to read from it:

- **An arbitrage-only simulator reproduces fees, re-peg loss and virtual price** of the WBTC and cbBTC pools to within 0.5 to 1.8 points over 14 months. Day by day the gap in each term has a root-mean-square of 0.3 to 1.1 points.
- **Donations buy tracking.** Compare the two simulator rows for WBTC. Adding 4.2 points of donations raised re-peg spending by 6.2, cut the average distance from the market from 17% to 8%, and raised fees by 4.8. You cannot subtract donations from the result and call the rest "the pool".
- **The LP lost against HODL mainly because BTC fell 60%.** The net-move term alone is −10.2 points. That is path, not pool design.
- **The open loss is where chain and simulator disagree**, and tBTC on chain is different from its two siblings. Section 3.6 explains why.

Code: `runs/scripts/s09_terms.py`; tables: `runs/tables/terms_terminal.csv`, `runs/tables/terms_sim_minus_chain.csv`.

### 3.6 The May 2026 pools and the November fall

The May 2026 pools changed fee, profit share and re-peg step four times. minisim takes one parameter set per run, so we added a parameter schedule (`sim/patches/0002`) that switches parameters at given times and carries the pool state through. It has its own tests, each of which was shown to fail against a deliberately broken build (`runs/sched_README.md`).

![May 2026 WBTC pool: the four terms day by day](docs/terms_may26_wbtc_btc_usd.png)

*May 2026 WBTC pool, BTC/USD path.*

| Pool | Source | Fees | Re-peg loss | Net virtual price | Open loss | Marked gain |
|---|---|---:|---:|---:|---:|---:|
| WBTC | chain | 6.05 | 4.25 | 2.17 | 5.86 | −3.69 |
| | sim | 5.42 | 3.13 | 2.67 | 2.89 | −0.22 |
| cbBTC | chain | 6.64 | 4.72 | 2.26 | 8.89 | −6.63 |
| | sim | 5.58 | 3.32 | 2.61 | 2.67 | −0.06 |
| tBTC | chain | 5.45 | 3.84 | 1.96 | 6.24 | −4.28 |
| | sim | 5.72 | 3.19 | 2.88 | 2.79 | +0.09 |

Again fees and virtual price agree to about a point, and the open loss does not. The reason is visible in the last month. BTC fell about 43 log points between 4 November and 4 December. What mattered was where each pool's scale sat on 1 November:

| Pool | Market price minus scale on 1 Nov, chain | Same, sim | Open loss on 4 Dec, chain | Same, sim |
|---|---:|---:|---:|---:|
| WBTC legacy | +1.2 | +8.6 | 8.9 | 5.6 |
| tBTC legacy | +8.0 | +8.6 | 1.4 | 5.8 |
| WBTC May 2026 | +7.6 | +13.5 | 3.7 | 1.0 |
| cbBTC May 2026 | −0.2 | +7.4 | 6.5 | 1.0 |

![Distance from the scale and open loss through the November fall](docs/november_fall_distance_and_open_loss.png)

A pool whose scale lagged below the market got a head start when the market fell toward it. A pool that had tracked the market well took the fall from the first day. The tBTC legacy pool on chain kept re-pegging through the fall, which the simulator did not; we have not established why it could afford to.

Across 64 sign-flipped paths the open loss at the end ranges from 0 to 10–17 points for the May 2026 pools and from 0 to 24–50 for the legacy pools, while the virtual price moves by a fraction of that. **The open loss on a given date is one unfinished excursion. Do not rank parameter sets by it on a single path.**

### 3.7 Is all the flow arbitrage?

The simulator has only arbitrage. A separate study classified every real swap by whether the outside price was beyond the pool's fee band just before it. Fee income by class over each pool's life:

| Pool | Gap-closing (arbitrage) | Inside the band | Wrong side | Band unknown | Simulator |
|---|---:|---:|---:|---:|---:|
| WBTC legacy | 16.38 | 1.67 | 0.41 | – | 17.3–17.9 |
| cbBTC legacy | 16.52 | 1.54 | 0.29 | – | 17.4–17.8 |
| tBTC legacy | 17.68 | 1.34 | 0.20 | – | 16.8–17.8 |
| WBTC May 2026 | 3.53 | 0.53 | 0.06 | 1.35 | 5.3–5.5 |
| cbBTC May 2026 | 4.49 | 0.64 | 0.06 | 0.96 | 5.5–5.6 |
| tBTC May 2026 | 3.60 | 0.35 | 0.02 | 1.15 | 5.7–5.8 |

Non-arbitrage flow is about a tenth of fees in the legacy pools: small, but real. The simulator's ideal arbitrageur earns the pool about a point more than real arbitrageurs did, because real ones stop short of the band edge. The split depends on which clock you use for the outside price, and no model we have predicts this flow under different parameters. → `runs/tables/flow_class_fee_share.csv`. These are per-pool totals taken from a separate study of native flow; the per-swap classification is not part of this repository, so this table is stored, not rebuilt.

---

## 4. Where this leaves the original question

| Question | Status |
|---|---|
| How much did the pool earn in fees, lose at re-pegs, receive in donations? | Measured exactly, chain and simulator, and they agree to about a point. |
| How much of the fee income is "harvesting"? | Fees against depth-weighted RV/8 can be computed (the "leak"). On BTC/USD the legacy pools' fees are within about a point of it. On the wrapper price series fees fall 4–5 points short, because that series has extra 12-second noise that fees do not capture. |
| How much is "mean reversion"? | Not identified. Realized timing (what this path did to the pool) is measurable; an expected gain from mean reversion is not, from one path. BTC/USD variance ratios in this window were computed once at 0.98–1.06 from one minute to seven days (not independently rechecked): there is no measurable serial dependence at those horizons. The "trend" is one large net move. |
| Can the simulator choose A and fee? | Not from arbitrage-only runs. On a driftless price the best an arbitrage-only pool can do against HODL is not to trade. A choice of A and fee needs a model of the non-arbitrage flow and of what LPs are paid for. |
| Is the simulator usable for these pools? | For fees, re-peg spending and virtual price, yes, when donations are included at their real rate and parameters follow their real schedule. For the marked value on a particular day, only as a distribution. |

Open items: why the tBTC legacy pool could re-peg through November; results at a cutoff before the fall and after 5 December; replaying the measured in-band swaps through the simulator.

---

## 5. Mistakes worth learning from

1. **We trusted a test because its logic sounded right.** "Shuffle and see what disappears" is sound for a memoryless pool. A pool with a price scale has memory, and the test then measures where the pool was standing at the end.
2. **We subtracted donations instead of simulating them.** The gap between chain and simulator looked like 8 points of unexplained behaviour on some days. With donations inside the simulator it was 0.4.
3. **We read a difference at one end date.** Two errors cancelled on 5 December and looked like agreement.
4. **Tests that could not fail.** Three assertions in the first harness ended in `or True`. Two of them were asserting something false. They are fixed, and the later tests were each run against a broken build first.
5. **A cutoff nobody derived.** "Mean minus two standard errors above 1" decided what counted as a violation. Replaced by the full table.
6. **An independent review was worth more than more of our own checking.** Use a different reviewer, give it the code and data, not your conclusion.

---

## 6. Reproducing the results

```sh
git clone https://github.com/ovgeorge/volatiluty_harvesting.git && cd volatiluty_harvesting
./reproduce.sh quick 8        # 8 parallel processes
```

Needs `git`, `make`, `g++` with C++20, `curl` and [`uv`](https://docs.astral.sh/uv/). The script:

1. fetches the upstream simulator at the pinned commit, applies the two patches and builds three binaries (`sim/build.sh`);
2. downloads the input data, about 230 MB, and checks every file against `data/SHA256SUMS` (`data/fetch.sh`);
3. runs the 84 tests;
4. computes the on-chain measures, builds the simulator configurations from chain data (parameter changes, daily donation rates), runs the simulator, and collects the tables;
5. builds the term tables of sections 3.5 and 3.6 and redraws every figure on this page.

`quick` runs the real price path only (12 simulator tasks). `full` adds the 64 sign-randomized paths per pool and price series (780 tasks; this was run on a cluster). In quick mode the grey dots of the stability figure keep their stored values.

**Checked on 12 December 2026 from a fresh clone:** `./reproduce.sh quick 24` finished in about three and a half minutes including the build, all 84 tests passed, and every regenerated number in the term tables and the simulator tables was identical to the stored one (maximum absolute difference 0.0); the figures came out byte-identical. After a run, `terms_terminal.csv` and the two related tables hold only the rows this pipeline rebuilds (the state-carrying replay); the stored versions also carry rows from the wider sweep.

**What is reproduced from the data bundle, and what is stored.**

| Result | How to get it |
|---|---|
| Sections 3.5, 3.6; all figures | `./reproduce.sh` |
| Fee income by flow class (3.7) | Stored per-pool totals only (`runs/tables/flow_class_fee_share.csv`). |
| Parameter check of 3.1 | `sim/py runs/scripts/s00_check_A_convention.py` (after the data fetch) |
| Shuffle test of 3.3 and the wider sweep (26,964 simulator tasks: every fee level, five kinds of path, rolling windows) | `sim/py runs/scripts/sweep.py --procs N` then `s04_collect.py`, `s05_compare.py`, `s06_tables_figs.py`. Cluster-scale. The summaries are stored in `runs/tables/` (`comparison_main_*.csv`, `null_arms_life_by_seed.csv`) and the full record is `runs/README.md`. |
| Synthetic validation of 3.2 | Scripts in `sim/validation/`; they generate their own paths (15 GB) and were run on a cluster. Result tables and figures are stored there. |
| The inputs themselves | Not reproducible from this repository. The price series were built from a block-level price panel (`market/scripts`, `market/README.md`), and the pool tables from Ethereum logs and state reads (`onchain/scripts`, `onchain/README.md`). Those scripts are included as a record of how; they need the primary data (`VH_DATASETS`) and an archive node (`ETH_RPC_URL`). |

Seeds are fixed (`SeedSequence([20261210, arm, block length, seed index])`), and the simulator is always run single-threaded, so results do not depend on the number of processes.

## 7. What is in the repository

```
README.md              this review
reproduce.sh           one command from clone to tables and figures
requirements.txt       pinned Python packages (used through sim/py)
data/                  fetch.sh and checksums of the input data bundle
docs/                  figures of this page and make_figures.py
sim/
  build.sh             fetches upstream minisim at the pinned commit, applies the patches, builds
  patches/             0001 output-only fix; 0002 parameter schedule
  harness/             Python driver: path transformations, measures, rebalancing benchmarks, tests
  validation/          synthetic-path checks (README, scripts, result tables, figures)
market/                how the 12-second price series were built
onchain/               how the pool tables were built and reconciled; pools.md describes each pool
runs/
  scripts/             s00..s12: replays, on-chain measures, comparison, term accounting
  README.md            full record of the lifetime replays
  sched_README.md      the state-carrying replay and its tests
  tables/              result tables
  units/, units_sched/ the exact configurations that were run
report/                the first written report (before sections 3.5 to 3.7)
review/                the theory note we started from, the brief to the reviewer, the adversarial review
```

The upstream simulator source is not redistributed here; `sim/build.sh` fetches it, and its own licence applies.

---

## 8. Glossary

| Term | Meaning |
|---|---|
| A | Amplification of the stableswap-type curve. Depth at the scale is 1 + A times constant product. |
| Arbitrage-only | The only trades are those that bring the pool price back to the edge of the fee band. |
| Donation | Value added to the pool without minting shares to the donor. Here funded by YB holders' interest. |
| HODL | Holding the starting 50/50 basket untouched. |
| Leak | Fees minus depth-weighted RV/8: how much of the arbitrage loss the fee did not recover. |
| Open loss | Pool value at its own scale minus pool value at the market price; not yet booked by a re-peg. |
| Point | 100 × natural-log growth. 1 point is about 1%. |
| Price scale | The price around which the pool is concentrated. |
| Re-peg | The pool moving its price scale toward the market, paid from earned profit. |
| RV, RV/8 | Realized variance of the log price; one eighth of it is the constant-product arbitrage loss. |
| Variance ratio | Variance of long-horizon returns over the sum of short-horizon variances. 1 for a random walk, below 1 for mean reversion, above 1 for trend. |
| Virtual price | The pool's internal value per share, measured at the price scale. |
| `xcp_profit` | The pool's counter of gross profit from fees, before re-pegs spend any of it. |
| z | ln(market price / price scale): how far the market is from where the pool is concentrated. |
| κ | Share of RV/8 that a fee recovers on a random walk, about η/(1+η) with η = √2·fee/σ per block. |
