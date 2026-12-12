> Header added later; the text below is unedited. This is the instruction given in December 2026 to an independent adversarial reviewer (another model, Codex gpt-6.1-sol) for the earlier write-up in `report/`; "the owner" is the project owner, and the paths it names are in the reviewer's working copy, not in this repository.
> Its review (`codex-gpt-6.1-sol-adversarial-review.md`) led to section 4 of the top-level `README.md`. Shorthand (M1 to M5, P0 to P5, HODL = the 50/50 hold) is explained in the "How to read this document" block of `runs/README.md`.
> `README.md` is current; where this file and `README.md` differ, follow `README.md`.

You are an adversarial reviewer. Your job is to find what is wrong, not to confirm. Work read-only in this folder (/home/george/tmp/minisim-gain-attribution). You may run read-only analysis (python via `uv run --no-project --with numpy --with pandas --with pyarrow python`) on the stored tables, and you may write scratch files only under /tmp. Do not modify anything in this folder or in /home/george/datasets.

## What was asked
The owner asked: using the "minisim" AMM simulator (sim/upstream-minisim, a two-coin stableswap-invariant pool with a moving price scale, arbitrage only, no Yield Basis leverage), split the pool's gains into (a) volatility harvesting, (b) mean reversion, (c) the rest, and compare with the on-chain record of the six Yield Basis BTC Curve pools over their lifetimes. Liquidity movements are not replayed; normalized values are compared. Requested measures: net virtual price growth, xcp_profit against harvesting estimated from realized volatility, LP against HODL (50/50 untouched), LP against a rebalanced portfolio paying 5 bp. The owner proposed three tests and said they might be wrong:
 - Ceiling: if arbitrage-only APY exceeds sigma^2/8, the excess is mean reversion in the data or donations being counted.
 - Shuffle: shuffle returns to destroy autocorrelation and rerun; what survives is harvesting net of the leak, what disappears was mean reversion.
 - One-path caveat: a replay is one draw of the net move; report LP against HODL across several windows.
The owner's standing rule: no arbitrary thresholds or pass/fail gates; disaggregate and report.
The owner's theory note is in review/owner-theory-note.md.

## What exists
 - market/README.md and market/*.npz: 12-second price series.
 - onchain/README.md, pools.md and tables: on-chain panels of the six pools.
 - sim/: simulator copy, patches/, harness/ (paths.py, measures.py, benchmarks.py, run.py, synthetic.py, tests/), validation/README.md with synthetic tests T0..T6.
 - runs/README.md, runs/scripts/, runs/tables/: lifetime replays and the on-chain comparison.
 - report/minisim-yb-btc-pools-gain-attribution.md: the draft report with the conclusions.

## What to review (all levels)
1. Code and accounting: errors in the path arms, measures, benchmarks (HODL, rebalancing with cost), on-chain normalization (which LP supply, donation shares, marking price), the join between simulator and chain, units, off-by-one in windows, look-ahead. Check numbers in the report against the tables; recompute a few independently.
2. Whether each test tests what it claims: could it give the same answer whether or not the claim is true? Is sign randomization a valid null for "no mean reversion" for this path-dependent pool? Does "P0 minus mean(P1)" identify mean reversion, or something else (e.g. the net move, skewness, the leverage effect, jump asymmetry, the end-of-window state)? Is M3 the right object for the sigma^2/8 ceiling? Are the synthetic validations circular?
3. Logic and reasoning: gaps in the chain from evidence to each conclusion in the report; conclusions stated more strongly than the evidence allows; coincidences read as findings (e.g. the claim that on-chain marked gain net of donations equals the simulator); alternative explanations not considered.
4. Unstated assumptions: in the simulator (one arbitrageur per 12 s at the mark, no gas, uncapped size, fixed liquidity, starting balanced), in the driving price series, in treating donations as separable and subtracting them, in comparing a fixed-parameter simulation with pools whose parameters and size changed, in the use of RV at 12 s.
5. Meta level: is the three-way split well defined and exhaustive? Can the question be answered by this design at all? What would a correct design need that this one lacks? Is anything the owner asked for missing or silently changed? Does the report hide or underplay anything the tables show? Are any arbitrary thresholds or gates smuggled in?

## Output
A numbered list of findings, most serious first. For each: what is wrong, where (file and line or table), the evidence (your own recomputation where possible), why it matters for the conclusions, and what would fix it. Separate "confirmed by my own check" from "suspected". End with the three findings that most change the report's conclusions, and anything you checked and found sound. Be specific and blunt; no praise.
