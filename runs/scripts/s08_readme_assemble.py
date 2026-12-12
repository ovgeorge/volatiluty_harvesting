#!/usr/bin/env python
"""Stage 8: assemble runs/README.md from the text below and runs/tables/md/*.md."""
import os
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MD = f"{R}/tables/md"
def m(n): return open(f"{MD}/{n}.md").read().strip()
def sec(title, *parts): return f"\n## {title}\n\n" + "\n\n".join(parts) + "\n"

H = """# Pool-lifetime replays of an arbitrage-only AMM simulator against the Yield Basis BTC pool record

Six pools (wbtc/cbbtc/tbtc, legacy v21 with A=9, May26 v3 with A=5), simulator = patched minisim (sim/patched-minisim, sha256 `0eb70213...90f8c1`), harness modules in `sim/harness` unchanged. Everything under `runs/` is derived; nothing was written to `~/datasets`, nothing was downloaded. No threshold, gate or verdict is used: numbers, full seed distributions, counts. Units: `_u` = natural-log growth divided by RV/8 of the window's driving price; `pct` = 100 x log growth. "P0 below" = number of P1 seeds whose value is below the P0 value (so P0 sits at that rank of n+1).

Layout: `scripts/` (stages s00..s08, `sweep.py` worker, `launch.py` blade fan-out, `common.py`), `units/` (one JSON per window x pool: configurations, arms), `out/<unit>/parts` (every task's parquet; 26,964 tasks), `tables/` (csv/parquet), `tables/md/` (the markdown fragments used below), `figs/` (PNG + PDF), `logs/`.

## Reproduction (stage by stage, from `sim/`)
```
./py ../runs/scripts/s00_check_A_convention.py                     # A check, seed 20261210
(cd ../runs/scripts/cpp && g++ -O2 -std=c++17 -I../../../sim/upstream-minisim -I../../../sim depth_probe_A5_A9.cpp ../../../sim/upstream-minisim/libminisim.a -o depth_probe_A5_A9 && ./depth_probe_A5_A9 > ../../tables/depth_table_A5_A9.csv)
./py ../runs/scripts/s01_make_units.py                              # windows, parameter sets, configurations -> units/*.json
python3 ../runs/scripts/launch.py --name sweep --threads 8          # 19 blades a2..a10,b1..b10 (never a1), tmux mgain-sweep-<k>; sweep.py --shard k/19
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
"""

DEF = """* **Simulator measures** (harness): M1 xcp_real growth (virtual price), M2 ln xcp_profit, M3 ln V/(V0 sqrt(p/p0)), M4 ln V/(V0 (1+p/p0)/2) (HODL = 50/50 basket of the window start), M5 = V/V0 against the rebalanced 50/50 with 5 bp, one leg, ten rules (per1h, per4h, per1d, per1w, per30d, band0.5, band1, band2, band5, band10) and `best` = the rule with the highest benchmark value on that path. Turnover = notional/V at the end. Fee income in the simulator is a proxy: turnover x time-average fee.
* **On-chain measures, same windows, marked with the same price series** at the 12 s slot of the block timestamp (the panel price of a block uses information strictly before the block, the same alignment as the simulator step). State at t = end state of the last event block with timestamp <= t; flows = events with t0 < timestamp <= t1. Value per LP share V(t) = (bal_crvusd + bal_asset P(t)) / S(t).
* **Which supply S** (primary): S_eff = lp_supply - donation_unlocked_shares(t), where unlocked(t) = min(ds, ds (t-last_release)/duration) (1 - clip((expiry-t)/period, 0, 1)) (reproduces the stored column to 1e-13). `lp_supply` (totalSupply) contains the shares the pool minted to itself for donations; they are burned linearly over 7 days, so the claim of the holders on pool value rises as they unlock; S_eff counts the part already released, and it is the supply the contract itself uses in the re-peg profit test. Variants in `onchain_measures.csv`: `_all` (divide by lp_supply; the stored virtual_price; donations enter only on release and burn) and `_exall` (divide by lp_supply - donation_shares; donations count at once and the locked claim is ignored). M1 = ln(xcp/S at t1 over t0) (xcp = stored virtual_price x lp_supply); M2 = ln(1 + (xcp_profit(t1) - xcp_profit(t0))/vp(t0)) (the simulator's xcp_profit starts at 1 and adds increments relative to the initial xcp; `lnM2_ratio` = ln(xp1/xp0) also stored); M3, M4, M5 from V as above; M5 benchmarks computed on the window's price path with the harness family.
* Donations = sum ln(1 + donation value / pool value before) (pool value at price_scale); fee income = sum fee_crvusd / pool value before the swap; turnover = sum volume_crvusd / pool value before the swap (per-swap normalisation, so LP deposits and withdrawals do not enter); swap count; price_scale moves from swaps (count and sum |log|; `n_moves_blocks` from event-row changes also in the csv); time-average |ln(P/price_scale)| on the 12 s grid; RV = sum of squared 12 s log returns of the driving price, RV/8.
* **Realized fee** of a window = sum(emitted fee rate x crvUSD volume)/sum(volume). The pools.md "volume-weighted fee" (103.5 bp for the legacy pools although every swap is charged 100 bp) is fee income valued at price_scale over crvUSD volume; it is listed as `fee_income_over_volume_bp` in `windows.csv` and is not used as a fee rate.
* Reference estimates: kappa = eta/(1+eta), eta = sqrt(2) f / sigma_step (harness), kappa x RV/8 for c = 1; c-weighted = (mean depth c(|ln(P/s)|) over hourly rows) x kappa; the harness depth table has no A = 9, so `runs/tables/depth_table_A5_A9.csv` was produced with the unmodified libminisim (`scripts/cpp`; c(0) = 10.000 for A = 9, 6.000 for A = 5).
"""

