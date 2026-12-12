# Volatility harvesting in Yield Basis BTC pools: what an arbitrage-only simulator and the chain say

![Where the LP's result came from: legacy WBTC pool on chain](docs/anatomy_legacy_wbtc_chain.png)

*One Curve pool (WBTC/crvUSD, used by Yield Basis) over fourteen months, per pool LP share. Above zero: fees, and donations (a transfer from YB's own interest payments, not income). Below zero: loss booked when the pool re-pegged, loss not yet booked, and what BTC's 60% fall cost a liquidity provider compared with holding the starting 50/50 basket. The thick line is the LP against that 50/50 hold; the dashed line is the pool's virtual price. On 1 November 2026 the LP was 7.5 points ahead of the 50/50 hold; five weeks and one fall later, 12.2 behind.*

This repository studies the six Yield Basis (YB) BTC/crvUSD pools on Ethereum, from each pool's launch to 5 December 2026, with a simulator in which the only traders are arbitrageurs. It was written in December 2026. Everything on this page can be rebuilt with one command (section 7).

**Scope.** "LP" here means a holder of the plain pool LP token. YB's leverage on top of the pool is outside this study, with one consequence to keep in mind: the pool share's value includes the donations it received but not the interest that paid for them. The simulator has no flow other than arbitrage.

## The questions and the answers

**1. Where does an LP's gain or loss against a 50/50 hold come from?**
Fees add. Losses from re-pegging and the net move of the price subtract. In the legacy WBTC pool fees brought +19 points and re-pegging losses took −25. Donations also raise the pool share (+4), but they are not income: YB pays them from the interest on its own crvUSD debt, so for a YB holder they are money moved from one pocket to the other.¹ → [section 3.1](#31-the-accounting-split)

**2. Does a simulator with arbitrageurs only reproduce the pools?**
Fees and virtual price: yes, to within about a point and a half.² How far the pool sits from the market on a given day, and so what the LP share is worth that day: no. → sections 3.2, 3.3

**3. Do fees pay for the loss to arbitrage, and is anything harvested on top?**
Fees covered 96% to 102% of it in the three legacy pools, so they paid for the loss and harvested nothing on top. In the younger May 2026 pools fees were 106% to 125% of the loss. The loss itself was small, about 5 points of the LP share's value in six months, so the surplus is 0.3 to 1.3 points of that value (for the cbBTC pool: fees 6.6, loss 5.3).³ → section 3.4

**4. How much of the result is due to mean reversion of the price?**
One price history cannot tell. The two usual "shuffle the returns" tests give opposite signs. → section 4

**5. Is the swap flow all arbitrage?**
Mostly. About nine tenths of the legacy pools' swap fees came from swaps that closed a price gap. → section 3.5

**6. Can this simulator choose A and the fee?**
No. With arbitrage as the only flow, the pool cannot beat the 50/50 hold on average. Choosing parameters needs a model of the other flow. → section 5

<sub>¹ Over the pool's life to 5 December 2026: fees +19.1, donations +4.2, re-peg loss booked −12.3 and not yet booked −12.9, net price move −10.2; total −12.2.
² With the real donations and parameter changes fed in. The exception is the legacy tBTC pool, whose fees the simulator puts 3.2 points low.
³ Fees divided by the loss to arbitrage at the pool's actual depth, measured against BTC/USD. Against the wrapper tokens' own noisier prices the cover is 74% to 87% (1 to 5 points short).</sub>

All numbers are in **points: 100 × natural-log growth per LP share since the start of the window** (1 point ≈ 1%). Gains are positive and losses negative, except in columns explicitly named "loss" or "cost", where a positive number is a loss.

---

## 1. Background in ten minutes

Skip this if you know how Curve cryptoswap pools work.

**Pool and LP.** A pool holds two assets, here crvUSD and a BTC wrapper (WBTC, cbBTC or tBTC). LPs own shares of the pool. Traders swap against it and pay a fee that stays in the pool.

**50/50 hold.** The comparison "what if the LP had kept the two assets in a wallet": the basket that was half crvUSD and half BTC by value at the start, never rebalanced. (Often called HODL; we avoid the word because it can be read as holding BTC only.)

**Loss to arbitrage.** When the outside price moves, the pool's quote is stale. An arbitrageur trades against the pool until its price matches the outside price again. The pool always sells the asset that went up and buys the one that went down, slightly late. For a constant-product pool (x·y = k) this costs the LP about **RV/8** compared with a portfolio rebalanced for free, where RV is the realized variance of the log price (sum of squared log returns over the window). RV/8 is the natural yardstick in this study. For the legacy pools' life, RV/8 on BTC/USD was 3.2 points.

**Volatility harvesting.** The same rebalancing seen from the other side. A portfolio that keeps rebalancing to 50/50 gains when the price swings and comes back. A pool is such a portfolio, and the fee is what it charges for the rebalancing. Fees above the loss to arbitrage are "harvested".

**How much a fee recovers.** With fee *f* the pool trades only when the outside price leaves a band of about ±*f* around the pool price. For a random walk whose standard deviation per 12-second step is σ, the share of RV/8 recovered as fees is about κ = η/(1+η), with η = √2·*f*/σ. A larger fee earns more per trade and trades less often.

**Mean reversion and trend.** If the price tends to come back, the LP gains twice: fees were collected out and back, and the net move, which is what costs the LP against the 50/50 hold, is small. If the price trends, the net move is large. On one history you cannot tell a tendency to come back from luck.

**Concentration, price scale, re-peg.** A cryptoswap pool is deeper than constant product around one price, its **price scale**. "Deeper" means: for the same pool value, a given small price change needs a larger trade. The YB pools use a stableswap-type curve with amplification A; at the scale they are **1 + A** times as deep as constant product (10× for A = 9, 6× for A = 5), and depth falls off as the market moves away. More depth means more fees and more loss to arbitrage for the same price movement. When the market has moved away, the pool can move its scale toward the market. This is a **re-peg**. It makes the loss on the old position permanent, so the contract allows it only while the pool keeps a set share of its accumulated profit.

*Units of A.* A here is the usual stableswap amplification. The contracts store it multiplied by 10,000 (90,000 and 50,000). We checked against real swaps that the simulator's A = 9 and 5 are the on-chain values (section 6).

**Virtual price and the fee counter.** The pool tracks its value per share measured at the price scale: the **virtual price**. A second on-chain number, `xcp_profit`, counts all fee income and never goes down. Virtual price growth is the fee counter's growth, plus donations, minus what re-pegs gave up.

**Donations.** YB adds value to these pools continuously without receiving shares. The money is the interest on the crvUSD that YB borrows to lever its position, a cost borne by YB's own holders. So a donation is a transfer, not a return: it raises the value of the pool share by what the same holders paid as interest. We show donations as a separate line and never count them as earnings of the pool. They still matter for the pool's behaviour, because they are extra budget for re-pegs (section 3.2).

**The two pool generations.**

| | Legacy (Twocrypto v2.1) | May 2026 (v3) |
|---|---|---|
| Pools | WBTC, cbBTC, tBTC | WBTC, cbBTC, tBTC |
| First liquidity | 24 Sep 2025 | 25 May 2026 |
| A | 9 | 5 |
| Swap fee | flat 1.00% | four periods: 1.46–1.70% (rises with imbalance); 1.28–3.28% from mid/late August; flat 1.30% from 7 September; set per trade by an external policy contract from 21 November (0.6–1.0% charged on average) |
| Share of profit a re-peg must leave in the pool | 0.5 | 0.30 to 0.49, different in each of the four periods |
| Largest single re-peg step | a fifth of the distance to the market | capped at 0.5%, then 0.6% |

Details per pool: [`onchain/pools.md`](onchain/pools.md).

---

## 2. Method

**Windows.** Each pool from first liquidity to 5 December 2026, 08:48 UTC, where our price series ends. The end date falls in the middle of a sharp fall; section 3.3 shows how much that matters. Over the legacy window BTC fell 0.92 in log terms (−60%); over the May 2026 window 0.54 (−41%).

**Prices.** Two series on a 12-second grid: BTC/USD, and each wrapper's own price in crvUSD. Unless a table says otherwise, numbers are for BTC/USD. Section 3.4 shows where the choice matters.

**On-chain side.** Pool state after every event, decoded from Ethereum logs and checked against raw contract storage (section 6). Value per LP share is pool balances at the outside price divided by LP supply, so deposits and withdrawals by other LPs do not enter.

**Simulator.** [minisim](https://github.com/Shimuuar/cryptopool-simulator/tree/minisim/minisim), with the pool's curve, fee and re-peg rule. Its assumptions:

- one arbitrageur trades at every 12-second step, up to the edge of the fee band, with no gas cost and no size limit;
- no other swaps, and no deposits or withdrawals;
- the pool starts balanced at the first price;
- donations arrive as a continuous rate.

We added two patches: one fixes output only, the other lets parameters change during a run (needed for the May 2026 pools). Unless stated otherwise, **"simulator" on this page means one specific run per pool**: the pool's real parameter history, and the real donations of each UTC day spread evenly over that day. "Simulator, no donations" is the same run with donations switched off.

**Benchmarks.** The 50/50 hold, and ten portfolios that rebalance to 50/50 by a simple rule (every hour to every 30 days, or whenever weights drift by 0.5 to 10 percentage points), paying 0.05% of the amount traded.

---

## 3. Results

### 3.1 The accounting split

Three identities connect the quantities, day by day, on chain and in the simulator:

```
virtual price growth  =  fees + donations − loss booked at re-pegs
marked gain           =  virtual price growth − open loss
LP against 50/50 hold =  marked gain − cost of the net price move
```

What each term is, and how it is obtained:

| Term | Meaning | Obtained from |
|---|---|---|
| Fees | Growth of the pool's fee counter `xcp_profit`. | Read from chain / simulator. |
| Donations | Sum of each donation divided by pool value at that moment. | Donation events / simulator input. |
| Virtual price growth | Growth of pool value per share at the price scale. | Read from chain / simulator. |
| Loss booked at re-pegs | What re-pegs gave up. | **Defined** by the first identity (fees + donations − virtual price growth). |
| Marked gain | Pool value at the outside price, relative to V₀·√(P/P₀), which is what a fee-less constant-product position would be worth. Zero means "kept pace with a fee-less constant-product pool". | Balances and outside price. |
| Open loss | Loss the pool carries because the market is away from its scale, not yet booked by a re-peg. | **Defined** by the second identity. |
| Cost of the net price move | ln cosh(x/2), x = log price change since the start: how far a fee-less constant-product position falls behind the 50/50 hold. Depends on the price path only. | Outside price. |

Because two terms are defined by the identities, the identities themselves cannot fail. The real check is this: by the pool's math, the open loss must be a fixed function of A and of the distance between market price and scale, with nothing left over. It is, for every pool and day, on chain and in the simulator:

![Open loss against distance from the scale](docs/open_loss_vs_distance.png)

So "how much unbooked loss does the pool carry" is the same question as "how far is the market from the scale".

**Worked example, legacy WBTC pool on chain, 24 Sep 2025 to 5 Dec 2026:**

```
fees 19.06 + donations 4.19 − re-peg loss 12.28  =  10.97  virtual price growth
10.97 − open loss 12.93                          =  −1.96  marked gain
−1.96 − cost of net move 10.21                   = −12.16  LP against 50/50 hold
```

**All six pools on chain at 5 December 2026:**

| Pool | Fees | Donations | Re-peg loss | Virtual price growth | Open loss | Marked gain | Cost of net move | LP vs 50/50 hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| WBTC legacy | 19.06 | 4.19 | 12.28 | 10.97 | 12.93 | −1.96 | 10.21 | −12.16 |
| cbBTC legacy | 18.71 | 4.17 | 12.04 | 10.84 | 13.47 | −2.63 | 10.21 | −12.84 |
| tBTC legacy | 20.84 | 4.16 | 13.75 | 11.26 | 4.34 | +6.92 | 10.21 | −3.29 |
| WBTC May 2026 | 6.05 | 0.38 | 4.25 | 2.17 | 5.86 | −3.69 | 3.55 | −7.24 |
| cbBTC May 2026 | 6.64 | 0.35 | 4.72 | 2.26 | 8.89 | −6.63 | 3.55 | −10.18 |
| tBTC May 2026 | 5.45 | 0.35 | 3.84 | 1.96 | 6.24 | −4.28 | 3.56 | −7.84 |

The fee counter includes a small amount that is not swap fees (fees on liquidity operations): swap fees alone are 18.46 of the 19.06 for legacy WBTC and 5.47 of 6.05 for May 2026 WBTC.

**The benchmark matters as much as the pool.** The same on-chain result against the 50/50 hold and the ten rebalancing rules:

![LP on chain against the 50/50 hold and rebalancing rules](docs/lp_against_benchmarks_chain.png)

In a falling market a rebalancer keeps buying the falling asset and ends below the 50/50 hold. So the LP looks 7 to 8 points better against the best rebalancer than against the hold in the legacy pools, and about 2.4 points better in the May 2026 pools. Always say which benchmark a number is against.

### 3.2 Simulator against chain

![Legacy WBTC pool: four terms day by day](docs/terms_legacy_wbtc_btc_usd.png)

*Legacy WBTC pool.*

![May 2026 WBTC pool: four terms day by day](docs/terms_may26_wbtc_btc_usd.png)

*May 2026 WBTC pool. Donations are small here (0.4 points), so the two simulator lines nearly coincide.*

**Simulator minus chain** at 5 December 2026, and in brackets the root-mean-square of the daily difference over the pool's life:

| Pool | Fees | Re-peg loss | Virtual price growth | Open loss |
|---|---:|---:|---:|---:|
| WBTC legacy | −1.2 (0.8) | −0.1 (0.4) | −1.1 (0.4) | −3.6 (0.8) |
| cbBTC legacy | −1.2 (0.8) | −0.3 (0.4) | −0.9 (0.4) | −3.0 (0.8) |
| tBTC legacy | −3.2 (0.9) | −1.6 (0.4) | −1.6 (0.5) | +5.1 (0.5) |
| WBTC May 2026 | −0.6 (0.4) | −1.1 (0.3) | +0.5 (0.1) | −3.0 (0.6) |
| cbBTC May 2026 | −1.1 (0.8) | −1.4 (0.6) | +0.4 (0.3) | −6.2 (1.2) |
| tBTC May 2026 | +0.3 (0.1) | −0.7 (0.1) | +0.9 (0.1) | −3.5 (0.4) |

Reading it:

- **Fees and virtual price.** The simulator tracks the chain day by day to under a point (root-mean-square) and ends 0.3 to 1.6 points away. The exception is the fees of the legacy tBTC pool, 3.2 short; that gap is largest at the end date. Donations are an input to the simulator, so their agreement is not a result.
- **Re-peg loss.** For the May 2026 pools the chain gave up 20% to 40% more than the simulator (4.25 against 3.13 for WBTC).
- **Open loss.** Close for most of the life (root-mean-square 0.4 to 1.2), far apart at the end. Section 3.3.
- **The three legacy simulator runs are nearly one experiment.** They share the BTC/USD path and the same parameters and differ only in the donation series. Their agreement with each other is not three confirmations.

**Donations change the pool's behaviour, they are not just added to the result.** Legacy WBTC pool:

| | Fees | Donations | Re-peg loss | Virtual price growth | Open loss | Average distance from scale |
|---|---:|---:|---:|---:|---:|---:|
| Simulator, no donations | 12.76 | 0 | 5.66 | 7.10 | 13.45 | 17.3% |
| Simulator | 17.85 | 4.19 | 12.21 | 9.83 | 9.38 | 7.9% |
| Chain | 19.06 | 4.19 | 12.28 | 10.97 | 12.93 | 8.0% |

Adding 4.2 points of donations let the simulated pool spend 6.6 more on re-pegs, stay twice as close to the market, and earn 5.1 more in fees. This is a property of the simulator, where all fees come from arbitrage, so a pool nearer the market mechanically earns more. The chain row is consistent with it but is not a test of it: there is no on-chain pool without donations to compare.

### 3.3 The unbooked loss depends on the day you stop

BTC/USD fell 55 log points (−42%) between 4 November and 5 December 2026. The legacy WBTC pool on chain:

| Date | BTC log change since launch | Virtual price growth | Open loss | LP vs 50/50 hold |
|---|---:|---:|---:|---:|
| 1 Nov 2026 | −37 | 9.20 | 0.01 | +7.45 |
| 21 Nov | −63 | 10.18 | 4.53 | +0.72 |
| 1 Dec | −63 | 10.52 | 4.50 | +1.11 |
| 4 Dec | −79 | 10.79 | 8.91 | −5.68 |
| 5 Dec (end) | −92 | 10.97 | 12.93 | −12.16 |

Virtual price moved by 1.8 points over those five weeks; the LP's standing against the 50/50 hold moved by 19.6.

The gap between simulator and chain in open loss also comes from these weeks:

![Distance from the scale and open loss through the fall](docs/november_fall_distance_and_open_loss.png)

*Four of the six pools; cbBTC legacy and tBTC May 2026 are in the tables.*

| Pool | Market minus scale on 1 Nov, chain | Same, simulator | Open loss at the end, chain | Same, simulator |
|---|---:|---:|---:|---:|
| WBTC legacy | +1.2 | +8.6 | 12.9 | 9.4 |
| tBTC legacy | +8.0 | +8.6 | 4.3 | 9.5 |
| WBTC May 2026 | +7.6 | +13.5 | 5.9 | 2.9 |
| cbBTC May 2026 | −0.2 | +7.4 | 8.9 | 2.7 |

("Market minus scale" is 100 × ln(market price / price scale).)

In the simulator the scale sat 7 to 14 points below the market on 1 November, so the fall first closed that gap and only then opened one on the other side. Three of the four chain pools shown entered the fall nearer the market than the simulator did, and ended further from it.

**Why the positions differed on 1 November.** Through September all three legacy pools, and the simulator, sat 11 to 20 points below the market and hardly re-pegged. In October:

| October 2026, legacy pools | Swap fees earned | Scale moves (count, total size) | Market minus scale, 1 Oct → 1 Nov |
|---|---:|---:|---:|
| WBTC, chain | 0.69 | 124, 10.3 points | +14.9 → +1.2 |
| cbBTC, chain | 0.62 | 32, 5.2 points | +15.3 → +0.9 |
| tBTC, chain | 0.41 | 1, 3.1 points | +18.8 → +8.0 |
| Simulator (WBTC run) | 0.36 | – | +19.6 → +8.6 |

October was quiet (BTC moved 8 log points), so an arbitrage-only pool earned little. The WBTC and cbBTC pools on chain earned almost twice the simulator's fees that month, which is flow the simulator does not have, and spent it on re-pegs that closed the gap. The tBTC pool earned about what the simulator did and ended October where the simulator did. So the different starting positions come from fee income the arbitrage-only model lacks, about 0.3 points in one month. A small difference in budget became a difference of 7 points in position.

**Why the legacy tBTC pool kept re-pegging through the fall.** In the first days of November LPs withdrew most of the WBTC and tBTC legacy pools (from $5.7m to $1.2m and from $7.6m to $0.7m; cbBTC stayed near $20m). After that:

| 7 Nov – 5 Dec 2026, legacy pools | Dollar volume | Turnover (volume / pool value) | Swap fees earned | Scale moves (count, total size) |
|---|---:|---:|---:|---:|
| WBTC | $1.2m | 0.94 | 1.05 | 2, 1.9 points |
| cbBTC | $19.3m | 0.96 | 1.10 | 0 |
| tBTC | $2.3m | 3.72 | 3.78 | 604, 57.7 points |

The tBTC pool turned over almost four times its value in four weeks, against about once for its siblings, and earned 2.7 points more in fees. Under the legacy rule half of that is re-peg budget, and it paid for 604 small re-pegs that kept the scale within a few points of the market until the first days of December. Two things feed each other here. A pool near its scale is up to ten times as deep as constant product, so the same price fall puts several times more arbitrage volume through it than through a pool 25 to 50 points away. And the legacy rule moves the scale a fifth of the remaining distance in one step, so a pool that has fallen far behind needs a large, expensive step and stays stuck, while a pool that is close needs small, cheap ones. tBTC entered the fall with a slightly larger budget (unspent profit of 0.10 points on 7 November against 0.02 and 0.05) and stayed on the near side; WBTC and cbBTC fell behind in the week of 7–13 November and did not re-peg again, although by 5 December each had about 1.1 points of unspent profit. Who traded in the small tBTC pool, and whether the volume was arbitrage or something else, we have not looked at.

This also explains why the end state is so sensitive: near and far are both self-sustaining, and a small difference decides which one a pool is in when a large move starts. Numbers: `runs/tables/autumn_2026_legacy_periods.csv` and `autumn_2026_legacy_dates.csv`.

**The end state is fragile in the simulator too.** Feed the May 2026 WBTC simulator the same total donations at a constant rate, not day by day, and its open loss at the end is 9.4 against 2.9 (the chain: 5.9). For legacy WBTC the same change moves it from 9.4 to 10.5.

**Across alternative paths.** Each grey dot below is the simulator on a path with exactly the same 12-second return sizes as the real one but random signs: the same volatility, a different direction. Orange is the simulator on the real path, blue the chain.

![Four quantities across 64 paths with the same volatility](docs/measure_stability_across_paths.png)

For the May 2026 pools, fees and virtual price growth sit in a band of about one point (standard deviation 0.2 to 0.3 for virtual price). For the legacy pools the band is wider (2.3 to 2.7). The open loss ranges from zero to 6–17 points (May 2026) and to 24–36 (legacy), and marked gain inherits that spread. On chain, the cbBTC May 2026 marked gain (−6.6) lies outside almost all of the simulator's cloud.

**Conclusion for anyone comparing parameter sets:** compare fees, re-peg spending and virtual price. Do not rank by marked gain or by LP-against-hold on a single history; that mostly ranks where the last large move happened to leave the pool.

### 3.4 Did fees cover the loss to arbitrage?

The loss to arbitrage of a concentrated pool is RV/8 weighted, moment by moment, by how deep the pool was at the market price ("depth-weighted RV/8"). The average depth, weighted this way, was 5.8–6.4 of a possible 10 for the legacy pools and about 4.0 of 6 for the May 2026 pools.

**Fees minus depth-weighted RV/8, on chain** (negative = fees fell short):

| Pool | Against BTC/USD | Against the wrapper's own price |
|---|---:|---:|
| WBTC legacy | +0.35 | −4.15 |
| cbBTC legacy | −0.71 | −5.26 |
| tBTC legacy | +0.20 | −5.13 |
| WBTC May 2026 | +0.73 | −1.46 |
| cbBTC May 2026 | +1.34 | −1.01 |
| tBTC May 2026 | +0.30 | −1.95 |

Measured against BTC/USD, fees paid back the loss to arbitrage almost exactly. Measured against the wrapper price they did not. The wrapper series has more 12-second variance (RV/8 of 3.9 against 3.2 points for the legacy window), and that extra variance is transient: the variance of one-hour returns is 22% lower than twelve-second returns would imply (variance ratio 0.78, against 0.98 for BTC/USD; `runs/tables/variance_ratio.csv`). Price wiggles that reverse within the fee band earn no fees. Whether those wiggles are real tradable prices or an artefact of how the wrapper price is assembled from several feeds, we have not established.

### 3.5 Is all the flow arbitrage?

A separate study classified every swap by where the outside price stood just before it: beyond the pool's fee band (the swap closes a gap), inside the band, or on the wrong side. Swap-fee income by class over each pool's life:

| Pool | Closes a gap | Inside the band | Wrong side | Band unknown | Total swap fees | Simulator fees |
|---|---:|---:|---:|---:|---:|---:|
| WBTC legacy | 16.38 | 1.67 | 0.41 | – | 18.46 | 17.85 |
| cbBTC legacy | 16.52 | 1.54 | 0.29 | – | 18.35 | 17.51 |
| tBTC legacy | 17.68 | 1.34 | 0.20 | – | 19.21 | 17.64 |
| WBTC May 2026 | 3.53 | 0.53 | 0.06 | 1.35 | 5.47 | 5.42 |
| cbBTC May 2026 | 4.49 | 0.64 | 0.06 | 0.96 | 6.15 | 5.58 |
| tBTC May 2026 | 3.60 | 0.35 | 0.02 | 1.15 | 5.13 | 5.72 |

- In the legacy pools 89–92% of swap fees came from gap-closing swaps. The simulator's ideal arbitrage earns 1.0–1.5 points more than that for WBTC and cbBTC and the same for tBTC.
- "Inside the band" is not proof of non-arbitrage flow: the class depends on which second's outside price is used, and a twelve-second mismatch moves swaps between classes.
- For the May 2026 pools a fifth to a quarter of fees is unclassified, so no split is claimed there.

These are per-pool totals from that study (`runs/tables/flow_class_fee_share.csv`); the per-swap classification is not in this repository.

---

## 4. Why "shuffle the returns" does not measure mean reversion

A common idea: shuffle the historical returns to destroy any serial dependence, rerun the simulator, and call the difference from the real path the contribution of mean reversion. We ran two versions, 64 random draws each, on the legacy WBTC parameters without donations:

- **Random signs:** keep the size of every 12-second return, flip each sign at random. Volatility is identical; the net move becomes random.
- **Plain shuffle:** permute the returns. Volatility and the net move are identical.

![The shuffle test, two versions](docs/shuffle_test_two_nulls.png)

| Marked gain, points | Constant product | A = 9 with price scale |
|---|---:|---:|
| Real path | +3.13 | −6.35 |
| Random signs: mean (median) of 64 | +3.02 | +1.17 (+5.35) |
| Plain shuffle: mean (median) of 64 | +3.06 | −13.35 (−13.77) |

For constant product both versions agree with the real path to about 0.1 point (the standard deviation across draws is 0.08): the test is sound for a pool without memory. For the concentrated pool "real minus shuffled mean" is −7.5 by one version and +7.0 by the other.

The reason is section 3.3. The plain shuffle keeps the whole −0.92 net move and spreads it evenly, which is a steady downtrend that leaves the pool far from its scale at the end (open loss 20.3 on average, against 13.5 on the real path). Random signs remove the net move (open loss 7.6). Of the two differences, 5.8 of 7.5 and 6.8 of 7.0 points are open loss at the end date. The test measures where the pool was standing when the clock stopped.

Three further versions (shuffling or sign-flipping blocks of 5 minutes to 7 days, 16 draws each, and reversing time) are in [`runs/README.md`](runs/README.md); they do not rescue the idea.

**What the price data say directly.** Variance ratios of BTC/USD over the legacy window (1 = random walk): 1.06 at 1 minute, 1.04 at 5 minutes, 0.98 at 1 hour, 0.98 at 4 hours, 0.99 at 1 day, 0.99 at 7 days, 1.22 at 30 days. Each is an average over 20 starting phases of the sampling grid; a single phase ranges over 0.87–1.13 at one day, 0.86–1.34 at seven days and 0.91–2.33 at thirty days, so the long horizons are loosely pinned. Up to a week there is no sign of mean reversion or trend in BTC/USD; it is not excluded at the size the sampling error allows. The window's "trend" is one net move.

---

## 5. What follows, and what is open

- **Use the accounting split, not counterfactual paths, to describe a pool's history.** It is exact and needs no model.
- **The arbitrage-only simulator is usable for fees, re-peg spending and virtual price** of these pools, provided it is given the real donation flow and parameter history. Known misses: legacy tBTC fees (3.2 short), May 2026 re-peg loss (17% to 30% low).
- **It is not usable for the marked value on a given date**, only for its spread over paths.
- **It cannot choose A or the fee.** In an arbitrage-only world on a driftless price, every trade the pool makes is one an arbitrageur chose because it was profitable after the fee. So the pool's expected value cannot exceed the 50/50 hold; fees only narrow the gap. An optimum needs the flow that is not arbitrage and a statement of what the LP is paid for.
- **A ceiling of RV/8 on "harvesting" holds for constant product only.** For a concentrated pool the yardstick is depth-weighted RV/8, and virtual price growth can exceed RV/8 without any harvesting, because virtual price ignores the open loss.

Open:

1. Who traded in the legacy tBTC pool after it shrank in November, and whether that volume was arbitrage (section 3.3).
2. Results with the window ended before the fall and extended past 5 December.
3. Whether the wrapper-price noise is tradable.
4. Replaying the measured non-gap-closing swaps through the simulator, to test whether they account for the fee and position gaps of section 3.3.

---

## 6. Checks behind the results

- **Curve parameter.** 300 real swaps per pool were recomputed with the simulator's formulas. With A = 9 (legacy) and 5 (May 2026) the outputs match the chain to the last unit of the token; with A off by one they miss by about 1%. `runs/scripts/s00_check_A_convention.py`, `runs/tables/A_convention_summary.csv`
- **On-chain state.** 20,351 decoded pool states were compared field by field with raw contract storage: no mismatch. [`onchain/README.md`](onchain/README.md) (the raw storage reads are not in the data bundle)
- **Simulator defects found and avoided.** With more than one thread, upstream minisim silently drops configurations (27 of 100 in one test), so every run uses one thread per process. Its JSON writer ignores the output-stride option; `sim/patches/0001` fixes output only, and the patched binary reproduces upstream results byte for byte.
- **Parameter schedule.** `sim/patches/0002` switches fee, profit share, step cap and donation rate at given times and carries the pool state through. Without a schedule its output is byte-identical to the previous binary. Each of its tests was first shown to fail against a deliberately broken build. [`runs/sched_README.md`](runs/sched_README.md)
- **Synthetic paths.** On generated paths with known properties (random walk, planted mean reversion, planted trend, changing volatility), a constant-product pool's marked gain lands within 0.05 RV/8 of the κ formula, and the open-loss function holds to 7·10⁻¹⁶. Planted mean reversion and trend show the expected sign for concentrated pools, with size off by up to a factor of two. [`sim/validation/README.md`](sim/validation/README.md)
- **Tests.** 84 automated tests (`sim/harness/tests`).
- **Independent review.** A first write-up of this work claimed a mean-reversion number from the random-signs test alone. An adversarial review by a different model found that the plain shuffle gives the opposite sign, and several weaker points; section 4 is the outcome. The review and the earlier write-up are kept in [`review/`](review/) and [`report/`](report/) for the record. Where they differ from this page, this page is current. One note for readers of `review/`: the theory note there uses depth 1 + 2A; the measured value is 1 + A.

---

## 7. Reproducing the results

```sh
git clone https://github.com/ovgeorge/volatiluty_harvesting.git && cd volatiluty_harvesting
./reproduce.sh quick 8        # 8 parallel processes
```

**Needs:** Linux, `git`, `make`, `g++` with C++20, `patch`, `curl`, `tar`, `sha256sum`, and [`uv`](https://docs.astral.sh/uv/), which fetches Python and the packages pinned in `requirements.txt` (Python 3.14 was used). Network access to GitHub. About 2 GB of free disk.

**What it does:**

1. clones the upstream simulator at the pinned commit, applies the two patches, builds three binaries (`sim/build.sh`);
2. downloads the input data (232 MB: the four 12-second price series and the decoded tables of the six pools) and verifies every file against `data/SHA256SUMS` (`data/fetch.sh`);
3. runs the 84 tests;
4. computes the on-chain quantities, builds the simulator configurations from chain data (parameter changes, daily donation rates), runs the simulator on the real price path (12 runs), and collects the tables;
5. rebuilds the tables behind sections 3.1 to 3.4 and redraws every figure on this page.

**Time.** On a 128-core machine with 24 processes: about three and a half minutes including the build. With 8 processes expect a few minutes more; the twelve simulator runs take about 25 seconds each.

**Checked on 12 December 2026 from a fresh clone:** all tests passed and every regenerated number in the term tables and simulator tables equalled the stored one exactly; the figures were byte-identical.

`./reproduce.sh full N` also reruns the 64 random-sign paths per pool and price series (780 simulator runs; done on a cluster, not re-tested from a clone). In quick mode those rows keep their stored values.

**Which numbers come from where:**

| On this page | File | Rows |
|---|---|---|
| 3.1, 3.2, 3.4 tables | `runs/tables/terms_terminal.csv` (values are fractions; ×100 for points) | `kind = sched`, `driver = btc_usd` or `wrapper`; `src = chain`, or the simulator run `A\|real\|L\|dondaily` (legacy) / `A\|nat\|S\|dondaily` (May 2026); "no donations" ends in `b0`, constant-rate donations in `donflat`. Columns: `F` fees, `Fsw` swap fees, `D` donations, `R` re-peg loss, `M1` virtual price growth, `Open`, `M3` marked gain, `H` cost of net move, `M4` LP vs 50/50 hold, `leak` fees minus depth-weighted RV/8, `c_bar_rv` average depth, `mean_abs_z` average distance. |
| 3.2 differences | `runs/tables/terms_sim_minus_chain.csv` | same keys |
| 3.3 dated table, figures | `runs/tables/terms_daily_series.parquet` | daily rows, same keys; `z` = ln(market/scale), `x` = log price change |
| 3.3 spread over 64 paths | `runs/tables/sim_sched_terminal.parquet` | `arm = P1` (random signs), `P0` (real path) |
| 3.1 benchmarks | `runs/tables/onchain_measures.csv` | `window = life`; `lnM4`, `lnM5_<rule>` |
| 3.3 autumn tables | `runs/tables/autumn_2026_legacy_periods.csv`, `autumn_2026_legacy_dates.csv` | from `runs/scripts/s15_autumn_2026_legacy.py` |
| 3.4 and 4 variance ratios | `runs/tables/variance_ratio.csv` | from `runs/scripts/s14_variance_ratio.py` |
| 3.5 | `runs/tables/flow_class_fee_share.csv` | stored totals |
| 4 | `runs/tables/null_arms_life_by_seed.csv` | `unit = life__wbtc_v21`, `source = btc_usd_12s`, `cid = A\|real\|L\|b0` or `cp\|real\|L\|b0`; `arm` P0 real, P1 random signs, P2 shuffle |

**Not rebuilt by `reproduce.sh`:**

| What | Status |
|---|---|
| Section 4 and the wider sweep (26,964 simulator runs: several fee levels, five kinds of altered path, sub-windows) | Stored summaries. To rerun: `cd sim && ./py ../runs/scripts/sweep.py --procs N`, then `s04_collect.py`, `s05_compare.py`. Cluster-scale. Record: `runs/README.md`. |
| Section 3.5 | Stored per-pool totals only. |
| Curve-parameter check | `cd sim && ./py ../runs/scripts/s00_check_A_convention.py` after the data fetch. |
| Synthetic-path checks | Scripts in `sim/validation/`; they generate 15 GB of paths. Result tables and figures are stored there. |
| The inputs themselves | The price series were assembled from a block-level price panel and the pool tables from Ethereum logs and state reads. The scripts are in `market/scripts` and `onchain/scripts` as a record; they need that primary data (`VH_DATASETS`) and an archive node (`ETH_RPC_URL`). |

Random seeds are fixed, and the simulator always runs single-threaded, so results do not depend on the number of processes.

---

## 8. Repository map

```
README.md              this page
reproduce.sh           clone-to-figures in one command
requirements.txt       pinned Python packages (used through sim/py)
data/                  fetch.sh and checksums of the input data
docs/                  figures of this page and make_figures.py
sim/
  build.sh             fetch upstream minisim at the pinned commit, apply patches, build
  patches/             0001 output-only fix; 0002 parameter schedule
  harness/             Python driver: altered paths, measures, rebalancing benchmarks, tests
  validation/          synthetic-path checks
market/                how the price series were built
onchain/               how the pool tables were built and checked; pools.md describes each pool
runs/
  scripts/             numbered stages: on-chain quantities, simulator runs, comparison, accounting split
  README.md            record of the wide sweep (its shorthand: "arms" P0..P5 are the kinds of path, M1..M5 the measures, HODL the 50/50 hold)
  sched_README.md      record of the runs with parameter changes
  tables/              result tables
  units/, units_sched/ the exact simulator configurations
report/, review/       earlier write-up and its adversarial review (history)
```

The upstream simulator source is not redistributed; `sim/build.sh` fetches it and its own licence applies.

---

## 9. Glossary

| Term | Meaning |
|---|---|
| 50/50 hold | The starting basket, half crvUSD and half BTC by value, held without rebalancing. |
| A | Stableswap amplification. Depth at the scale is 1 + A times constant product. |
| Arbitrage-only | The only trades are those that bring the pool price back to the edge of its fee band. |
| Cost of the net price move | ln cosh(x/2) for a log price change x: how far a constant-product position falls behind the 50/50 hold. |
| Depth | Size of trade needed for a given small price change, relative to a constant-product pool of the same value. |
| Depth-weighted RV/8 | RV/8 with each moment's squared return multiplied by the pool's depth at the market price then: the loss to arbitrage of a concentrated pool. |
| Donation | Value added to the pool without minting shares to the giver. |
| Marked gain | Pool value at the outside price relative to a fee-less constant-product position. |
| Open loss | Virtual price growth minus marked gain: loss from the market being away from the scale, not yet booked by a re-peg. |
| Point | 100 × natural-log growth; about 1%. |
| Price scale | The price around which the pool is concentrated. |
| Re-peg | The pool moving its price scale toward the market. |
| RV, RV/8 | Realized variance of the log price over the window; one eighth of it is the constant-product loss to arbitrage. |
| Variance ratio | Variance of long-horizon returns divided by what short-horizon returns would imply. 1 for a random walk, below 1 for mean reversion, above 1 for trend. |
| Virtual price | Pool value per share measured at the price scale. |
| `xcp_profit` | The pool's on-chain counter of fee income. |
| κ | Share of RV/8 a fee recovers on a random walk: η/(1+η), η = √2·fee/σ, σ the standard deviation of a 12-second return. |

---

## 10. Questions a first reader asked, with answers

A reader with general Curve and YB background, and no knowledge of this project, read an earlier version of this page and everything it links to. These are the questions that reader raised. Most are now answered in the text; each is answered here in one place.

**Whose return is this? Does it say anything about YB token holders?**
It is the return of one plain LP share of the Curve pool. YB holds such shares with leverage and pays the donations out of its holders' interest; none of that is modelled. The results say how the underlying pool behaves, which is one input to a YB holder's return, not the return itself.

**What exactly does "arbitrage-only" assume?**
One arbitrageur per 12-second step, trading to the edge of the fee band whenever that is profitable, with no gas cost and no size limit; no other swaps; no deposits or withdrawals; the pool starts balanced. On chain, deposits and withdrawals do happen; they do not enter per-share quantities directly, but section 3.3 shows a case where a large withdrawal changed what happened next.

**Are the three identities a finding?**
No. Re-peg loss and open loss are defined by them. The finding is that the open loss so defined is a fixed function of A and of the distance from the scale, with nothing left over, on chain as in the simulator (figure in 3.1).

**Why BTC/USD and not the wrapper's own price?**
Both were run. BTC/USD is the default because the wrapper series carry transient noise: about a fifth of their 12-second variance is gone at one hour. Fees, re-peg loss and virtual price differ little between the two; the comparison of fees with the loss to arbitrage differs by 2 to 5 points (3.4).

**Which simulator run is behind each number?**
One per pool everywhere on this page: real parameter history, each day's real donations, BTC/USD. Exceptions are labelled where they occur: "no donations", "constant-rate donations" (3.3), and the shuffle test of section 4, which uses the legacy WBTC parameters without donations.

**Why did the simulator's scale sit further from the market than the chain's before the November fall?**
Because the WBTC and cbBTC pools earned almost twice the simulator's fees in the quiet month of October (0.69 and 0.62 points against 0.36) and spent them on re-pegs. The tBTC pool earned 0.41 and ended October where the simulator did (3.3).

**Why could the legacy tBTC pool keep re-pegging through the fall?**
After LPs withdrew nine tenths of it in early November, its dollar volume did not shrink with it. It turned over 3.7 times its value in four weeks against about once for its siblings, earned 2.7 points more in fees, and spent the budget on 604 small re-pegs. Staying near the scale keeps a pool deep and its re-peg steps cheap, so the position sustained itself (3.3). Who supplied the volume is open.

**What differs between the legacy and May 2026 pools beyond A and the fee?**
The May 2026 contract lets the share of profit reserved from re-pegs be set (0.30 to 0.49 here, against a fixed half), caps the size of one re-peg step (0.5%, later 0.6%), and can take its fee from an external policy contract (from 21 November 2026). See the table in section 1 and `onchain/pools.md`.

**How many times did the May 2026 parameters change?**
Three changes, giving four periods: from launch, from 17 August (WBTC) or 29 August (cbBTC, tBTC), from 7 September, and from 21 November 2026.

**What does the rebalancing benchmark pay?**
0.05% of the amount traded at each rebalance, charged once on that amount.

**Why does the window end on 5 December 2026?**
The 12-second price series ends there. Chain data run two days further. The date falls inside a sharp fall, which is why section 3.3 shows the results at several dates.

**"A re-peg may spend a share of profit" and "share of profit kept": which is it?**
One parameter, stated from two sides. A re-peg is allowed only if, after it, the pool still holds at least the reserved share of its accumulated fee profit. With 0.5 reserved, re-pegs can use up to half; with 0.30 reserved, up to 0.70.

**Is the fee a percentage of the trade?**
Yes, a fraction of the traded amount. 1.00% is 100 basis points.

**Is the conclusion about mean reversion "there is none"?**
No. It is that one history cannot measure its contribution, and that in this window BTC/USD shows no detectable serial dependence up to a week (section 4, with the sampling ranges).

**Is "the simulator reproduces the pools" overstated?**
For the end-of-window marked value, yes, and the page no longer says it. For fees and virtual price the per-pool differences are in the table of section 3.2: 0.3 to 1.6 points, with legacy tBTC fees 3.2 short. Donations are fed in, so they are not evidence. Re-peg loss is 17% to 30% low for the May 2026 pools.

**Do donations cause the extra fees, or is that an artefact of the simulator?**
In the simulator, adding donations raises fees because the pool stays nearer the market and all its fees come from arbitrage. On chain there is no pool without donations to compare, so the causal statement is shown for the model only. The tBTC episode in 3.3 is on-chain evidence of the same mechanism running the other way round (more fees, more re-pegs, nearer the market).

**What does `reproduce.sh` not verify?**
The inputs (price series and decoded pool tables are taken as given, with checksums), the wide sweep behind section 4, the synthetic-path checks, and the per-pool flow totals of section 3.5. The table in section 7 lists each.
