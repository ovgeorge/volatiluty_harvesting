# Volatility harvesting in Yield Basis BTC pools: what an arbitrage-only simulator and the chain say

![Where the LP's result came from: legacy WBTC pool on chain](docs/anatomy_legacy_wbtc_chain.png)

*One Curve pool (WBTC/crvUSD, used by Yield Basis) over fourteen months, per pool LP share. Above zero: fees, and donations (a transfer from YB's own interest payments, not income). Below zero: re-peg loss, open loss (what the pool carries from standing away from the market), and what WBTC's 60% fall against crvUSD cost a liquidity provider compared with holding the starting 50/50 basket. The thick line is the LP against that 50/50 hold; the dashed line is the pool's virtual price growth. On 1 November 2026 the LP was 7.5 points ahead of the 50/50 hold; five weeks and one fall later, 11.9 behind.*

This repository studies the six Yield Basis (YB) BTC/crvUSD pools on Ethereum, from each pool's launch to 5 December 2026, with a simulator in which the only traders are arbitrageurs. It was written in December 2026. Section 7 says which results one command rebuilds from the input data and which are stored.

**Scope.** "LP" here means a holder of the plain pool LP token. YB's leverage on top of the pool is outside this study, with one consequence to keep in mind: the pool share's value includes the donations it received but not the interest that paid for them. The simulator has no flow other than arbitrage.

## The questions and the answers

**1. Where does an LP's gain or loss against a 50/50 hold come from?**
Fees add. Losses from re-pegging and the net move of the price subtract. In the legacy WBTC pool fees brought +19 points; re-pegs took −12, and standing far from the market at the end took another −13. Donations also raise the pool share (+4), but they are not income: they are an interest charge that YB books on its own position and pays into the pool, so for YB holders they are money moved from one pocket to the other.¹ → [section 3.1](#31-the-accounting-split)

**2. Does a simulator with arbitrageurs only reproduce the pools?**
Virtual price: yes, to within about a point and a half. Fees: the simulator ends 1.1 to 1.6 points below the chain in four pools, 3.8 below in legacy tBTC and 0.3 above in May 2026 tBTC.² How far the pool sits from the market on a given day, and so what the LP share is worth that day: no. → sections 3.2, 3.3

**3. Do fees pay for the loss to arbitrage, and is anything harvested on top?**
Not on our estimate, and nothing was harvested on top. Fees were 74% to 87% of the estimated loss to arbitrage, 1 to 5 points short. The estimate is probably too high: it counts every 12-second move of the wrapper's price in crvUSD, and a fifth of that variance reverses within the hour; a move that reverses before it leaves the fee band costs the pool nothing. What arbitrageurs actually took was not measured.³ → section 3.4

**4. How much of the result is due to mean reversion of the price?**
One price history cannot tell. The two usual "shuffle the returns" tests give opposite signs. → section 4

**5. Is the swap flow all arbitrage?**
It mostly trades in the direction arbitrage would. About nine tenths of the legacy pools' swap fees came from swaps made when the outside price was beyond the fee band in the swap's direction. Who the traders were is not known. → section 3.5

**6. Can this simulator choose A and the fee?**
Not for an LP's return. With arbitrage as the only flow and a price without drift, every trade is one an arbitrageur chose, so in the model the pool cannot expect to beat holding its assets. Choosing parameters needs a model of the other flow. → section 5

<sub>¹ Over the pool's life to 5 December 2026: fees +19.1, donations +4.2, re-peg loss −12.3, open loss −12.9, net price move −10.1; total −11.9 (from unrounded terms).
² With the real donations and parameter changes fed in.
³ The loss is an estimate: RV/8 of the wrapper's price in crvUSD, weighted by the pool's depth (section 3.4). The percentages are for the pool's fee counter; swap fees alone are 69% to 80%. If one wrapper token is treated as one BTC and one crvUSD as one dollar (BTC/USD, a smoother series), the fee counter is 96% to 125% of the estimate.</sub>

Unless another unit is given, numbers are in **points: 100 × natural-log growth per LP share since the start of the window** (1 point ≈ 1%). Gains are positive and losses negative, except in columns explicitly named "loss" or "cost", where a positive number is a loss. Distances between market price and price scale are also in points (100 × log ratio). For scale: the legacy WBTC LP's −11.9 points against the 50/50 hold means 11.3% less money than the hold at the end.

---

## 1. Background in ten minutes

Skip this if you know how Curve cryptoswap pools work.

**Pool and LP.** A pool holds two assets, here crvUSD and a BTC wrapper (WBTC, cbBTC or tBTC). LPs own shares of the pool. Traders swap against it and pay a fee that stays in the pool.

**50/50 hold.** The comparison "what if the LP had kept the two assets in a wallet": the basket that was half crvUSD and half BTC by value at the start, never rebalanced. (Often called HODL; we avoid the word because it can be read as holding BTC only.)

**Loss to arbitrage.** When the outside price moves, the pool's quote is stale. An arbitrageur trades against the pool until its price matches the outside price again. The pool always sells the asset that went up and buys the one that went down, slightly late. For a constant-product pool (x·y = k) without fees, arbitraged at every step, this costs the LP about **RV/8** compared with a portfolio rebalanced for free at the same steps, where RV is the realized variance of the log price (sum of squared log returns over the window; the approximation is for small steps). RV/8 is the yardstick in this study. It is a model quantity, not a measurement of what arbitrageurs took. For the legacy pools' life, RV/8 of the wrapper prices in crvUSD was 3.9 to 4.0 points.

**Volatility harvesting.** The same rebalancing seen from the other side. A portfolio that keeps rebalancing to 50/50 gains when the price swings and comes back. A pool is such a portfolio, and the fee is what it charges for the rebalancing. Fees above the loss to arbitrage are "harvested".

**How much a fee recovers.** With fee *f* the pool trades only when the outside price leaves a band of about ±*f* around the pool price. For a random walk with constant volatility, standard deviation σ per 12-second step, a constant-product pool keeps about the share κ = η/(1+η) of RV/8, with η = √2·*f*/σ. This is an approximation from the literature, checked on generated paths in section 6. A larger fee earns more per trade and trades less often.

**Mean reversion and trend.** If the price tends to come back, the LP gains twice: fees were collected out and back, and the net move, which is what costs the LP against the 50/50 hold, is small. If the price trends, the net move is large. On one history you cannot tell a tendency to come back from luck.

**Concentration, price scale, re-peg.** A cryptoswap pool is deeper than constant product around one price, its **price scale**. "Deeper" means: for the same pool value, a given small price change needs a larger trade. The YB pools use a stableswap-type curve with amplification A; for a small trade at the scale they are **1 + A** times as deep as constant product (10× for A = 9, 6× for A = 5), and depth falls off as the market moves away (to about 2× at 25 points and 1× at 50 points for A = 9). More depth means more fees and more loss to arbitrage for the same price movement. When the market has moved away, the pool can move its scale toward the market. This is a **re-peg**. It makes the loss on the old position permanent, so the contract allows it only while the pool keeps a set share of its accumulated profit. The legacy contract keeps half. The May 2026 contract keeps an adjustable fraction, applied to each piece of profit as it is earned.

*Units of A.* A here is the usual stableswap amplification. The contracts store it multiplied by 10,000 (90,000 and 50,000). We checked against real swaps that the simulator's A = 9 and 5 are the on-chain values (section 6).

**Virtual price and the fee counter.** The pool computes a size number from its balances and its price scale (`xcp`, the value of an equivalent balanced pool). **Virtual price** is that number per LP share. A second on-chain number, `xcp_profit`, counts fee income (swap fees and the fees on unbalanced deposits and withdrawals) and never goes down. Virtual price growth is the fee counter's growth, plus donations, minus what re-pegs gave up. On this page "virtual price growth" is computed per LP share excluding donation shares that the pool holds and has not yet released; for the legacy WBTC pool it is 10.97, against 10.54 for the virtual price the contract stores.

**Donations.** YB's vault contracts pay crvUSD into these pools in many small payments (84,000 over the six pools, typically a few dollars) and receive no shares for it; the pool holds the new shares itself and releases them to all LPs over seven days. The money is an interest charge on the crvUSD debt of YB's own leveraged position, at a rate set by YB's admin (3.5% then 7% a year for the legacy pools, 0.8% to 2.6% for the May 2026 pools). There is no outside borrower: the charge lowers the equity of YB's holders, and all of it is donated. Apart from the first blocks of each pool, YB's vaults held nearly all LP shares, so outside LPs received at most about 0.1% of the donations. So a donation is a transfer, not a return: it raises the value of the pool share by what YB's holders were charged. (Each legacy pool is shared by two YB vaults, and 2% to 19% of what one vault pays goes to the other's holders, who pay into the same pool in turn.) Checked on chain: per pool, donations equal interest collected to the last unit; all but five of the 82,529 donations in the window pay out an interest collection made in the same transaction, and those five pay out an earlier one. We show donations as a separate line and never count them as earnings of the pool. They still matter for the pool's behaviour, because they are extra budget for re-pegs (section 3.2).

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

**Windows.** Each pool from first liquidity to 5 December 2026, 08:48 UTC, where our price series ends. The end date falls in the middle of a sharp fall; section 3.3 shows how much that matters. Over the legacy window the wrappers fell 0.91 in log terms against crvUSD (−60%); over the May 2026 window 0.53 (−41%).

**Prices.** The outside price of each pool is its wrapper's price in crvUSD: the wrapper's dollar price divided by crvUSD's dollar price, on a 12-second grid, assembled from several feeds ([`market/README.md`](market/README.md)). Every number on this page uses it unless labelled otherwise. A second series, BTC/USD, treats one wrapper token as one BTC and one crvUSD as one dollar; it appears only as a labelled comparison. One property of the wrapper series matters throughout: about a fifth of their 12-second variance is gone at one hour (section 4), which BTC/USD does not show.

**On-chain side.** Pool state after every event, decoded from Ethereum logs and checked against raw contract storage (section 6). Value per LP share is pool balances at the outside price divided by LP supply (excluding unreleased donation shares), so balanced deposits and withdrawals by other LPs cancel out. Unbalanced ones pay a fee, which is in the fee counter.

**Simulator.** [minisim](https://github.com/Shimuuar/cryptopool-simulator/tree/minisim/minisim), with the pool's curve, fee and re-peg rule. Its assumptions:

- at every 12-second step one arbitrageur trades up to the edge of the fee band if that is profitable, with no gas cost (the legacy WBTC run makes 26,000 trades in 3.1 million steps);
- no other swaps, and no deposits or withdrawals;
- the pool starts balanced at the first price;
- donations arrive as a continuous rate.

We added two patches: one fixes output only, the other lets parameters change during a run (needed for the May 2026 pools). Unless stated otherwise, **"simulator" on this page means one specific run per pool**: the pool's real parameter history, and the real donations of each UTC day spread evenly over that day. "Simulator, no donations" is the same run with donations switched off. One part of the parameter history is not real: from 21 November 2026 the May 2026 pools take their fee per trade from an external policy contract, which the simulator does not have. For that period it charges one flat fee per pool, the average the pool actually charged (0.61%, 0.58% and 0.97%), which is known only after the fact.

**Benchmarks.** The 50/50 hold, and ten portfolios that rebalance to 50/50 by a simple rule (every hour to every 30 days, or whenever weights drift by 0.5 to 10 percentage points), paying 0.05% of the amount traded.

---

## 3. Results

### 3.1 The accounting split

Three identities connect the quantities, day by day, on chain and in the simulator:

```
virtual price growth  =  fees + donations − re-peg loss
marked gain           =  virtual price growth − open loss
LP against 50/50 hold =  marked gain − cost of the net price move
```

What each term is, and how it is obtained:

| Term | Meaning | Obtained from |
|---|---|---|
| Fees | Growth of the pool's fee counter `xcp_profit`. | Read from chain / simulator. |
| Donations | Sum over donations of ln(1 + donation / pool value at that moment). | Donation events / simulator input. |
| Virtual price growth | Growth of the pool's size number `xcp` per LP share (section 1). | Computed from chain state / simulator. |
| Re-peg loss | What re-pegs gave up. | **Defined** as the remainder of the first identity (fees + donations − virtual price growth). It is not summed from individual re-pegs, and small other items fall into it: after the legacy cbBTC pool's last re-peg it still drifted from 12.23 to 12.04. |
| Marked gain | Pool value at the outside price, relative to V₀·√(P/P₀), which is what a fee-less constant-product position would be worth. Zero means "kept pace with a fee-less constant-product pool". | Balances and outside price. |
| Open loss | Loss the pool carries because the market is away from its scale. A re-peg would turn it into re-peg loss; a return of the market would erase it. | **Defined** as the remainder of the second identity. |
| Cost of the net price move | ln cosh(x/2), x = log price change since the start: how far a fee-less constant-product position falls behind the 50/50 hold. Depends on the price path only. | Outside price. |

Because two terms are defined as remainders, the identities themselves cannot fail. The check is this: by the pool's math, the open loss of a pool that arbitrage keeps at the market price depends only on A and on the distance between market price and scale. On the daily chain data and in the simulator the open loss follows that one curve to within a few hundredths of a point (the real pool is not exactly at the market price, so small deviations of either sign remain):

![Open loss against distance from the scale](docs/open_loss_vs_distance.png)

So "how much open loss does the pool carry" is, to that precision, the same question as "how far is the market from the scale".

**Worked example, legacy WBTC pool on chain, 24 Sep 2025 to 5 Dec 2026:**

```
fees 19.06 + donations 4.19 − re-peg loss 12.28  =  10.97  virtual price growth
10.97 − open loss 12.80                          =  −1.82  marked gain
−1.82 − cost of net move 10.11                   = −11.94  LP against 50/50 hold
```

(Totals are computed from unrounded terms, so the last digit can differ by one from the rounded terms shown.)

**All six pools on chain at 5 December 2026:**

| Pool | Fees | Donations | Re-peg loss | Virtual price growth | Open loss | Marked gain | Cost of net move | LP vs 50/50 hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| WBTC legacy | 19.06 | 4.19 | 12.28 | 10.97 | 12.80 | −1.82 | 10.11 | −11.94 |
| cbBTC legacy | 18.71 | 4.17 | 12.04 | 10.84 | 13.26 | −2.42 | 10.06 | −12.48 |
| tBTC legacy | 20.84 | 4.16 | 13.75 | 11.26 | 4.23 | +7.03 | 10.07 | −3.05 |
| WBTC May 2026 | 6.05 | 0.38 | 4.25 | 2.17 | 5.76 | −3.59 | 3.46 | −7.05 |
| cbBTC May 2026 | 6.64 | 0.35 | 4.72 | 2.26 | 8.72 | −6.45 | 3.46 | −9.92 |
| tBTC May 2026 | 5.45 | 0.35 | 3.84 | 1.96 | 6.14 | −4.18 | 3.51 | −7.69 |

"Fees" in this table is the fee counter. It includes fees on unbalanced liquidity operations. Swap fees alone, summed swap by swap as a share of pool value, are 18.46 for legacy WBTC and 5.47 for May 2026 WBTC; the two measures also compound differently, so their difference is not exactly the liquidity fees.

**The benchmark matters as much as the pool.** The same on-chain result against the 50/50 hold and the ten rebalancing rules:

![LP on chain against the 50/50 hold and rebalancing rules](docs/lp_against_benchmarks_chain.png)

Over these windows every rebalancing rule ended below the 50/50 hold, because it kept buying an asset that went on falling. The best of the ten (rebalance every 30 days, in all six pools) ended 5.4 points below the hold in the legacy window and 0.2 below in the May 2026 window; the hourly rule ended about 7.5 and 2.3 below. So the LP looks that much better against a rebalancer than against the hold. Always say which benchmark a number is against.

### 3.2 Simulator against chain

![Legacy WBTC pool: four terms day by day](docs/terms_legacy_wbtc.png)

*Legacy WBTC pool.*

![May 2026 WBTC pool: four terms day by day](docs/terms_may26_wbtc.png)

*May 2026 WBTC pool. Donations are small here (0.4 points), so the two simulator lines nearly coincide.*

**Simulator minus chain** at 5 December 2026, and in brackets the root-mean-square of the hourly difference over the pool's life:

| Pool | Fees | Re-peg loss | Virtual price growth | Open loss |
|---|---:|---:|---:|---:|
| WBTC legacy | −1.6 (1.1) | −0.3 (0.6) | −1.3 (0.6) | −3.7 (0.9) |
| cbBTC legacy | −1.3 (1.0) | −0.4 (0.5) | −1.0 (0.5) | −3.2 (0.8) |
| tBTC legacy | −3.8 (1.2) | −2.2 (0.6) | −1.6 (0.7) | +6.0 (0.6) |
| WBTC May 2026 | −1.6 (0.5) | −1.0 (0.3) | −0.6 (0.1) | +3.3 (0.6) |
| cbBTC May 2026 | −1.1 (0.9) | −0.8 (0.6) | −0.3 (0.3) | −6.3 (1.3) |
| tBTC May 2026 | +0.3 (0.2) | +0.2 (0.1) | +0.2 (0.1) | −3.6 (0.4) |

Reading it:

- **Fees and virtual price.** In five of the six pools the simulator ends below the chain on both. Virtual price: 0.2 to 1.6 points apart at the end, root-mean-square 0.1 to 0.7. Fees: 0.3 to 1.6 apart, root-mean-square 0.2 to 1.2, except legacy tBTC, 3.8 short; that gap is largest at the end date. Donations are an input to the simulator, so their agreement is not a result. Fees here are the fee counter; against swap fees only, the legacy simulators are 1.0, 1.0 and 2.1 short (section 3.5).
- **Re-peg loss.** Within 1.0 points, except legacy tBTC (2.2 low).
- **Open loss.** Close for most of the life (root-mean-square 0.4 to 1.3), far apart at the end. Section 3.3.
- **The three legacy simulator runs are nearly one experiment.** They share the parameters, their price series are three wrappers of the same asset, and they differ otherwise only in the donation series and by under a minute in start time. Their agreement with each other is not three confirmations.
- **A correction made on 12 December 2026.** An earlier version of the May 2026 runs applied the reserved-profit fraction in force to the pool's whole profit history; the contract applies it to each piece of profit as it is earned. An outside audit found this. With the contract's rule the simulated May 2026 re-peg loss rose by 0.7 to 0.8 points (measured on the BTC/USD runs of that date).

**Donations change the pool's behaviour, they are not just added to the result.** Legacy WBTC pool:

| | Fees | Donations | Re-peg loss | Virtual price growth | Open loss | Average distance from scale (points) |
|---|---:|---:|---:|---:|---:|---:|
| Simulator, no donations | 12.70 | 0 | 5.65 | 7.05 | 13.07 | 17.1 |
| Simulator | 17.46 | 4.19 | 12.00 | 9.65 | 9.13 | 7.9 |
| Chain | 19.06 | 4.19 | 12.28 | 10.97 | 12.80 | 8.0 |

On the real price path, adding 4.2 points of donations let the simulated pool spend 6.3 more on re-pegs, stay twice as close to the market, and earn 4.8 more in fees. This is one path. On the 64 random-sign paths of section 3.3 donations raised fees in most runs for the legacy pools (53 to 54 of 64, by 1.5 to 1.9 at the median) and lowered them slightly in most runs for the May 2026 pools (43 to 49 of 64, by 0.1 at the median), where donations are a tenth as large. The chain row is consistent with the legacy result but is not a test of it: there is no on-chain pool without donations to compare.

### 3.3 The open loss depends on the day you stop

WBTC fell 55 log points against crvUSD (−42%) between 4 November and 5 December 2026 (dated rows on this page are daily snapshots, at about 14:39 UTC for the legacy pools and 07:55 for the May 2026 pools; fees per period are by UTC calendar day). The legacy WBTC pool on chain:

| Date | WBTC/crvUSD log change since launch | Virtual price growth | Open loss | LP vs 50/50 hold |
|---|---:|---:|---:|---:|
| 1 Nov 2026 | −37 | 9.20 | 0.01 | +7.46 |
| 21 Nov | −63 | 10.18 | 4.39 | +0.95 |
| 1 Dec | −63 | 10.52 | 4.45 | +1.19 |
| 4 Dec | −78 | 10.79 | 8.77 | −5.45 |
| 5 Dec (end) | −91 | 10.97 | 12.80 | −11.94 |

Virtual price moved by 1.8 points over those five weeks; the LP's standing against the 50/50 hold moved by 19.4.

The gap between simulator and chain in open loss also comes from these weeks:

![Distance from the scale and open loss through the fall](docs/november_fall_distance_and_open_loss.png)

*Four of the six pools; all six are in the table.*

| Pool | Market minus scale on 1 Nov, chain | Same, simulator | Open loss at the end, chain | Same, simulator |
|---|---:|---:|---:|---:|
| WBTC legacy | +1.2 | +7.3 | 12.8 | 9.1 |
| cbBTC legacy | +1.0 | +7.5 | 13.3 | 10.0 |
| tBTC legacy | +8.1 | +9.2 | 4.2 | 10.2 |
| WBTC May 2026 | +7.6 | +4.3 | 5.8 | 9.1 |
| cbBTC May 2026 | −0.1 | +7.3 | 8.7 | 2.4 |
| tBTC May 2026 | +7.9 | +8.0 | 6.1 | 2.6 |

("Market minus scale" is 100 × ln(market price / price scale).)

In the simulator the scale sat 4 to 9 points below the market on 1 November, so the fall first closed that gap and only then opened one on the other side. Three chain pools (WBTC and cbBTC legacy, cbBTC May 2026) entered the fall within about a point of the market; the other three entered near where the simulator did. At the end the chain carried 3.2 to 6.3 points more open loss than the simulator in four pools, and less in two: 6.0 less in legacy tBTC and 3.3 less in May 2026 WBTC.

**How the legacy positions came to differ by 1 November.** In early October all three legacy pools, and the simulator, sat 15 to 20 points below the market. During October:

| October 2026, legacy pools | Swap fees earned | Blocks in which the scale moved (count, total size) | Market minus scale, 1 Oct → 1 Nov |
|---|---:|---:|---:|
| WBTC, chain | 0.69 | 174, 12.8 points | +14.9 → +1.2 |
| cbBTC, chain | 0.62 | 52, 8.5 points | +15.3 → +1.0 |
| tBTC, chain | 0.41 | 1, 3.1 points | +18.8 → +8.1 |
| Simulator (WBTC run) | 0.55 | 2, 5.0 points | +19.9 → +7.3 |

October was quiet (the wrappers' net move was 8 log points). The three simulator runs earned 0.51 to 0.55 that month and re-pegged once or twice. On chain the WBTC and cbBTC pools earned a little more (1.3 and 1.2 times the simulator) and the tBTC pool a little less (0.8 times), but WBTC and cbBTC moved their scale in 174 and 52 blocks and closed nearly the whole distance to the market, while tBTC moved once and ended October where the simulator did. A tenth of a point of extra fee income does not obviously pay for 6 to 8 more points of scale movement, so we have no account of why two chain pools re-pegged so much more than the model that month. We did not replay those swaps through the simulator (open question 4).

**What happened in the legacy tBTC pool during the fall.** In the first days of November LPs withdrew most of the WBTC and tBTC legacy pools (pool value from 5.7m to 1.2m crvUSD and from 7.6m to 0.7m; cbBTC stayed near 20m). After that:

| 7 Nov – 5 Dec 2026, legacy pools | Volume, crvUSD | Turnover (sum of volume / pool value) | Swap fees earned | Blocks in which the scale moved (count, total size) |
|---|---:|---:|---:|---:|
| WBTC | 1.2m | 0.94 | 1.05 | 2, 1.9 points |
| cbBTC | 19.3m | 0.96 | 1.11 | 0 |
| tBTC | 2.3m | 3.71 | 3.78 | 839, 76.0 points |

The tBTC pool's volume per day fell by a quarter from October, but the pool had shrunk by nine tenths, so it turned over 3.7 times its value in four weeks against about once for its siblings, and earned 2.7 points more in fees per share. Under the legacy rule half of fee profit is available to re-pegs. The pool re-pegged in 839 blocks and stayed within a few points of the market until the first days of December. WBTC and cbBTC fell behind in the week of 7–13 November and did not re-peg again, although by 5 December each held more than a point of profit above its floor.

A possible mechanism, which these data do not isolate: a pool near its scale is several times deeper than one 25 to 50 points away, so the same price fall puts more volume and fees through it; and the legacy rule moves the scale a fifth of the way to the pool's own price oracle in one step, so a pool far behind needs a large, costly step while a pool that is close needs small ones. Higher turnover, more re-pegs and a nearer scale went together in tBTC; which came first we cannot say, and we have not looked at who traded there. For the May 2026 pools we have no account of why the chain ended with more open loss than the simulator; from 21 November their fee and scale target come from the policy contract, which the simulator lacks.

Numbers: `runs/tables/autumn_2026_legacy_periods.csv` and `autumn_2026_legacy_dates.csv`.

**The end state is fragile in the simulator too.** Three examples. Feed the May 2026 tBTC simulator the same total donations at a constant rate, not day by day, and its open loss at the end is 9.0 against 2.6 (the chain: 6.1). Drive the May 2026 WBTC simulator with BTC/USD in place of WBTC's own price and it ends with open loss 2.6, not 9.1, so it is above the chain (5.8) on one price series and below it on the other. And on the BTC/USD runs, replacing the legacy WBTC fee of exactly 1.00% by 0.9999991% (the average computed from swaps, which earlier versions of this page used) moved the open loss at the end by a full point, the two runs parting on 13 November; the same change left the wrapper-price run where it was. (The audit of 12 December 2026 found the fee difference; it also notes that the simulator rounds the price oracle's averaging time to ten minutes.)

**Across alternative paths.** Each grey dot below is the simulator on a path with exactly the same 12-second return sizes as the real one but random signs: the same volatility, a different direction. Orange is the simulator on the real path, blue the chain.

![Four quantities across 64 paths with the same volatility](docs/measure_stability_across_paths.png)

Standard deviation across the 64 paths, per pool:

| | Fees | Virtual price growth | Open loss | Marked gain |
|---|---:|---:|---:|---:|
| May 2026 pools | 0.9 – 1.1 | 0.35 – 0.4 | 2.3 – 2.8 | 2.5 – 3.0 |
| Legacy pools | 7.0 – 7.3 | 3.3 – 3.4 | 9.6 – 10.3 | 11.3 – 12.2 |

The open loss ranges from zero up to 11–16 points (May 2026) and 47–50 (legacy), and marked gain inherits that. Virtual price growth is the steadiest quantity. Legacy fees vary a lot across these paths because a random-sign path can end anywhere (net move between −173 and +169 log points), and a pool that is left far behind earns little. This spread is conditional on the real return sizes with random signs; it is not an error bar for the chain.

**Conclusion for anyone comparing parameter sets:** prefer virtual price growth, fees and re-peg spending, and look at them over several paths. Do not rank by marked gain or by LP-against-hold on a single history; that mostly ranks where the last large move happened to leave the pool.

### 3.4 Did fees cover the loss to arbitrage?

We do not observe what arbitrageurs took. The yardstick is an estimate: RV/8 of the outside price, with each hour's squared returns multiplied by how deep the pool's curve was at the market price at the start of that hour ("depth-weighted RV/8"). It assumes a pool kept at the market price with no fee band. The average depth, weighted this way, was 5.9–6.5 of a possible 10 for the legacy pools and about 4.0 of 6 for the May 2026 pools.

**Fees minus depth-weighted RV/8, on chain** (negative = fees fell short; in brackets, fees as a percentage of the estimate):

| Pool | Fee counter | Swap fees only | For comparison: fee counter, with BTC/USD as the outside price |
|---|---:|---:|---:|
| WBTC legacy | −4.15 (82%) | −4.75 (80%) | +0.35 (102%) |
| cbBTC legacy | −5.26 (78%) | −5.61 (77%) | −0.71 (96%) |
| tBTC legacy | −5.13 (80%) | −6.76 (74%) | +0.20 (101%) |
| WBTC May 2026 | −1.46 (81%) | −2.03 (73%) | +0.73 (114%) |
| cbBTC May 2026 | −1.01 (87%) | −1.49 (80%) | +1.34 (125%) |
| tBTC May 2026 | −1.95 (74%) | −2.27 (69%) | +0.30 (106%) |

Weighting by depth every 12 seconds instead of every hour moves the first column by at most 0.3 (legacy: −3.99, −5.11, −4.79).

On this estimate fees fell 1 to 5 points short of the loss to arbitrage in every pool: they were 74% to 87% of it.

The estimate is an upper figure, for a reason visible in the price series. It charges the pool for every 12-second move of the outside price, but squared one-hour returns of the wrapper prices add up to 22% less than squared twelve-second returns (ratio 0.77 to 0.78; `runs/tables/variance_ratio.csv`). A move that reverses before the price leaves the fee band produces no trade: the pool earns no fee on it and loses nothing to arbitrage on it. How much of the 12-second variance is of that kind we have not measured. If all of the variance that is gone at one hour were, the estimate would fall by about a fifth and fees would be roughly 95% to 110% of it. Whether those short-lived moves are tradable prices, or come from how the wrapper/crvUSD series is assembled from several feeds, is open.

The last column shows the same comparison with BTC/USD as the outside price. BTC/USD has less 12-second variance (RV/8 of 3.2 against 3.9 to 4.0 points over the legacy window) and no short-horizon reversal (ratio 0.98 at one hour), and on it fees are within about a point and a half of the estimate. BTC/USD is not the price these pools trade at, so that agreement is not the answer; it shows how much the answer depends on the short-lived part of the wrapper price.

### 3.5 Is all the flow arbitrage?

A separate study classified every swap by where the outside price stood just before it: beyond the pool's fee band (the swap closes a gap), inside the band, or on the wrong side. Swap-fee income by class over each pool's life:

| Pool | Outside price beyond the band in the swap's direction ("closes a gap") | Inside the band | Wrong side | Band unknown | Total swap fees | Simulator fees |
|---|---:|---:|---:|---:|---:|---:|
| WBTC legacy | 16.38 | 1.67 | 0.41 | – | 18.46 | 17.46 |
| cbBTC legacy | 16.52 | 1.54 | 0.29 | – | 18.35 | 17.37 |
| tBTC legacy | 17.68 | 1.34 | 0.20 | – | 19.21 | 17.07 |
| WBTC May 2026 | 3.53 | 0.53 | 0.06 | 1.35 | 5.47 | 4.46 |
| cbBTC May 2026 | 4.49 | 0.64 | 0.06 | 0.96 | 6.15 | 5.54 |
| tBTC May 2026 | 3.60 | 0.35 | 0.02 | 1.15 | 5.13 | 5.77 |

- In the legacy pools 89–92% of swap fees came from gap-closing swaps. The simulator's ideal arbitrage earns 1.1 and 0.9 points more than that class for WBTC and cbBTC, and 0.6 less for tBTC.
- **The other tenth does show up in the totals.** Swaps outside the first class paid 2.1, 1.8 and 1.5 points of fees (WBTC, cbBTC, tBTC). The chain's swap fees exceed the arbitrage-only simulator's by 1.0, 1.0 and 2.1, and its virtual price growth by 1.3, 1.0 and 1.6, which is 9% to 14% of that growth. So the chain pools earned more than the model, by about the size of this flow or half of it.
- **The simulator's arbitrageur is an upper bound, and real arbitrageurs are not that good.** He trades at every 12-second step at no cost, so he collects every round trip of the price beyond the band. The separate study measured that real gap-closing swaps come late and in slices and leave the trader 9 to 30 bp per dollar. Two crude frictions in the simulator show the direction: a cost of 5, 10 or 20 bp per trade lowers legacy fees from about 17.3 to 15.1–15.7, 13.8–14.3 and 12.5–12.7; a cap on the trade per step of 0.1% or 0.05% of pool value lowers them to 15.6–17.0 and 14.9–15.1. Neither is calibrated to the measured behaviour. Both put arbitrage-only fees below the 16.4 to 17.7 that the chain's gap-closing swaps paid. If that holds with a calibrated arbitrageur, the chain's gap-closing class contains gaps the model does not have, and the other flow is worth more than its own 1.5 to 2.1 points of fees.
- **How the other flow can add more than its own fees.** A swap inside the band pushes the pool price toward one edge. If the market then moves the other way, arbitrageurs have to undo the push as well, which is extra gap-closing volume and fees; if the market moves the same way, the swap only replaced arbitrage volume. And fee income is re-peg budget: a pool that earns more stays nearer the market, where it is deeper and earns more per price move (the donation effect of section 3.2). Whether these account for the difference is not tested; that needs the non-gap-closing swaps replayed through a simulator with a calibrated arbitrageur (section 5).
- The class says where the outside price stood before the swap. It does not say who traded or whether the trade was profitable. Some swaps in the first class overshoot: counting only those that ended nearer the outside price, the legacy share is 86% to 88% (computed by the audit from the per-swap data).
- "Inside the band" is not proof of non-arbitrage flow: the class depends on which second's outside price is used, and a twelve-second mismatch moves swaps between classes.
- For the May 2026 pools 16% to 25% of fees is unclassified, so no split is claimed there.

These are per-pool totals from that study (`runs/tables/flow_class_fee_share.csv`); the per-swap classification is not in this repository.

---

## 4. Why "shuffle the returns" does not measure mean reversion

A common idea: shuffle the historical returns to destroy any serial dependence, rerun the simulator, and call the difference from the real path the contribution of mean reversion. We ran two versions, 64 random draws each, on the legacy WBTC parameters without donations:

- **Random signs:** keep the size of every 12-second return, flip each sign at random. Volatility is identical; the net move becomes random (in these 64 draws from −138 to +169 log points, mean 0).
- **Plain shuffle:** permute the returns. Volatility and the net move are identical; the order, and with it the clustering of volatility, is lost.

![The shuffle test, two versions](docs/shuffle_test_two_nulls.png)

| Marked gain, points | Constant product | A = 9 with price scale |
|---|---:|---:|
| Real path | +3.03 | −6.02 |
| Random signs: mean (median) of 64 | +3.64 | +0.27 (+5.70) |
| Plain shuffle: mean (median) of 64 | +3.68 | −12.38 (−16.37) |

For constant product the two versions agree with each other (3.64 and 3.68; the standard deviation across draws is 0.09), and both put the real path 0.6 lower. That difference has a plain reading: the wrapper price has short-lived moves that reverse (end of this section), and either shuffle turns them into lasting moves that cross the fee band and earn fees. On BTC/USD, which has no such reversal, all three numbers agree within 0.1 (3.13, 3.02, 3.06). For the concentrated pool "real minus shuffled mean" is −6.3 by one version and +6.4 by the other.

The reason is section 3.3. The plain shuffle keeps the whole −0.91 net move and on average spreads it evenly over the window, which leaves the pool far from its scale at the end (open loss 20.4 on average, against 13.1 on the real path). Random signs make the net move random and small on average (open loss 9.8). Open loss at the end date is 3.3 of the 6.3 points of the first difference and 7.3 of the 6.4 of the second. Half or more of each difference is where the pool was standing when the clock stopped.

Three further versions (shuffling or sign-flipping blocks of 5 minutes to 7 days, 16 draws each, and reversing time) are in [`runs/README.md`](runs/README.md); they do not rescue the idea.

**What the price data say directly.** Take the sum of squared returns over a horizon and divide by the sum of squared 12-second returns over the same span. The ratio is 1 when returns are uncorrelated, below 1 when moves tend to reverse within the horizon, above 1 when they tend to continue. For WBTC in crvUSD over the legacy window: 0.92 at 1 minute, 0.86 at 5 minutes, 0.78 at 1 hour, 0.77 at 4 hours, 0.81 at 1 day, 0.87 at 7 days, 1.15 at 30 days (cbBTC and tBTC are within 0.02 of these). Each is the average over every possible starting point of the sampling grid; single starting points range over 0.73–0.97 at one day, 0.71–1.22 at seven days and 0.85–2.24 at thirty days. So: moves tend to reverse within minutes, a fifth of the 12-second variance is gone at one hour, and from an hour to a day the ratio does not move further; at a week and a month the estimates are too loose to read, with about 62 and 14 non-overlapping periods. The reversal belongs to the wrapper/crvUSD series, not to bitcoin: for BTC/USD the same ratios are 1.06, 1.04, 0.98, 0.98, 1.01, 1.07 and 1.41. It may be the wrapper's premium, crvUSD's own price, or how the series is assembled; we have not separated these. A flat ratio does not rule out dependence of other kinds, such as clustering of volatility. The window's "trend" is one net move.

---

## 5. What follows, and what is open

- **Use the accounting split, not counterfactual paths, to describe a pool's history.** It needs no model. Two of its terms are remainders, so read "re-peg loss" and "open loss" as defined in section 3.1.
- **The arbitrage-only simulator is usable for fees, re-peg spending and virtual price** of these pools, provided it is given the real donation flow and parameter history. Known misses: legacy tBTC fees (3.8 short) and re-peg loss (2.2 low); in five of six pools it ends a little below the chain on both. It is a retrospective replay with approximations: for the May 2026 pools average fees computed after the fact where the fee policy cannot be expressed, a rounded oracle averaging time, and no policy contract for the May 2026 pools.
- **It did not reproduce the marked value at the end date** in any of the six pools (3 to 6 points off in open loss), and across paths that value varies by many points.
- **It cannot choose A or the fee for an LP's return.** In the model every trade the pool makes is one an arbitrageur chose because it was profitable after the fee. If the price in dollars has no drift, the pool's expected dollar value therefore cannot exceed that of holding its starting assets; fees only narrow the gap. (Donations are left out of this statement, and expected log return is a different measure.) The simulator can rank parameter sets by fees or virtual price growth in the model, but an optimum for the LP needs the flow that is not arbitrage, how that flow responds to depth and fee, and a statement of what the LP is paid for.
- **RV/8 is not a ceiling on virtual price growth.** For a concentrated pool the yardstick for fees is depth-weighted RV/8, and virtual price growth can exceed RV/8 without any harvesting, because virtual price ignores the open loss. (Marked gain can exceed RV/8 too on a single path, by up to 30% in our constant-product runs.)

Open:

1. Who traded in the legacy tBTC pool after it shrank in November, whether that volume was arbitrage, and why the May 2026 pools ended with more open loss than the simulator (section 3.3).
2. Results with the window ended before the fall and extended past 5 December.
3. Whether the wrapper-price noise is tradable.
4. Replaying the measured non-gap-closing swaps through the simulator, to test whether they account for the fee and position gaps of section 3.3.

---

## 6. Checks behind the results

- **Curve parameter.** 300 real swaps per pool were recomputed with the simulator's formulas. With A = 9 (legacy) and 5 (May 2026) 1,607 of the 1,622 swaps with a non-zero output agree to 1 part in 100,000 (the rest are tiny swaps where one base unit is a visible fraction; 178 sampled swaps had zero output); with A off by one the median error is 0.3% to 2.4%. This fixes the value of A; it is not a replay of the simulator against every swap. `runs/scripts/s00_check_A_convention.py`, `runs/tables/A_convention_summary.csv`
- **On-chain state.** 20,351 raw contract-storage reads were compared field by field with the decoded pool state (20,075 on the same block, 273 against the last earlier state, 3 before any decoded state and so not comparable): no mismatch in 20,348 comparisons. [`onchain/README.md`](onchain/README.md) (the raw storage reads are not in the data bundle)
- **Simulator defects found and avoided.** With more than one thread, upstream minisim silently drops configurations (in 27 of 100 repeated jobs in one test), so every run uses one thread per process. Its JSON writer ignores the output-stride option; `sim/patches/0001` fixes output only, and the patched binary reproduces upstream results byte for byte.
- **Parameter schedule.** `sim/patches/0002` switches fee, profit share, step cap and donation rate at given times and carries the pool state through, including the profit floor (see the correction in section 3.2). Without a schedule its results are identical to the previous binary. Its 53 tests were each first shown to fail against a deliberately broken build; the two floor tests were rewritten on 12 December 2026 with the correction and checked against five broken variants of the rule. [`runs/sched_README.md`](runs/sched_README.md)
- **Synthetic paths.** Three separate checks on generated paths. On random walks with constant volatility, a constant-product pool's marked gain, averaged over 64 paths per setting, is within 0.05 RV/8 of the κ formula. The constant-product accounting identity holds to 7·10⁻¹⁶. With mean reversion or trend planted in the path, "real minus random-sign mean" for a concentrated pool (A = 5) has the planted sign in all 14 settings, with size off by up to a factor of 2.9. [`sim/validation/README.md`](sim/validation/README.md)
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
4. computes the on-chain quantities, builds the simulator configurations from chain data (parameter changes, daily donation rates), runs the simulator on the real price path (12 tasks: six pools, two price series, several donation variants each), and collects the tables;
5. rebuilds the tables behind sections 3.1 to 3.4 and redraws every figure on this page. The figure of section 4 and the grey dots of the 64-path figure are redrawn from stored tables.

**Time.** On a 128-core machine with 24 processes: about three and a half minutes including the build. With 8 processes expect a few minutes more; the twelve simulator runs take about 25 seconds each.

**Checked on 12 December 2026 from a fresh clone (see the commit log for the last such run):** all tests passed, and the regenerated CSV tables and figures were identical to the stored ones.

`./reproduce.sh full N` also reruns the 64 random-sign paths per pool and price series (780 simulator tasks, about 25 seconds each). In quick mode those rows keep their stored values.

**Which numbers come from where:**

| On this page | File | Rows |
|---|---|---|
| 3.1, 3.2, 3.4 tables | `runs/tables/terms_terminal.csv` (values are fractions; ×100 for points) | `kind = sched`, `driver = wrapper` (this page) or `btc_usd` (the labelled comparisons); `src = chain`, or the simulator run `A\|real\|L\|dondaily` (legacy) / `A\|nat\|S\|dondaily` (May 2026); "no donations" ends in `b0`, constant-rate donations in `donflat`. Columns: `F` fees, `Fsw` swap fees, `D` donations, `R` re-peg loss, `M1` virtual price growth, `Open`, `M3` marked gain, `H` cost of net move, `M4` LP vs 50/50 hold, `leak` fees minus depth-weighted RV/8, `c_bar_rv` average depth, `mean_abs_z` average distance. |
| 3.2 differences | `runs/tables/terms_sim_minus_chain.csv` | same keys |
| 3.3 dated table, figures | `runs/tables/terms_daily_series.parquet` | daily rows, same keys; `z` = ln(market/scale), `x` = log price change |
| 3.3 spread over 64 paths | `runs/tables/sim_sched_terminal.parquet` | `arm = P1` (random signs), `P0` (real path) |
| 3.1 benchmarks | `runs/tables/onchain_measures.csv` | `window = life`; `lnM4`, `lnM5_<rule>` |
| 3.3 autumn tables | `runs/tables/autumn_2026_legacy_periods.csv`, `autumn_2026_legacy_dates.csv` | from `runs/scripts/s15_autumn_2026_legacy.py` |
| 3.4 and 4 variance ratios | `runs/tables/variance_ratio.csv` | from `runs/scripts/s14_variance_ratio.py` |
| 3.5 | `runs/tables/flow_class_fee_share.csv` | stored totals |
| 4 | `runs/tables/null_arms_life_by_seed.csv` | `unit = life__wbtc_v21`, `source = wbtc_crvusd_12s`, `cid = A\|real\|L\|b0` or `cp\|real\|L\|b0`; `arm` P0 real, P1 random signs, P2 shuffle |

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
| A | Stableswap amplification. For a small trade at the scale, depth is 1 + A times constant product. |
| Arbitrage-only | The only trades are those that bring the pool price back to the edge of its fee band. |
| Cost of the net price move | ln cosh(x/2) for a log price change x: how far a constant-product position falls behind the 50/50 hold. |
| Depth | Size of trade needed for a given small price change, relative to a constant-product pool of the same value. |
| Depth-weighted RV/8 | RV/8 with each hour's squared returns multiplied by the depth of the pool's curve at the market price at the start of the hour: our estimate of the loss to arbitrage of a concentrated pool. |
| Donation | Value added to the pool without shares for the giver; the pool holds the new shares and releases them to all LPs over seven days. |
| Marked gain | Pool value at the outside price relative to a fee-less constant-product position. |
| Open loss | Virtual price growth minus marked gain: what the pool carries from the market being away from the scale. |
| Re-peg loss | Fees plus donations minus virtual price growth: a remainder, attributed to re-pegs. |
| Point | 100 × natural-log growth; about 1%. |
| Price scale | The price around which the pool is concentrated. |
| Re-peg | The pool moving its price scale toward the market. |
| RV, RV/8 | Realized variance of the log price over the window; one eighth of it approximates the loss to arbitrage of a fee-less constant-product pool, for small steps. |
| Variance ratio | Sum of squared long-horizon returns divided by the sum of squared 12-second returns over the same span. 1 for uncorrelated returns, below 1 when moves tend to reverse, above 1 when they tend to continue. |
| Virtual price | The pool's size number `xcp` (computed from balances and price scale) per LP share. On this page: per share excluding unreleased donation shares. |
| `xcp_profit` | The pool's on-chain counter of fee income. |
| κ | Share of RV/8 a fee recovers on a random walk: η/(1+η), η = √2·fee/σ, σ the standard deviation of a 12-second return. |

---

## 10. Questions a first reader asked, with answers

A reader with general Curve and YB background, and no knowledge of this project, read an earlier version of this page and everything it links to. These are the questions that reader raised. Most are now answered in the text; each is answered here in one place.

**Whose return is this? Does it say anything about YB token holders?**
It is the return of one plain LP share of the Curve pool. YB holds such shares with leverage and pays the donations out of its holders' interest; none of that is modelled. The results say how the underlying pool behaves, which is one input to a YB holder's return, not the return itself.

**What exactly does "arbitrage-only" assume?**
One arbitrageur per 12-second step, trading to the edge of the fee band whenever that is profitable, with no gas cost; no other swaps; no deposits or withdrawals; the pool starts balanced. On chain, deposits and withdrawals do happen; balanced ones cancel out of per-share quantities, but section 3.3 shows a case where a large withdrawal was followed by very different behaviour.

**Are the three identities a finding?**
No. Re-peg loss and open loss are defined as their remainders. The finding is that the open loss so defined follows one curve in the distance from the scale, to within a few hundredths of a point, on chain as in the simulator (figure in 3.1).

**Which outside price is used, and why not BTC/USD?**
Each pool's own: the wrapper's dollar price divided by crvUSD's dollar price. That is the pair the pool trades. BTC/USD treats a wrapper token as one BTC and crvUSD as one dollar; earlier versions of this page used it as the default, and it now appears only as a labelled comparison. The choice matters. On chain, fees, re-peg loss and virtual price are the same on both by construction, but fees against the estimated loss to arbitrage are 74% to 87% on the wrapper price and 96% to 125% on BTC/USD (3.4), because a fifth of the wrapper series' 12-second variance reverses within the hour. In the simulator the price series is the input, and results can differ a lot: the May 2026 WBTC run ends with open loss 9.1 on its own price and 2.6 on BTC/USD (3.3).

**Which simulator run is behind each number?**
Wherever the page says "simulator" without qualification: one run per pool with the real parameter history (the last May 2026 period approximated by a flat fee, section 2), each day's real donations, the wrapper's price in crvUSD, real price path. Other runs are labelled where they occur: "no donations", "constant-rate donations", the 64 random-sign paths (3.3), and the shuffle test of section 4, which uses the legacy WBTC parameters without donations.

**Why did the simulator's scale sit further from the market than the chain's before the November fall?**
Not explained. In October the legacy WBTC and cbBTC pools moved their scale in 174 and 52 blocks and closed nearly the whole distance, while the simulator re-pegged twice and the tBTC pool once. Their fee income that month was only a little above the simulator's (0.69 and 0.62 points against 0.55), so missing fees do not obviously account for it (3.3).

**Why could the legacy tBTC pool keep re-pegging through the fall?**
After LPs withdrew nine tenths of it in early November, its volume fell far less than its size. It turned over 3.7 times its value in four weeks against about once for its siblings, earned 2.7 points more in fees per share, and re-pegged in 839 blocks. Staying near the scale keeps a pool deep and its re-peg steps small, which may be why the position lasted; the data do not separate cause from effect (3.3). Who supplied the volume is open.

**What differs between the legacy and May 2026 pools beyond A and the fee?**
The May 2026 contract lets the share of profit reserved from re-pegs be set (0.30 to 0.49 here, against a fixed half), caps the size of one re-peg step (0.5%, later 0.6%), and can take its fee from an external policy contract (from 21 November 2026). See the table in section 1 and `onchain/pools.md`.

**How many times did the May 2026 parameters change?**
Three changes, giving four periods: from launch, from 17 August (WBTC) or 29 August (cbBTC, tBTC), from 7 September, and from 21 November 2026.

**What does the rebalancing benchmark pay?**
0.05% of the amount traded at each rebalance, charged once on that amount.

**Why does the window end on 5 December 2026?**
The 12-second price series ends there. Chain data run two days further. The date falls inside a sharp fall, which is why section 3.3 shows the results at several dates.

**"A re-peg may spend a share of profit" and "share of profit kept": which is it?**
One parameter, stated from two sides. A re-peg is allowed only if, after it, the pool's virtual price is still above a floor. In the legacy pools the floor is half of accumulated fee profit. In the May 2026 pools the floor rises by the reserved fraction of each new piece of profit, so with 0.30 reserved, re-pegs can use up to 0.70 of profit earned while that setting is in force.

**Is the fee a percentage of the trade?**
Yes, a fraction of the traded amount. 1.00% is 100 basis points.

**Is the conclusion about mean reversion "there is none"?**
No. It is that one history cannot measure its contribution. In this window the wrapper prices in crvUSD reverse part of their moves within the hour (a fifth of the 12-second variance is gone by then) and show nothing further from an hour to a day; BTC/USD shows no such reversal; longer horizons are too loosely estimated to read (section 4).

**Is "the simulator reproduces the pools" overstated?**
For the end-of-window marked value, yes, and the page no longer says it. For fees and virtual price the per-pool differences are in the table of section 3.2: 0.2 to 1.6 points, with legacy tBTC fees 3.8 short, and the simulator below the chain in five pools of six. Donations are fed in, so they are not evidence.

**Do donations cause the extra fees, or is that an artefact of the simulator?**
In the simulator on the real path, adding donations raised legacy fees by 5 points, with the pool staying twice as near the market. Across random-sign paths the effect is positive in most runs for the legacy pools and slightly negative in most for the May 2026 pools, so it is not a general law of the model. On chain there is no pool without donations to compare.

**What does `reproduce.sh` not verify?**
The inputs (price series and decoded pool tables are taken as given, with checksums), the wide sweep behind section 4 (run before 13 December 2026 with the averaged legacy fee of 0.9999991% in place of 1.00%, and not repeated), the synthetic-path checks, the per-pool flow totals of section 3.5, and the on-chain check of the donation source. The table in section 7 lists each.

**Are donations really paid by the same people who receive them?**
Almost entirely. Checked on chain on 12 December 2026, twice and independently: per pool, YB's donations equal the interest collected from the YB position's own debt to the last unit; all but five of 82,529 donations pay out a collection made in the same transaction, and the five pay out an earlier one; the only other donation in six pools is a single one of 10⁻¹⁸ crvUSD. Outside LPs received at most about 0.1% of donations (0.002% to 0.13%, depending on whether the pool's own unreleased donation shares are counted in the supply). The interest rate is set by YB's admin, not by a market. Within a legacy pool, which two YB vaults share, 81% to 92% of what the older, smaller vault pays comes back to it directly, and the rest goes to the other vault's holders; that vault pays into the same pool, so counting both directions the older vault receives about as much as it pays. These are allocations by share at the time of each donation; actual receipts through the seven-day release were not tracked. The scripts and tables of this check are not in the repository.

**Has this page been audited?**
Yes, on 12 December 2026, by a second model asked to question every number and wording. It recomputed the tables and found, among other things: the May 2026 simulator applied the profit-floor rule differently from the contract (fixed and rerun; section 3.2); the rebalancer comparison quoted the worst rule as the best (fixed; 3.1); the variance-ratio estimator averaged a duplicated starting point and mismatched spans (fixed; section 4); re-peg counts that left out moves made outside swaps (fixed; 3.3); and a number of statements that claimed a cause or an exactness the data do not support (reworded throughout). The same model then rebuilt everything from a fresh clone in a separate workspace (build, 84 tests, all 780 simulator tasks): every regenerated table and figure was identical to the stored one, 281 of 285 table cells matched at the precision shown (the four rounding slips are fixed), and the corrected profit floor matched the contract's floor at every one of the 2,465 scale-changing blocks of the May 2026 pools after a change of fraction (the old rule contradicted 192 of them). Its remaining objection that we do not act on: "re-peg loss" and "open loss" are names for remainders, which a stricter page would call residuals.