A = """Port of newton_D_2 / newton_y / Stableswap::computeD / computeY to Python Decimal (60 digits), same iterations and stopping rules. 300 swaps per pool (30 in each volume decile, random with seed 20261210) that are the only state-changing operation of their block, so the pre-swap state is a stored state (balances, price_scale); real input amount; output before fee = emitted tokens_bought + fee. Two variants: D recomputed from the balances (what minisim does) and the D stored on chain. Relative difference |sim - real|/real:

""" + "{A}" + """

With the **on-chain A (9 legacy, 5 May26) minisim's A is the on-chain A**: median relative difference 1e-22 (the integer granularity of the emitted amounts), and with the stored D the absolute difference is at most 2.5 wei in every sampled swap of all six pools. The larger quantiles in the table are the dust swaps (outputs of a few wei, relative difference of 1 wei) and, with D recomputed, the Newton stopping rule (|dD| <= 1e-6 absolute) which matters only for trades of size comparable to 1e-6 crvUSD x pool scale ratio; by volume decile in `tables/A_convention_by_size_decile.csv`, all samples in `A_convention_samples.csv`. Median |relative difference| with other A values (D recomputed):

""" + "{ALT}" + """

So minisim A = A_stored/1e4 (Ann = 2A in the contract and in `newton_D_2`, which multiplies A by N). Depth at balance c = 1 + A confirmed with the unmodified probe (A=9: 9.99999996, A=5: 5.99999999).
"""

