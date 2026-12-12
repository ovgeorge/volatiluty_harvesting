> Header added later; the text below is unedited. This is the theory note supplied by the project owner at the start of the work (pasted with the request), proposing the ceiling, shuffle and one-path tests that sections 4 and 5 of the top-level `README.md` discuss; HODL is the 50/50 hold.
> It uses depth 1 + 2A for the concentration c; the value measured against real swaps is 1 + A (README.md sections 1 and 6), so read every c = 1 + 2A below as 1 + A.
> `README.md` is current; where this note and `README.md` differ, follow `README.md`.

(Owner's note, pasted with the request.)

Terms: V pool value; HODL holding the initial 50/50 basket; r_i step log return, r_H net log return over the holding period; RV = sum r_i^2 (sigma^2 per unit time); f fee rate; U uninformed volume, u = U/(V*H); kappa fee recapture (share of arbitrage loss that arbitrage fees pay back); s price scale, z = ln(price/s); c concentration (depth at the scale relative to xy=k; c = 1 Uniswap, c = 1 + 2A for a 2-coin stableswap core); a repeg step; VR_hold = E[r_H^2]/RV; VR_scale the same ratio with moves measured from the scale; slip repeg slippage in units of RV; phi reserved_profit_fraction; d donation_rate.

Part 1 Uniswap (c = 1)
1. LP - HODL ~ Fees - (V/8) r_H^2.
2. r_H^2 = RV + cross-products. RV part is a certain loss to arbitrageurs. Cross-product part is positive for the LP when returns reverse, negative when they trend.
3. Fees ~ kappa (V/8) RV + f U.
4. E[LP - HODL] ~ (V/8) RV (kappa - VR_hold) + f U.
5. kappa - VR_hold = -(1 - kappa) + (1 - VR_hold): an arbitrage leak plus a bet on mean reversion.
6. kappa < 1 on a random walk. kappa = eta/(1+eta), eta = sqrt(2) f / sigma_block. So arbitrage fees alone never beat HODL; profit must come from mean reversion or uninformed flow.

Part 2 price scale
7. Concentration multiplies everything near the scale by c. The loss is measured by distance z from the scale, not the move since the start.
8. Moving the scale leaves balances unchanged, resets z (loss already incurred can no longer be recovered), and shifts the pool's quote by a(1 - 1/c), which arbitrage corrects at a cost of (c-1)^2 a^2/(8c) of V.
9. E[LP - HODL] ~ (V/8) RV [ c kappa - VR_hold - (c-1) VR_scale - slip ] + f U + donations burned.
10. Four terms: -c(1-kappa) leak; +(1-VR_hold) unlevered mean-reversion bet; +(c-1)(1-VR_scale) levered mean-reversion bet over the memory of the scale; -slip.
11. Random walk: VR_scale = 1 whatever the repeg rule, so scale speed does not change expected loss.
12. Otherwise a slow scale wins under mean reversion; a fast one under trends longer than its memory.

Part 3 repeg budget
13. (1 - phi)(c kappa sigma^2/8 + f u) + d >= (sigma^2/8)[(c-1) VR_scale + slip]. Deployed rule corresponds to phi = 1/2.
14. Donations count in full (donation shares burned during rebalancing).
15. If the inequality fails, the scale lags, z grows, concentration and fees fall, the pool gets stuck.
16. phi and d act through VR_scale and how concentrated the pool stays. Donations are a transfer from donor to LPs.

Part 4 active fee and A
17-20. Fee: hold eta constant, f* = eta* sigma_block/sqrt(2); leak roughly cubic in volatility at fixed fee. A needs the response of uninformed volume to depth, VR_scale, and the budget as a ceiling.

Tests proposed by the owner:
Ceiling test. If the arb-only APY exceeds sigma^2/8, the excess is not harvesting. It is mean reversion in the data, or donations being counted.
Shuffle test. Shuffle the returns to destroy autocorrelation and rerun. What survives is harvesting net of the leak; what disappears was mean reversion.
One-path caveat. A historical replay is a single draw of the net move. If the pair ended near its starting price, realized VR_hold is far below 1 and the result looks better than its expectation. Report LP against HODL as well, across several windows.