TAIL = """
## Caveats, failures and things that look odd (all named)
1. **No crash, no non-convergence, no empty output** in 26,964 tasks (`sim_failures.csv` is empty; every terminal row finite). I did not detect a simulated pool running out of a coin (minisim has no such flag; a state with a non-positive balance would have raised or produced non-finite values). The harness `tests` were not re-run.
2. **May26 regime 1 lp_profit_fraction**: the stored state series has reserved_profit_fraction 0.3010101009 from initialisation (the 0.5 is the pre-initialisation deployment value), so R1 uses 0.301; the user-listed 0.5 is run as `R1x` in reg1 windows (native fee, both curves).
3. **Native fee for regime 4** (oracle policy, 30-200 bp, rule not ported) is not expressible: the `real` (window-realized flat) fee and the grid stand in; `nat` of R3/R4 (130 flat) is the grid point g130.
4. **Parameter sensitivity is large and not smooth** in the A=5 pool: for example W-life wbtc_v3 wrapper P0 M3 is -2.0 (R1), -4.0 (R2), -2.4 (R3), -3.9 (R4) units; btc_usd R1 +0.3, R3 +1.3, R2/R4 -5.6. The ordering of P0 and chain depends on the parameter set; all four are shown.
5. **Windows differ from the real pool at the start**: the simulated pool starts balanced at the market price with price_scale = price; the real pool did not (z0 table below; first-liquidity windows start from a 154 crvUSD seed deposit with a balanced pool). LP flows are not replayed; normalised forms are compared.
6. **Short windows have small RV/8** and the unit columns blow up: reg2 cbbtc/tbtc (9.4 days, RV/8 = 0.0004) and reg4; read the pct columns in `comparison_long`/`regime_table.csv` next to them. For P3/P4 a 7 d block in a 9-21 day window is 2-3 blocks; in a 13.6 d window (reg4) it is degenerate.
7. **crvUSD/USD**: z0 for the btc_usd driver includes the crvUSD/USD offset (the pool numeraire is crvUSD, the price series USD), constant over a window start; the wrapper series carries the crvUSD quote noise the brief describes (30% zero 12 s returns).
8. **Definitions that differ between the two sides**: turnover (chain: sum volume/pool value before each swap; simulator: notional/V_end), fee income (simulator proxy only), price_scale moves (chain: swaps only; the simulator counts kept moves after trades and hourly calls; `n_moves_blocks` also in csv), M2 normalisation (above), `donations` only on the chain side and in the `|don` arm.
9. **W-roll** uses the regime parameter set in force at the window start for May26 pools, although 90 d and to-end windows cross regimes; fee = realized flat fee of the window; no P2..P5. Windows ending after the market end are not run for the 30 d / 90 d horizons.
10. The on-chain tables rest on the earlier integer replay (onchain/README caveats 1-12 apply); state times are block timestamps; the first and last day partial.
11. Legacy pools serve two LT generations on one pool address; flows are not split.
12. The A=5/A=9 P4 profiles are noisy (net move changes with sign flips); the P3/P4 tables show means and sds of (arm - P0) over 16 seeds only.
13. The legacy chain curves start with an immediate rise of about 1.5 log % in M1/M2 on the first day (first hours of a pool seeded with 2,970 LP shares and a few BTC-thousandths; see `onchain_daily_series.parquet`), which the simulator (balanced start, steady flow) does not have; it is part of every legacy chain-minus-simulator total.\n14. Chain `lnM5_best` uses the rule that is best on the chain path's price series; the simulator P1/P2/P5 paths each use their own best rule.
"""

body = H
body += sec("Definitions", DEF)
body += sec("Stage 0: is minisim's A the on-chain A?", A.replace("{A}", m("A_convention")).replace("{ALT}", m("A_convention_alternatives")))
body += sec("Windows", "`tables/windows.csv` (roll windows in the csv):", m("windows"),
            "Window-start state (ln(P/price_scale) at the start of every window, both prices; `tables/onchain_window_start_state.csv`). The real May26 pools were not balanced at the regime starts:", m("regime_start_imbalance"))
body += "\n## W-life: on chain against simulator (A curve, realized fee, no donations)\n\nColumns: chain/P0 in pct and units of RV/8; P1 mean, min, p10, p50, p90, max over 64 seeds; P0_below = seeds below P0; P0_minus_P1; P1_sd; P2 mean/sd (plain shuffle); P0_minus_P2; chain_minus_P0 (units); P5 (time reversal). Rows with ps R1..R4 are the four parameter sets run over the whole May26 life.\n"
for mm, nm in [("M1", "M1 virtual price growth"), ("M2", "M2 xcp_profit growth"), ("M3", "M3 value per share against sqrt(p)"), ("M4", "M4 against HODL"), ("M5", "M5 against the best rebalancing rule")]:
    for drv, lab in [("wrapper", "wrapper/crvUSD"), ("btc_usd", "btc_usd")]:
        body += f"\n### {nm}, driving price {lab}\n\n" + m(f"life_{mm}_{drv}") + "\n"
body += sec("W-life: all ten M5 rules (units; chain and simulator P0)", "wrapper:", m("life_M5rules_wrapper"), "btc_usd:", m("life_M5rules_btc_usd"))
body += sec("W-life: flows, turnover, fee income, donations, moves, references",
            "Chain: donations (log growth), fee income, turnover, swap count, price_scale moves (swaps), sum |log| of moves, time-average |ln(P/price_scale)|. Simulator P0: turnover, fee income proxy, trades, moves, mean |ln(p/s)|. Row 5 of the brief (chain minus simulator for turnover and fee income) is `chain_turnover - sim_turnover` and `chain_fee_income - sim_fee_proxy` in these columns (and in `comparison_long`).\n\nwrapper:", m("life_flows_wrapper"), "btc_usd:", m("life_flows_btc_usd"),
            "Reference estimates (units of RV/8): kappa (c = 1) chain/sim, c-weighted kappa chain/sim, gross M2 and M1 beside them:", "wrapper:", m("life_refs_wrapper"), "btc_usd:", m("life_refs_btc_usd"))
body += sec("W-life: constant-product reference (c = 1, same realized fee)", "wrapper:", m("life_cp_wrapper"), "btc_usd:", m("life_cp_btc_usd"))
body += sec("W-life: P3 and P4 block-length profiles (mean over 16 seeds of arm minus P0, units; A, realized fee; ps L or R3)", "M3, wrapper:", m("blocks_lnM3_wrapper"), "M4, wrapper:", m("blocks_lnM4_wrapper"), "M3, btc_usd:", m("blocks_lnM3_btc_usd"), "M4, btc_usd:", m("blocks_lnM4_btc_usd"),
            "Seed sd of (arm - P0), M3 wrapper:", m("blocks_sd_lnM3_wrapper"), "All measures, parameter sets, L = 5 m/1 h/1 d/7 d: `tables/sim_block_profiles.csv.gz`.")
body += sec("W-life: donation arm (boost_rate = realized donation rate; separate from the base rows)", "Excess = (with donations) - (without), same path, units; legacy rate about 3.5 %/yr, May26 0.7 %/yr over the life (`windows.csv`). In the May26 rows the P0 excess is large and of either sign while the P1 mean excess is small: the P0 path is sensitive to the extra boost.", m("donation_arm_life"))
body += sec("W-life: fee-grid sensitivity (units; A curve, wrapper; ps L for legacy, R3 for May26)", "P0:", m("fee_grid_life_P0_wrapper"), "P1 mean:", m("fee_grid_life_P1mean_wrapper"), "btc_usd P0:", m("fee_grid_life_P0_btc"), "btc_usd P1 mean:", m("fee_grid_life_P1mean_btc"),
            "Complete grid with P1 spread, P2, chain for every window and parameter set: `tables/fee_grid_sensitivity.csv`.")
body += sec("Swap facts of W-life (chain; no label is attached)", "Turnover and fee income by facts attached to each swap; shares are of the pool's window total. Other facts, buyer addresses (top 5 and rest) and size bands for every window: `tables/onchain_swap_facts.csv`.", m("swap_facts_life"))
body += sec("Daily chain-minus-simulator contributions (W-life, cumulative M, daily points, simulator P0 interpolated to the same times; ps L or R3)", "Totals (full list with all parameter sets: `daily_diff_totals.csv`):", m("daily_diff_totals"),
            "Five largest days of |chain increment - simulator increment| for M3 (`rv_inc` = RV of the day, `x_inc` = log price move of the day; ten days per case with M1, M2 in `daily_diff_top_days.csv`):", m("daily_diff_top5_M3"))
body += sec("W-regime: May26 pools (A curve, realized fee, parameter set of the regime; units of RV/8)", "Real pools were not balanced at the regime starts (see z0 above); the simulated pool starts balanced. wrapper:", m("regime_regime_wrapper"), "btc_usd:", m("regime_regime_btc_usd"),
            "Legacy pools cut at the same four dates (legacy parameters, realized fee ~100 bp), wrapper:", m("regime_legacy_cut_wrapper"), "btc_usd:", m("regime_legacy_cut_btc_usd"),
            "Full rows (pct, P1 deciles, P2, chain minus P0): `tables/regime_table.csv`; all configurations and arms: `comparison_long.parquet`.")
body += sec("W-roll: LP against HODL (M4) and against the best rebalancing rule (M5), chain against simulator", "VR_hold = (net log move)^2 / RV of the window. A curve, realized fee; `M4_cp_*` = constant-product reference. Rows: every first-of-month start and horizon 30 d, 90 d, to end. wrapper:", m("roll_wrapper"), "btc_usd (same columns): `tables/md/roll_btc_usd.md`, csv `tables/roll_compact_btc_usd.csv`; all measures M1, M3, M4, M5 `tables/roll_table.csv`.")
body += TAIL
open(f"{R}/README.md", "w").write(body)
print(len(body))
