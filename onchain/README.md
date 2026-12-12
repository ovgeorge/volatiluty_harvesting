# On-chain side of the YB BTC pool study: six Curve pools, events, swaps, daily panel

## How to read this document

**What it is.** The on-chain side of the study: tables of the six Yield Basis BTC/crvUSD pools on Ethereum (one row per state-changing block, per swap, per liquidity operation, per donation, and per UTC day), decoded from Ethereum logs and checked against raw contract storage, with the reconciliations that show how far they can be trusted. It was built on 10 December 2026 and its data run to 7 December 2026 06:46:47 UTC, about two days past the 5 December 2026 08:48 UTC at which README.md's windows end (that is where the price series ends). It is the source of the on-chain figures in README.md sections 3.1 to 3.3 and 3.5, and of the state check in section 6 (20,351 decoded states against raw storage, no mismatch).

**Units.** Amounts are in crvUSD or in tokens as stated in section 4. Growth columns are plain fractions (0.01 is 1 point in README.md's wording). Fees are in basis points (bp, 0.01%) unless a column says fraction. Values per share are in crvUSD at the pool own price scale, not at the outside market price.

| Shorthand here | README.md's words |
|---|---|
| v21, legacy | the legacy pools: Twocrypto v2.1, created 24 Sep 2025, A = 9 |
| v3, May26 | the May 2026 pools: Twocrypto v3, deployed 21 May and funded 25 May 2026, A = 5 |
| wbtc, cbbtc, tbtc | the pool whose BTC wrapper is WBTC, cbBTC or tBTC |
| `price_scale` | the price scale: the price around which the pool is concentrated; a move of it is a re-peg |
| `price_oracle`, `last_prices` | the pool own moving average of its trade prices, and its marginal price after the last swap |
| `virtual_price` | virtual price: pool value per share measured at the price scale |
| `xcp_profit` | the fee counter: the pool on-chain count of fee income, which never goes down |
| `A_stored` | the stored amplification, 10,000 times the stableswap A of README.md |
| `reserved_profit_fraction`, profit share | the share of accumulated profit a re-peg must leave in the pool |
| `adjustment_step` | the largest single re-peg step |
| donation shares | LP shares the pool mints to itself for a donation and releases over seven days |
| `lp_supply` | all LP shares, including the donation shares |
| LT, LevAMM | the Yield Basis leverage contracts that add liquidity to and donate into these pools; outside the scope of README.md |
| policy | a contract the May 2026 pools consult (a fee and price-scale hook); from 21 Nov 2026 it sets the fee of each trade |

README.md counts as fees the growth of `xcp_profit`, which includes a small amount from liquidity operations; its swap fees alone are the swap-fee part (18.46 of 19.06 points for the legacy WBTC pool). The tables here keep the two apart: fee income below is swap fees only.

Built 2026-12-10 for the comparison of an arbitrage-only AMM simulator with the real record. Every flow below is stated per pool and can be normalised by pool value or LP supply (the replay does not reproduce LP deposits and withdrawals). Data head: block 26,576,636 (2026-12-07 06:46:47 UTC). No threshold, gate or verdict is used anywhere; sections on reconciliation give numbers and distributions and name the largest cases.

Pools: `wbtc_v21`, `cbbtc_v21`, `tbtc_v21` (legacy Twocrypto v2.1.0d, created 2025-09-24) and `wbtc_v3`, `cbbtc_v3`, `tbtc_v3` (May 2026, Twocrypto v3.0.0, deployed 2026-05-21, funded 2026-05-25). Identity, parameters and their histories: `pools.md` / `pools.json`.

## 1. Files

| file | content |
|---|---|
| `pools.md`, `pools.json` | addresses, lifetimes, code, every parameter with change history, policies, realised fees |
| `<pool>_events.parquet` | one row per state-changing block (65 columns) |
| `<pool>_swaps.parquet` | one row per TokenExchange (every swap), with transaction facts |
| `<pool>_liquidity.parquet` | AddLiquidity / RemoveLiquidity / RemoveLiquidityOne / RemoveLiquidityImbalance, without the donation mints |
| `<pool>_donations.parquet` | one row per Donation event with the LP shares minted for it |
| `<pool>_admin_claims.parquet` | transitions of `last_admin_fee_claim_timestamp` (legacy) with the profit marker; empty for the May26 pools |
| `<pool>_daily.parquet`, `daily_all.csv` | one row per UTC day (64 columns) |
| `swap_tx_facts_summary.csv`, `swap_top_buyers_by_volume.csv` | counts of the transaction facts attached to swaps (section 6) |
| `reconciliation/` | all tables of section 7 |
| `scripts/` | `run_all.sh` runs everything: 02a tx facts, 02 pool tables, 03 chain read (idempotent), 04 daily, 05 pools doc, 06 reconcile, 07 this README |
| `work/` | intermediate files (per-operation light tables with replayed pre/post state, tx facts) |

## 2. Sources

Primary data, read from a separate data store that is not part of this repository (paths below are relative to its root; nothing else was used to build the tables, except the earlier decode noted below):
- `ethereum/mainnet/pool_states/yb_btc_pools_data_acquisition_20261207/raw_storage_slots_yieldbasis_<pool>_*.parquet`: raw `eth_getStorageAt` slots (30 legacy, 35 May26) at 20,351 event blocks 26,395,134-26,576,636 plus anchors every 50,000 blocks; used as the check of every event-state row (section 7a).
- Pool logs, whole life (all topics): the union of six stored log sources (`logs/yb_six_pools_through_20260930` [267 files, not registered in the manifest], the repeg ledger, the stage-3 v3 logs, the gap-fill batch, the May26 all-logs batch, the panel logs), union built by `btc-pools-data-acquisition-20261207/derived/f1/pool_logs_union_all_topics.parquet` (642,391 logs; all 51 pairwise overlaps agree exactly per that job's tables) and the independent re-fetch `pool_logs/yb_btc_pools_data_acquisition_20261207/six_btc_pools_all_logs_independent_refetch_26395134_26576636.json.gz` (used here as a second check, 7d).
- **Earlier decode (derived, not primary)**: `states_<pool>.parquet`, `operations_<pool>.parquet` of `btc-pools-data-acquisition-20261207/derived/f1/` in an earlier analysis outside this repository: the integer replay (exact port of the contract arithmetic) of those logs, giving the full storage vector after every event (30-field panel vector; May26 extras as JSON). Each emitted output, fee and supply equals the replayed value for every operation; the end-of-block state equals raw storage at every raw row (section 7a: 20,351 rows, 0 mismatches). All values in the event table and all pre/post-operation values in the swap, liquidity and donation tables come from it. Pre/post states of operations inside a block are replay values (the chain only has block-end storage).
- Transactions and receipt logs of all 112,589 swap transactions: `transactions/` and `receipts/yb_pools_full_life_swap_txs_20261207`, `yb_v3_pools_population_stage3_20261207` (for tx sender/receiver/selector and facts).
- Block times: states and logs; creation times from `headers/normalized/blocks.parquet`.
- Policy and static pool reads (the only chain reads of this project, 3 files, section 8): `rpc_snapshots/minisim_gain_attribution_20261210/` and `logs/minisim_gain_attribution_20261210/`.
- Policy source: `blockscout/verified_contracts/0x8c8cd702....json` (YBOraclizedPolicy). Parameter deployment values: `policy_regimes.csv` of the marks-and-policy ledger of that earlier analysis (derived from stored eth_call anchors).
- API cross-check: `yieldbasis/api_responses/{swaps_cryptopool,volume,markets_snapshots_all}` (fetched 29 Nov 2026).

## 3. Slot layout used (raw storage)

Legacy (30 slots; `slot == panel vector index`): 0 MATH address, 1 VIEW address, 2 price_scale, 3 price_oracle (cached), 4 last_prices, 5 last_timestamp, 6 initial_A_gamma, 7 initial_A_gamma_time, 8 future_A_gamma, 9 future_A_gamma_time, 10 donation_shares, 11 donation_shares_max_ratio, 12 donation_duration, 13 last_donation_release_ts, 14 donation_protection_expiry_ts, 15 donation_protection_period, 16 donation_protection_lp_threshold, 17-18 balances[0..1], 19 D, 20 xcp_profit, 21 xcp_profit_a, 22 virtual_price, 23 packed_rebalancing_params, 24 packed_fee_params, 25 admin_fee, 26 last_admin_fee_claim_timestamp, 27-28 (zero, unused here), 29 totalSupply. A_gamma = A << 128 | gamma. packed_fee_params = mid_fee << 128 | out_fee << 64 | fee_gamma (fees /1e10, fee_gamma /1e18). packed_rebalancing_params = allowed_extra_profit << 128 | adjustment_step << 64 | ma_time (legacy) or adjustment_step_min << 128 | adjustment_step_max << 64 | ma_time (May26).

May26 (35 slots, from the vendored port `replacement_vendor/cryptopool.py`): 0 POLICY, 1 price_scale, 2 price_oracle, 3 last_prices, 4 last_timestamp, 5 initial_A_gamma, 6 initial_A_gamma_time, 7 future_A_gamma, 8 future_A_gamma_time, 9 donation_shares, 10 donation_shares_max_ratio, 11 donation_duration, 12 last_donation_release_ts, 13 donation_protection_expiry_ts, 14 donation_protection_period, 15 donation_protection_lp_threshold, 16 donation_protection_extension_remainder, 17-18 balances, 19-20 admin_balances, 21 D, 22 xcp_profit, 23 lp_xcp_profit, 24 virtual_price, 25 packed_rebalancing_params, 26 packed_fee_params, 27 reserved_profit_fraction, 28 admin_fee, 29 last_admin_fee_claim_timestamp, 30-31 balanceOf/allowance maps, 32 totalSupply, 33 lp_allowlist map, 34 deploy_eoa.
Both layouts were compared slot by slot with the event-state table in section 7a.

## 4. Definitions

Units: crvUSD amounts /1e18; asset amounts /10^8 (WBTC, cbBTC) or /10^18 (tBTC); prices (price_scale, price_oracle, last_prices) are crvUSD per one asset unit; D, virtual_price, xcp_profit, LP amounts /1e18. Fee precision 1e10 = 100%.

Formulas:
- xcp = D * 1e18 / 2 / sqrt(1e18 * price_scale); virtual_price = 1e18 * xcp / totalSupply (integer arithmetic of the contract).
- pool value (crvUSD) at price_scale = bal_crvusd + bal_asset * price_scale; at price_oracle the same with the stored oracle. These are inventory marks; the external market price is not used (the study marks that separately, see `runs/README.md`).
- value per LP share = pool value / lp_supply (lp_supply includes donation shares; `value_per_nondonation_share_*` divides by lp_supply - donation_shares).
- swap volume (crvUSD) = crvUSD leg of the swap, gross of the fee (sold amount if crvUSD is sold; bought amount + fee if crvUSD is bought). The Yield Basis API instead reports the net amount for the second case (section 7c).
- fee income (crvUSD) = emitted TokenExchange.fee (in the bought coin) converted at price_scale before the swap if the bought coin is the asset, else as is. Fee rate of one swap = fee/(tokens_bought + fee). These are swap fees only; liquidity-operation fees are inside `xcp_profit` but not in fee income.
- donation value (crvUSD) = crvUSD amount + asset amount * price_scale before the donation. Shares minted for it come from the supply increase of the paired AddLiquidity (same transaction, `receiver = 0x0`).
- price_scale move: an operation with price_scale after != before (any operation kind; swaps are the large majority). `sum_abs_log_move_price_scale` = sum over operations of |ln(after/before)| in the UTC day; `net_log_move_price_scale` = ln(close/previous close).
- Daily state = state at the last event block of the UTC day (`state_block`); days without event blocks carry the previous state forward (`state_carried` true, flows 0). The first and last day are partial (`partial_day`; the data end at 2026-12-07 06:46:47 UTC).
- `pool_value_twa_scale`, `pool_value_twa_oracle`, `lp_supply_twa`: time-weighted average over the part of the day inside the data, each state valid from its block time until the next event block (the balances and marks only change at events, except the cached oracle which is held at its stored value).
- Normalised flows: `turnover` = volume / pool_value_twa_scale; `fee_income_over_pool_value` = fee income / pool_value_twa_scale; `donations_over_pool_value` = donations / pool_value_twa_scale. The `*_eod_value` versions divide by the end-of-day pool value instead. `fee_income_per_lp_share_crvusd` = fee income / lp_supply_twa.
- Growth columns: `virtual_price_growth`, `xcp_profit_growth` = close / previous close - 1; `value_per_lp_share_change_at_price_scale`.
- `ma_time_stored` is the e-fold time constant; the on-chain `ma_time()` getter returns the half-life = ma_time_stored * ln 2 (601 s legacy, 600 s May26).
- Fee actually charged: the emitted fee of each swap (column `fee_rate`). The pool-native formula value (`fee_native_formula_bp`) is the fee the pool charges without a policy; the May26 pools with a policy contract after 2026-11-21 (block 26,465,258, YBOraclizedPolicy) charge what the policy returns, which is not recomputed here (the policy's fee rule is not ported in the replay: 7,633 May26 operations are replayed in `observed_fee` mode, fee taken from the event).

## 5. Table schemas

### `<pool>_events.parquet` (65 columns)

| column | meaning |
|---|---|
| `pool` | pool label (`wbtc_v21`, ..., `tbtc_v3`) |
| `block` | block number of the state-changing block; the row is the pool state at the end of that block |
| `timestamp` | block timestamp (unix seconds) |
| `time` | same, UTC datetime |
| `bal_crvusd` | balances[0] / 1e18 (crvUSD) |
| `bal_asset` | balances[1] / 10^dec (WBTC/cbBTC 8, tBTC 18) |
| `bal_crvusd_raw` | exact integer balances[0] (string) |
| `bal_asset_raw` | exact integer balances[1] (string) |
| `lp_supply` | totalSupply / 1e18; includes donation shares (LP shares the pool holds for donations) |
| `D` | stored invariant D / 1e18 |
| `virtual_price` | stored virtual_price / 1e18 = 1e18 * xcp / totalSupply, xcp = D / (2 sqrt(price_scale)) |
| `xcp_profit` | stored xcp_profit / 1e18 (starts at 1; cumulative, grows by the virtual-price increments at each price update, see (b)) |
| `xcp_profit_a` | legacy only: xcp_profit at the last admin-fee claim / 1e18 (storage slot 21) |
| `lp_xcp_profit` | May26 only: stored lp_xcp_profit (the profit floor re-pegs must respect) / 1e18 |
| `price_scale` | price_scale / 1e18 = crvUSD per 1 unit of the BTC asset (internal re-peg price) |
| `price_oracle` | stored cached price_oracle / 1e18 (EMA of last_prices as of `last_timestamp`; not projected to the block time) |
| `last_prices` | last_prices / 1e18 = marginal price after the last swap |
| `last_timestamp` | unix time of the last oracle/price update stored in the pool |
| `lp_supply_raw` | exact integer |
| `D_raw` | exact integer |
| `virtual_price_raw` | exact integer |
| `xcp_profit_raw` | exact integer |
| `price_scale_raw` | exact integer |
| `price_oracle_raw` | exact integer |
| `last_prices_raw` | exact integer |
| `A_stored` | A() at the block time (ramp-interpolated; the number the contract calls A; stableswap A = A_stored/1e4) |
| `A_ramp_future` | future_A of the ramp storage (equals A_stored when no ramp) |
| `gamma_stored` | future gamma (low 128 bits of future_A_gamma); unused by the math |
| `fee_mid_bp` | mid_fee in bp (mid_fee/1e6; 1e10 = 100%) |
| `fee_out_bp` | out_fee in bp |
| `fee_gamma` | fee_gamma / 1e18 |
| `fee_native_formula_bp` | pool-native dynamic fee at the stored balances in bp: f = (mid*b + out*(1-b)), b = fee_gamma*K/(fee_gamma*K + 1 - K), K = 4 xp0 xp1/(xp0+xp1)^2, same integer arithmetic as the contract. For the May26 pools under the bank policy (from block 26,465,258) this is NOT the fee charged; use fee_last_swap_in_block_bp and the swap table |
| `allowed_extra_profit_or_step_min` | legacy: allowed_extra_profit /1e18; May26: adjustment_step_min /1e18 (first field of packed_rebalancing_params) |
| `adjustment_step_or_step_max` | legacy: adjustment_step /1e18; May26: adjustment_step_max /1e18 (second field) |
| `ma_time_stored` | third field of packed_rebalancing_params, seconds, e-fold constant of the price oracle: alpha = exp(-dt/ma_time_stored); half-life = ma_time_stored * ln 2 |
| `donation_shares` | donation_shares / 1e18: LP shares minted to the pool for donations and not yet released/burned (part of lp_supply) |
| `donation_shares_max_ratio` | cap on donation shares relative to supply |
| `donation_duration_s` | release period of donation shares, seconds |
| `last_donation_release_ts` | unix time the donation release clock was last set |
| `donation_protection_expiry_ts` | unix time until which release is throttled after a protection trigger |
| `donation_protection_period_s` | protection period, seconds |
| `donation_protection_lp_threshold` | protection threshold (fraction of supply) |
| `donation_unlocked_shares` | shares releasable at the block time: min(ds, ds*(t-last_release)/duration) * (1 - min((expiry-t)/period, 1)); same formula as the replay `unlocked` |
| `donation_unlocked_shares_no_protection` | same without the protection factor |
| `admin_fee` | admin_fee / 1e10 (0 in all pools from the first stored state; the May26 pools had 0.5 between deployment and initialisation) |
| `last_admin_fee_claim_timestamp` | unix time of the last claim_admin_fees call (0 = none; May26 pools never) |
| `reserved_profit_fraction` | May26 only: reserved_profit_fraction / 1e10 |
| `donation_protection_extension_remainder` | May26 only, /1e18 |
| `policy_address` | May26 only: policy contract in storage slot 0 (None = no policy) |
| `periphery_slot0` | legacy only: storage slot 0 as integer (MATH contract address) |
| `periphery_slot1` | legacy only: storage slot 1 as integer (VIEW contract address) |
| `supply_ex_donation_shares` | lp_supply - donation_shares |
| `pool_value_crvusd_at_price_scale` | bal_crvusd + bal_asset * price_scale |
| `pool_value_crvusd_at_price_oracle` | bal_crvusd + bal_asset * price_oracle |
| `asset_share_of_value_at_price_scale` | bal_asset*price_scale / pool_value_crvusd_at_price_scale |
| `value_per_lp_share_at_price_scale` | pool_value_crvusd_at_price_scale / lp_supply (NaN while supply is 0) |
| `value_per_lp_share_at_price_oracle` | pool_value_crvusd_at_price_oracle / lp_supply |
| `value_per_nondonation_share_at_price_scale` | pool_value_crvusd_at_price_scale / supply_ex_donation_shares |
| `n_swaps` | number of TokenExchange events in the block (this pool) |
| `n_add_liquidity` | AddLiquidity events (including the donation mints) |
| `n_remove_liquidity` | RemoveLiquidity, RemoveLiquidityOne, RemoveLiquidityImbalance events |
| `n_donation_events` | Donation events |
| `n_param_events` | parameter / policy events in the block |
| `fee_last_swap_in_block_bp` | fee/(bought+fee) of the last swap in the block, bp (NaN if none) |
| `state_source` | `native_panel_autonomous` / `native`: end-of-block state from the integer replay of the pool logs (each emitted output, fee and supply equals the event); `block_end_equals_raw_storage`: replay state compared with eth_getStorageAt at that block and equal (blocks >= 26,395,134) |

Combined rows (`a/b`, `x_before/after`) stand for each of the columns they name. Columns not individually listed above: none.

### `<pool>_swaps.parquet` (56 columns)

| column | meaning |
|---|---|
| `pool` | pool label |
| `block` | block |
| `time` | UTC |
| `timestamp` | unix s |
| `tx_hash` | transaction hash |
| `tx_index_in_block` | transaction index in the block |
| `log_index` | log index of the TokenExchange event |
| `buyer` | indexed `buyer` of TokenExchange (msg.sender of the pool call) |
| `sold_id/bought_id` | 0 = crvUSD, 1 = BTC asset |
| `sold_coin/bought_coin` | symbols |
| `tokens_sold_raw/tokens_bought_raw/fee_raw` | exact integers as emitted (strings); fee is in units of the bought coin, tokens_bought is net of the fee |
| `tokens_sold/tokens_bought/fee` | token units (crvUSD /1e18, asset /10^dec) |
| `fee_rate` | fee/(tokens_bought+fee), the fee fraction of the gross output; fee source = the emitted TokenExchange.fee (not recomputed) |
| `price_scale_after_emitted` | price_scale after the swap as emitted in the event, /1e18 |
| `price_scale_before` | price_scale before the swap (replay state of the previous operation; = end-of-block state of the previous operation), /1e18 |
| `price_scale_after_replay` | replay price_scale after (equals the emitted one in every row) |
| `last_prices_before/after` | marginal price (crvUSD per asset) before/after the swap from the replay state |
| `price_oracle_before/after` | stored EMA oracle before/after |
| `volume_crvusd` | crvUSD leg gross of the fee: tokens_sold if crvUSD is sold; tokens_bought + fee if crvUSD is bought |
| `fee_crvusd` | fee in crvUSD: fee if crvUSD was bought, else fee * price_scale_before |
| `pool_value_before_crvusd` | pool value before the swap at price_scale_before |
| `lp_supply_before` | LP supply before |
| `virtual_price_before/after` | virtual price before/after the swap (after any re-peg done by the swap) |
| `xcp_profit_before/after` | xcp_profit before/after |
| `donation_shares_before/after` | donation shares before/after (the swap can burn donation shares) |
| `price_scale_moved` | price_scale after != before |
| `log_move_price_scale` | ln(price_scale_after/price_scale_before) |
| `replay_mode` | how the operation was replayed: native* = engine computed output/fee/re-peg and they equal the event; observed_fee = May26 bank-policy fee taken from the event |
| `tx_from, tx_to, input_selector` | sender, receiver and 4-byte selector of the transaction (stored transactions) |
| `n_receipt_logs` | logs in the receipt |
| `n_swaps_six_pools` | TokenExchange logs of the six pools in the transaction |
| `n_swap_events_other_venues` | logs in the receipt with a named swap-event topic0 emitted by any address except the six pools (Uniswap v2/v3/v4, Curve stable/crypto/ng/underlying, Balancer v2 signatures; CoW Trade excluded) |
| `n_other_swap_emitters` | distinct emitting addresses of those logs |
| `other_swap_kinds` | signature names seen |
| `n_cow_trade_events` | CoW GPv2 Trade logs in the transaction |
| `n_receipt_logs_from_yb_lt / _levamm` | logs emitted by any of the nine Yield Basis LT / LevAMM contracts |
| `buyer_is_yb_levamm / buyer_is_yb_lt` | buyer is a Yield Basis LevAMM / LT address (all generations) |
| `buyer_is_tx_from / buyer_is_tx_to` | buyer equals tx sender / tx receiver |
| `tx_to_is_yb_levamm / tx_to_is_yb_lt` | tx receiver is a LevAMM / LT address |

Combined rows (`a/b`, `x_before/after`) stand for each of the columns they name.

### `<pool>_liquidity.parquet`
`pool, block, time, timestamp, tx_hash, log_index, kind` (AddLiquidity, RemoveLiquidity, RemoveLiquidityOne, RemoveLiquidityImbalance), `provider` (indexed), `provider_is_yb_lt`, `receiver` (AddLiquidity only), `coin_index` (RemoveLiquidityOne), `fee_emitted_raw` (emitted `fee` or `approx_fee`, exact integer as emitted, unit as in the contract event), `amount_crvusd_raw`, `amount_asset_raw` (exact), `amount_crvusd`, `amount_asset` (signed: positive deposits, negative withdrawals), `price_scale_before`, `value_crvusd` (signed, amounts at price_scale_before), `lp_shares_delta` (signed supply change /1e18 from the replay), `lp_supply_before`, `pool_value_before_crvusd`, `virtual_price_before/after`, `donation_shares_before/after`, `lp_tokens_burned_emitted` (RemoveLiquidityOne / Imbalance), `replay_mode`. The AddLiquidity events that only mint donation shares (same transaction as a Donation, receiver 0x0) are in the donation table, not here.

### `<pool>_donations.parquet`
`pool, block, time, timestamp, tx_hash, log_index, donor` (indexed donor), `donor_is_yb_lt`, `amount_crvusd(_raw)`, `amount_asset(_raw)`, `price_scale_before`, `value_crvusd`, `pool_value_before_crvusd`, `lp_supply_before/after`, `paired_add_liquidity_log_index`, `shares_minted` (supply increase of the paired AddLiquidity, /1e18), `donation_shares_delta`, `donation_shares_after`, `add_liquidity_fee_emitted_raw`, `virtual_price_before/after`.

### `<pool>_admin_claims.parquet`
`pool, block, time, timestamp, prev_claim_ts, last_admin_fee_claim_timestamp, admin_fee, xcp_profit, xcp_profit_a, xcp_profit_a_prev, lp_supply, virtual_price`: one row per change of `last_admin_fee_claim_timestamp` in the state series. No `ClaimAdminFee` event was ever emitted by these pools and `admin_fee` is 0 throughout the stored series, so these claims distribute nothing; they only move `xcp_profit_a` to `xcp_profit`. LP mints (Transfer from 0x0) to the fee receiver `0xa2bcd1a4...ce00` in the stored logs: none in any pool. The May26 pools never claimed (`last_admin_fee_claim_timestamp` = 0). The 0.5 admin fee that the May26 pools had between deployment (2026-05-21) and initialisation (2026-05-25) predates the state series.

### `<pool>_daily.parquet`, `daily_all.csv` (64 columns)

| column(s) | meaning |
|---|---|
| `pool/wrapper/version/date` | identification; `date` is the UTC day |
| `partial_day` | first or last day of the series (the data end 2026-12-07 06:46:47 UTC) |
| `state_block / state_timestamp` | block (and time) of the state used for the closing columns |
| `state_carried` | no event block that day: closing columns repeat the previous day |
| `n_event_blocks` | state-changing blocks of the day |
| `virtual_price, xcp_profit, xcp_profit_a, lp_xcp_profit, price_scale, price_oracle, last_prices, bal_crvusd, bal_asset, lp_supply, donation_shares, D` | closing values (state at the last event block of the day) as in the events table |
| `pool_value_crvusd_at_price_scale/oracle, value_per_lp_share_*, value_per_nondonation_share_at_price_scale, fee_native_formula_bp, asset_share_of_value_at_price_scale` | closing values as in the events table |
| `*_prev_close` | previous day closing value (NaN on the first day) |
| `pool_value_twa_scale, pool_value_twa_oracle, lp_supply_twa` | time-weighted day averages (section 4) |
| `swap_count, volume_crvusd, fee_income_crvusd` | sums over the swaps of the day (definitions in section 4) |
| `volume_crvusd_buying_asset / _selling_asset, swap_count_buying_asset` | split by direction (buying asset = crvUSD sold) |
| `swap_count_zero_fee` | swaps whose emitted fee is 0 (dust amounts) |
| `fee_rate_volume_weighted` | fee_income / volume |
| `donation_count, donations_crvusd, donation_shares_minted` | sums over Donation events |
| `lp_deposits_crvusd, lp_withdrawals_crvusd, liquidity_event_count` | value of AddLiquidity (excluding donation mints) and of the withdrawals (positive number) at price_scale before each operation, and their count |
| `n_price_scale_moves, n_price_scale_moves_in_swaps, sum_abs_log_move_price_scale, net_log_move_price_scale` | operations of the day that changed price_scale (all kinds / swaps only), sum of |ln| moves, ln(close/previous close) |
| `turnover, fee_income_over_pool_value, donations_over_pool_value` | normalised flows over pool_value_twa_scale |
| `turnover_eod_value, fee_income_over_pool_value_eod_value, donations_over_pool_value_eod_value` | same over the closing pool value |
| `fee_income_per_lp_share_crvusd` | fee income / lp_supply_twa |
| `virtual_price_growth, xcp_profit_growth, value_per_lp_share_change_at_price_scale` | close / previous close - 1 |

All 64 columns of the daily table are covered by the rows above.

## 6. Facts attached to swaps (no classification)

The swap table carries transaction facts from the stored transactions and receipts. They are facts, not labels: no swap is called arbitrage or otherwise. Counts per pool:

| pool | swaps | volume_crvusd | distinct_buyers | swaps_tx_has_other_venue_swap_event | volume_share_tx_has_other_venue_swap_event | swaps_tx_has_cow_trade | swaps_tx_has_yb_lt_or_levamm_log | swaps_buyer_is_yb_levamm_or_lt | swaps_tx_to_is_yb_levamm_or_lt | swaps_buyer_is_tx_from | swaps_buyer_is_tx_to | swaps_more_than_one_pool_swap_in_tx | swaps_zero_fee |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 32,888 | 9.530e+08 | 384 | 23,982 | 0.6841 | 826 | 2,420 | 0 | 0 | 47 | 18,017 | 8,637 | 42 |
| cbbtc_v21 | 40,063 | 1.580e+09 | 374 | 29,799 | 0.6065 | 588 | 3,705 | 0 | 0 | 41 | 25,338 | 12,674 | 16 |
| tbtc_v21 | 40,012 | 8.058e+08 | 441 | 32,139 | 0.7065 | 462 | 3,675 | 0 | 0 | 89 | 25,903 | 12,752 | 0 |
| wbtc_v3 | 8,656 | 2.363e+08 | 178 | 3,895 | 0.4769 | 58 | 252 | 0 | 0 | 218 | 6,196 | 2,938 | 1,589 |
| cbbtc_v3 | 10,205 | 3.912e+08 | 189 | 4,167 | 0.4088 | 101 | 122 | 0 | 0 | 46 | 7,445 | 2,702 | 1,109 |
| tbtc_v3 | 8,427 | 1.317e+08 | 239 | 4,386 | 0.5538 | 44 | 122 | 0 | 0 | 115 | 6,484 | 2,243 | 1,684 |

Swap size (crvUSD): wbtc_v21 median 10,271.42, p99 248,729, max 4,488,555; cbbtc_v21 median 13,388.75, p99 379,974, max 8,931,242; tbtc_v21 median 7,887.58, p99 166,927, max 2,050,868; wbtc_v3 median 12,911.75, p99 209,916, max 1,635,028; cbbtc_v3 median 20,529.89, p99 270,200, max 1,210,688; tbtc_v3 median 8,118.31, p99 113,762, max 655,536.

No swap has a LevAMM or LT as `buyer`: the Yield Basis contracts act on these pools through liquidity operations and donations (`provider`/`donor`), not through `exchange`. The named swap-event signatures are Uniswap v2/v3/v4, Curve (stableswap, crypto, ng, underlying) and Balancer v2; other venues are not detected. Receipts exist only for swap transactions, so the liquidity and donation tables have no transaction facts. Top buyers by volume (named, first five per pool, full table in `swap_top_buyers_by_volume.csv`):

| pool | buyer | swaps | volume_crvusd | share_of_pool_volume |
|---|---|---|---|---|
| wbtc_v21 | 0xec6fc9be2d5e505b40a2df8b0622cd25333823db | 7,380 | 2.513e+08 | 0.2637 |
| wbtc_v21 | 0x63242a4ea82847b20e506b63b0e2e2eff0cc6cb0 | 4,448 | 1.795e+08 | 0.1884 |
| wbtc_v21 | 0xca673f743230b80e95795aaac239c99a7fcc18b3 | 1,210 | 9.466e+07 | 0.0993 |
| cbbtc_v21 | 0xec6fc9be2d5e505b40a2df8b0622cd25333823db | 9,009 | 5.551e+08 | 0.3512 |
| cbbtc_v21 | 0x63242a4ea82847b20e506b63b0e2e2eff0cc6cb0 | 5,088 | 2.184e+08 | 0.1382 |
| cbbtc_v21 | 0xd1eda3310090cd2bafa84411927e1b60b340b078 | 1,305 | 1.701e+08 | 0.1076 |
| tbtc_v21 | 0xec6fc9be2d5e505b40a2df8b0622cd25333823db | 7,102 | 2.211e+08 | 0.2744 |
| tbtc_v21 | 0x63242a4ea82847b20e506b63b0e2e2eff0cc6cb0 | 5,062 | 1.492e+08 | 0.1852 |
| tbtc_v21 | 0x50d3865a63d52c0a54e4679949647ea752107390 | 6,274 | 8.480e+07 | 0.1052 |
| wbtc_v3 | 0xec6fc9be2d5e505b40a2df8b0622cd25333823db | 3,209 | 1.079e+08 | 0.4566 |
| wbtc_v3 | 0xe924d14664e7dba89f7e78f8afb21f7a51fedb3e | 1,274 | 4.595e+07 | 0.1945 |
| wbtc_v3 | 0xe41698520e4817b55c1841859a36847d50f0c82f | 1,113 | 4.165e+07 | 0.1763 |
| cbbtc_v3 | 0xec6fc9be2d5e505b40a2df8b0622cd25333823db | 4,733 | 1.979e+08 | 0.5060 |
| cbbtc_v3 | 0x9e887ecb8ac42a0ad41117beebd6bfb8ddf9ba6d | 1,902 | 9.038e+07 | 0.2311 |
| cbbtc_v3 | 0xe41698520e4817b55c1841859a36847d50f0c82f | 1,266 | 5.718e+07 | 0.1462 |
| tbtc_v3 | 0xec6fc9be2d5e505b40a2df8b0622cd25333823db | 2,715 | 5.265e+07 | 0.3998 |
| tbtc_v3 | 0x6535d9b40588133ab8d2c39f4d510c733e4167d0 | 874 | 2.138e+07 | 0.1623 |
| tbtc_v3 | 0xd1c6aca7ea7ed44e1873dafa054c28ceb690c7eb | 159 | 5.594e+06 | 0.0425 |

## 7. Reconciliation (numbers, not verdicts)

### 7a. Event-state table against raw storage and recomputed quantities

**(i) Against `eth_getStorageAt`.** Every raw-storage row (event blocks 26,395,134-26,576,636 and the anchors every 50,000 blocks; for anchors the state is that of the last event block at or before) was compared slot by slot with the event-state table (legacy: 30 slots; May26: price_scale ... totalSupply, balances, admin_balances, policy slot, 33 comparisons).

| pool | raw_rows | rows_on_state_block | rows_all_fields_equal | rows_with_mismatch | max_fields_mismatching |
|---|---|---|---|---|---|
| cbbtc_v21 | 5,056 | 4,994 | 5,056 | 0 | 0 |
| cbbtc_v3 | 4,345 | 4,316 | 4,345 | 0 | 0 |
| tbtc_v21 | 1,716 | 1,652 | 1,716 | 0 | 0 |
| tbtc_v3 | 3,433 | 3,403 | 3,433 | 0 | 0 |
| wbtc_v21 | 1,848 | 1,787 | 1,848 | 0 | 0 |
| wbtc_v3 | 3,953 | 3,923 | 3,953 | 0 | 0 |

**(ii) D recomputed from balances** (stableswap Newton iteration with A(t) and xp built from the stored balances and price_scale) against stored D, and **virtual_price recomputed from stored D, price_scale and supply** against stored virtual_price, over all states with positive supply. D is stored only when the contract updates it (swaps and deposits recompute it; withdrawals scale it), so differences of D are expected after proportional withdrawals; relative differences:

| pool | states | D_exact | D_not_equal | abs_D_rel_diff_q50 | abs_D_rel_diff_q95 | abs_D_rel_diff_q99 | abs_D_rel_diff_q100 | vp_exact | vp_not_equal | abs_vp_rel_diff_q100 |
|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 41,494 | 33,485 | 8,009 | 0 | 8.765e-12 | 6.884e-11 | 3.930e-09 | 41,467 | 27 | 0 |
| cbbtc_v21 | 42,728 | 34,291 | 8,437 | 0 | 5.815e-12 | 2.551e-11 | 4.646e-10 | 42,694 | 34 | 1.195e-16 |
| tbtc_v21 | 40,726 | 33,224 | 7,502 | 0 | 0 | 0 | 2.156e-16 | 40,657 | 69 | 0 |
| wbtc_v3 | 13,701 | 9,823 | 3,878 | 0 | 1.037e-11 | 1.546e-11 | 6.256e-11 | 13,697 | 4 | 0 |
| cbbtc_v3 | 16,355 | 11,619 | 4,736 | 0 | 9.121e-12 | 1.312e-11 | 5.624e-11 | 16,354 | 1 | 0 |
| tbtc_v3 | 11,156 | 8,737 | 2,419 | 0 | 0 | 0 | 0 | 11,152 | 4 | 0 |

Largest relative differences (all in `reconciliation/a_largest_cases.csv`): wbtc_v21 block 23,434,179 D_rel_diff 3.930e-09; wbtc_v21 block 26,339,396 D_rel_diff 6.682e-10; wbtc_v21 block 26,341,369 D_rel_diff 6.597e-10; wbtc_v21 block 26,337,098 D_rel_diff 6.280e-10; wbtc_v21 block 23,449,631 D_rel_diff 6.227e-10; cbbtc_v21 block 23,449,676 D_rel_diff 4.646e-10.

**(iii) xcp_profit increments against virtual_price increments** between consecutive event states (xcp_profit adds the virtual-price increase of each price update; it is not reduced when a re-peg lowers the virtual price, so its growth exceeds that of the virtual price):

| pool | steps | steps_dxcp_equals_dvp | steps_not_equal | xcp_profit_total_growth | vp_total_growth | sum_dxcp_minus_dvp |
|---|---|---|---|---|---|---|
| wbtc_v21 | 41,493 | 18,308 | 23,185 | 0.2115 | 0.1126 | 0.0989 |
| cbbtc_v21 | 42,727 | 20,170 | 22,557 | 0.2077 | 0.1122 | 0.0955 |
| tbtc_v21 | 40,725 | 18,690 | 22,035 | 0.2347 | 0.1219 | 0.1128 |
| wbtc_v3 | 13,700 | 8,271 | 5,429 | 0.0652 | 0.0234 | 0.0418 |
| cbbtc_v3 | 16,354 | 9,554 | 6,800 | 0.0707 | 0.0249 | 0.0457 |
| tbtc_v3 | 11,155 | 7,074 | 4,081 | 0.0587 | 0.0210 | 0.0377 |

### 7b. Summed swap fees against the growth of xcp_profit

For each swap, the increment of xcp_profit over the operation (replay states before/after) is compared with the increment predicted from the fee alone, `virtual_price_before * fee_crvusd / pool_value_before` (a fee of value f added to a pool of value V raises the virtual price by about the fraction f/V). `ratio_of_sums` = sum of actual increments / sum of predicted; the per-swap ratio quantiles are over swaps. Swaps that moved price_scale are listed apart because the re-peg changes the virtual price as well.

| pool | subset | swaps | sum_fee_crvusd | sum_d_xcp_profit | sum_pred_d_xcp_profit_from_fee | ratio_of_sums | n_d_xcp_negative | per_swap_ratio_q05 | per_swap_ratio_q50 | per_swap_ratio_q95 |
|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | all swaps | 32,888 | 9.860e+06 | 0.1989 | 0.1956 | 1.0172 | 0 | 0.9491 | 0.9997 | 1.2005 |
| wbtc_v21 | swaps with price_scale unchanged | 24,705 | 7.054e+06 | 0.1208 | 0.1176 | 1.0271 | 0 | 0.9459 | 0.9983 | 1.2219 |
| wbtc_v21 | swaps with price_scale moved | 8,183 | 2.805e+06 | 0.0781 | 0.0779 | 1.0023 | 0 | 0.9970 | 1.0008 | 1.0049 |
| cbbtc_v21 | all swaps | 40,063 | 1.629e+07 | 0.1980 | 0.1946 | 1.0179 | 0 | 0.9521 | 1.0002 | 1.2054 |
| cbbtc_v21 | swaps with price_scale unchanged | 30,169 | 1.120e+07 | 0.1183 | 0.1151 | 1.0281 | 0 | 0.9479 | 0.9994 | 1.2346 |
| cbbtc_v21 | swaps with price_scale moved | 9,894 | 5.093e+06 | 0.0797 | 0.0795 | 1.0030 | 0 | 0.9972 | 1.0009 | 1.0049 |
| tbtc_v21 | all swaps | 40,012 | 8.336e+06 | 0.2089 | 0.2065 | 1.0120 | 0 | 0.9522 | 1.0001 | 1.1732 |
| tbtc_v21 | swaps with price_scale unchanged | 31,712 | 6.379e+06 | 0.1308 | 0.1284 | 1.0181 | 0 | 0.9505 | 0.9994 | 1.1868 |
| tbtc_v21 | swaps with price_scale moved | 8,300 | 1.956e+06 | 0.0782 | 0.0780 | 1.0020 | 0 | 0.9969 | 1.0007 | 1.0049 |
| wbtc_v3 | all swaps | 8,656 | 2.726e+06 | 0.0599 | 0.0579 | 1.0340 | 0 | 0.9213 | 1.0012 | 1.2236 |
| wbtc_v3 | swaps with price_scale unchanged | 7,600 | 2.223e+06 | 0.0492 | 0.0473 | 1.0396 | 0 | 0.9173 | 1.0019 | 1.2579 |
| wbtc_v3 | swaps with price_scale moved | 1,056 | 5.034e+05 | 0.0107 | 0.0106 | 1.0094 | 0 | 0.9854 | 1.0010 | 1.0549 |
| cbbtc_v3 | all swaps | 10,205 | 4.746e+06 | 0.0660 | 0.0640 | 1.0322 | 0 | 0.9180 | 1.0010 | 1.3783 |
| cbbtc_v3 | swaps with price_scale unchanged | 9,118 | 3.972e+06 | 0.0560 | 0.0540 | 1.0380 | 0 | 0.9170 | 1.0010 | 1.4121 |
| cbbtc_v3 | swaps with price_scale moved | 1,087 | 7.742e+05 | 0.0100 | 0.0100 | 1.0012 | 0 | 0.9899 | 1.0011 | 1.0147 |
| tbtc_v3 | all swaps | 8,427 | 1.790e+06 | 0.0560 | 0.0542 | 1.0329 | 0 | 0.9225 | 1.0015 | 1.2015 |
| tbtc_v3 | swaps with price_scale unchanged | 7,620 | 1.521e+06 | 0.0480 | 0.0463 | 1.0364 | 0 | 0.9203 | 1.0053 | 1.2123 |
| tbtc_v3 | swaps with price_scale moved | 807 | 2.687e+05 | 0.0081 | 0.0080 | 1.0124 | 0 | 0.9659 | 1.0007 | 1.0376 |

Where the whole growth of xcp_profit comes from (sum of the increments by operation kind; AddLiquidity includes the first deposit that sets xcp_profit from 0 to 1):

| pool | kind | n | sum_d_xcp_profit | sum_d_virtual_price |
|---|---|---|---|---|
| wbtc_v21 | AddLiquidity | 42,057 | 1.0093 | 0.9850 |
| wbtc_v21 | RemoveLiquidity | 8,343 | 0 | 0 |
| wbtc_v21 | RemoveLiquidityImbalance | 5,524 | 0.0031 | -0.0017 |
| wbtc_v21 | RemoveLiquidityOne | 121 | 2.389e-04 | 2.389e-04 |
| wbtc_v21 | TokenExchange | 32,888 | 0.1989 | 0.1290 |
| cbbtc_v21 | AddLiquidity | 40,502 | 1.0081 | 0.9827 |
| cbbtc_v21 | RemoveLiquidity | 9,576 | 0 | 0 |
| cbbtc_v21 | RemoveLiquidityImbalance | 2,704 | 0.0012 | -0.0017 |
| cbbtc_v21 | RemoveLiquidityOne | 271 | 3.051e-04 | 3.051e-04 |
| cbbtc_v21 | TokenExchange | 40,063 | 0.1980 | 0.1308 |
| tbtc_v21 | AddLiquidity | 34,270 | 1.0203 | 0.9908 |
| tbtc_v21 | RemoveLiquidity | 7,420 | 0 | 0 |
| tbtc_v21 | RemoveLiquidityImbalance | 4,356 | 0.0049 | 0.0022 |
| tbtc_v21 | RemoveLiquidityOne | 163 | 5.168e-04 | 5.169e-04 |
| tbtc_v21 | TokenExchange | 40,012 | 0.2089 | 0.1284 |
| wbtc_v3 | AddLiquidity | 12,439 | 1.0041 | 0.9953 |
| wbtc_v3 | RemoveLiquidity | 4,476 | 0 | 0 |
| wbtc_v3 | RemoveLiquidityImbalance | 633 | 9.510e-04 | 2.989e-04 |
| wbtc_v3 | RemoveLiquidityOne | 155 | 2.802e-04 | 2.802e-04 |
| wbtc_v3 | TokenExchange | 8,656 | 0.0599 | 0.0275 |
| cbbtc_v3 | AddLiquidity | 14,653 | 1.0030 | 0.9876 |
| cbbtc_v3 | RemoveLiquidity | 4,880 | 0 | 0 |
| cbbtc_v3 | RemoveLiquidityImbalance | 827 | 0.0016 | 1.339e-04 |
| cbbtc_v3 | RemoveLiquidityOne | 23 | 2.227e-05 | 2.227e-05 |
| cbbtc_v3 | TokenExchange | 10,205 | 0.0660 | 0.0371 |
| tbtc_v3 | AddLiquidity | 8,326 | 1.0021 | 0.9954 |
| tbtc_v3 | RemoveLiquidity | 2,664 | 0 | 0 |
| tbtc_v3 | RemoveLiquidityImbalance | 932 | 4.189e-04 | -4.122e-05 |
| tbtc_v3 | RemoveLiquidityOne | 75 | 1.672e-04 | 1.672e-04 |
| tbtc_v3 | TokenExchange | 8,427 | 0.0560 | 0.0254 |

Per UTC day: increment of xcp_profit over the day against `virtual_price_prev_close * fee_income_over_pool_value` (days with at least one swap). The day also contains deposits, withdrawals and fee-bearing liquidity operations, so this is a looser comparison; quantiles over days (the largest ratios come from days with a tiny pool value):

| pool | days_with_swaps | sum_d_xcp_profit | sum_pred | ratio_of_sums | daily_ratio_q05 | daily_ratio_q25 | daily_ratio_q50 | daily_ratio_q75 | daily_ratio_q95 | daily_ratio_q99 | daily_ratio_q100 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 422 | 0.2069 | 0.1945 | 1.0635 | 0.9833 | 1.0028 | 1.0242 | 1.1120 | 1.7741 | 51.7133 | 2,377.8539 |
| cbbtc_v21 | 417 | 0.2024 | 0.1943 | 1.0419 | 0.9704 | 1.0007 | 1.0116 | 1.0632 | 1.2344 | 2.6300 | 718.8512 |
| tbtc_v21 | 410 | 0.2188 | 0.2044 | 1.0703 | 0.9646 | 1.0017 | 1.0165 | 1.0717 | 1.3074 | 2.5848 | 7.5477 |
| wbtc_v3 | 187 | 0.0651 | 0.0581 | 1.1208 | 0.9813 | 1.0086 | 1.0823 | 1.2559 | 6,158.6362 | 6.331e+05 | 6.988e+05 |
| cbbtc_v3 | 180 | 0.0706 | 0.0638 | 1.1062 | 0.9725 | 1.0101 | 1.0424 | 1.1498 | 1.7701 | 34.4232 | 262.7449 |
| tbtc_v3 | 180 | 0.0586 | 0.0543 | 1.0790 | 0.9513 | 0.9974 | 1.0402 | 1.1125 | 2.1878 | 242.1307 | 7.758e+13 |

Largest per-swap deviations from the fee-only prediction (named; `reconciliation/b3_largest_deviations_swaps.csv`, 5 per pool): cbbtc_v21 block 26,563,952 log 168 (volume 93,038, price_scale moved False, ratio 1.74); cbbtc_v21 block 26,559,974 log 81 (volume 99,163, price_scale moved False, ratio 1.7); wbtc_v21 block 26,560,756 log 322 (volume 7,491, price_scale moved False, ratio 1.68); cbbtc_v21 block 26,559,891 log 565 (volume 120,118, price_scale moved False, ratio 1.65); cbbtc_v3 block 26,564,111 log 305 (volume 325,889, price_scale moved False, ratio 1.64); wbtc_v21 block 26,559,061 log 708 (volume 9,783, price_scale moved False, ratio 1.52). Per-day largest cases: `reconciliation/b4_largest_daily_deviations_<pool>.csv`.

### 7c. Yield Basis API archive (fetched 29 Nov 2026) against this build

**Swaps** (`swaps_cryptopool`, joined on transaction hash and log index, blocks up to the API's last block 26,522,287):

| pool | swaps_here_up_to_api_block | found_in_api | not_in_api | api_rows_not_found_here | tokens_sold_bought_equal | fee_raw_equal | price_scale_equal | sum_volume_here | sum_volume_api | sum_fee_here_crvusd | sum_fee_api_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cbbtc_v21 | 39,074 | 39,074 | 0 | 0 | 39,074 | 39,074 | 39,074 | 1.570e+09 | 1.562e+09 | 1.617e+07 | 1.616e+07 |
| cbbtc_v3 | 8,238 | 8,238 | 0 | 0 | 8,238 | 8,238 | 8,238 | 2.983e+08 | 2.962e+08 | 4.004e+06 | 4.004e+06 |
| tbtc_v21 | 39,425 | 39,425 | 0 | 0 | 39,425 | 39,425 | 39,425 | 8.049e+08 | 8.008e+08 | 8.327e+06 | 8.326e+06 |
| tbtc_v3 | 6,929 | 6,929 | 0 | 0 | 6,929 | 6,929 | 6,929 | 1.051e+08 | 1.043e+08 | 1.468e+06 | 1.468e+06 |
| wbtc_v21 | 32,357 | 32,357 | 0 | 0 | 32,357 | 32,357 | 32,357 | 9.525e+08 | 9.476e+08 | 9.853e+06 | 9.853e+06 |
| wbtc_v3 | 6,874 | 6,874 | 0 | 0 | 6,874 | 6,874 | 6,874 | 1.663e+08 | 1.653e+08 | 2.149e+06 | 2.149e+06 |

Volume ratio here/API and fee ratio here/API by direction (the API volume of a swap that buys crvUSD is the net amount, mine is gross, so the ratio is 1/(1-fee rate) there and 1 where crvUSD is sold; fee ratios reflect the API pricing the fee in USD):

| pool | sold_coin | n | vol_ratio_q00 | vol_ratio_q50 | vol_ratio_q100 | fee_ratio_q01 | fee_ratio_q50 | fee_ratio_q99 |
|---|---|---|---|---|---|---|---|---|
| cbbtc_v21 | cbBTC | 18,744.0000 | 1.0101 | 1.0101 | 1.0101 | 1.0000 | 1.0000 | 1.0000 |
| cbbtc_v21 | crvUSD | 20,330.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9990 | 1.0000 | 1.0010 |
| cbbtc_v3 | cbBTC | 3,996.0000 | 1.0030 | 1.0132 | 1.0269 | 1.0000 | 1.0000 | 1.0000 |
| cbbtc_v3 | crvUSD | 4,242.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9989 | 1.0000 | 1.0013 |
| tbtc_v21 | crvUSD | 19,398.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9990 | 1.0000 | 1.0011 |
| tbtc_v21 | tBTC | 20,027.0000 | 1.0101 | 1.0101 | 1.0101 | 1.0000 | 1.0000 | 1.0000 |
| tbtc_v3 | crvUSD | 4,031.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9988 | 1.0000 | 1.0012 |
| tbtc_v3 | tBTC | 2,898.0000 | 1.0030 | 1.0132 | 1.0204 | 1.0000 | 1.0000 | 1.0000 |
| wbtc_v21 | WBTC | 14,795.0000 | 1.0101 | 1.0101 | 1.0101 | 1.0000 | 1.0000 | 1.0000 |
| wbtc_v21 | crvUSD | 17,562.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9990 | 1.0000 | 1.0010 |
| wbtc_v3 | WBTC | 2,748.0000 | 1.0030 | 1.0132 | 1.0304 | 1.0000 | 1.0000 | 1.0000 |
| wbtc_v3 | crvUSD | 4,126.0000 | 1.0000 | 1.0000 | 1.0000 | 0.9987 | 1.0000 | 1.0015 |

Largest fee-value differences: wbtc_v21 block 24,583,008 (log 15, crvUSD sold, ratio 1.0465, fee here 399.7886, API 382.0150); tbtc_v21 block 24,583,046 (log 143, crvUSD sold, ratio 1.0414, fee here 822.4606, API 789.7371); wbtc_v21 block 24,831,077 (log 23, crvUSD sold, ratio 1.0344, fee here 912.8436, API 882.4703); cbbtc_v21 block 24,831,059 (log 21, crvUSD sold, ratio 1.0339, fee here 2,000.2388, API 1,934.7460); tbtc_v21 block 24,830,842 (log 32, crvUSD sold, ratio 1.0334, fee here 645.6266, API 624.7824).

**Daily volume and fees** (`volume/snapshots_daily_all_includeLegacy`; legacy pools = markets {0,3}, {1,4}, {2,5} summed since two LT generations share each pool; days with API volume > 0; per-day tables in `reconciliation/c2_daily_volume_here_vs_api_<pool>.csv`):

| pool | days_compared | sum_volume_here | sum_volume_api | sum_fee_here | sum_fee_api | daily_volume_ratio_here_over_api_q05 | daily_volume_ratio_here_over_api_q50 | daily_volume_ratio_here_over_api_q95 | daily_volume_ratio_here_over_api_q100 |
|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 414 | 9.525e+08 | 9.476e+08 | 9.854e+06 | 9.853e+06 | 1.0000 | 1.0050 | 1.0101 | 2.3543 |
| cbbtc_v21 | 409 | 1.570e+09 | 1.562e+09 | 1.617e+07 | 1.616e+07 | 1.0000 | 1.0054 | 1.0101 | 1.1908 |
| tbtc_v21 | 402 | 8.050e+08 | 8.008e+08 | 8.327e+06 | 8.326e+06 | 1.0000 | 1.0050 | 1.0101 | 2.8568 |
| wbtc_v3 | 179 | 1.683e+08 | 1.653e+08 | 2.157e+06 | 2.149e+06 | 1.0000 | 1.0019 | 1.0154 | 2.0238 |
| cbbtc_v3 | 172 | 3.007e+08 | 2.962e+08 | 4.014e+06 | 4.004e+06 | 1.0000 | 1.0067 | 1.0160 | 1.7405 |
| tbtc_v3 | 172 | 1.058e+08 | 1.043e+08 | 1.473e+06 | 1.468e+06 | 1.0000 | 1.0039 | 1.0160 | 2.0109 |

The largest ratios are all on 2026-11-29, the API's incomplete last bucket: wbtc_v21 2026-11-29 (here 23,218, API 9,862, 31 swaps); cbbtc_v21 2026-11-29 (here 811,690, API 681,610, 35 swaps); tbtc_v21 2026-11-29 (here 89,445, API 31,310, 62 swaps); wbtc_v3 2026-11-29 (here 3,975,941, API 1,964,556, 107 swaps); cbbtc_v3 2026-11-29 (here 5,737,894, API 3,296,643, 108 swaps); tbtc_v3 2026-11-29 (here 1,419,849, API 706,077, 126 swaps). The next largest ratios are the gross/net volume convention above.

**Pool balances at the API sample blocks** (`markets_snapshots_all`, `crvUsdBalanceRaw`, `assetBalanceRaw` of markets 3-5 and 7-9 against the state at the last event block at or before `sampleBlockNumber`):

| pool | market | snapshots | both_balances_exactly_equal | first_sample_block | last_sample_block | abs_rel_diff_crvusd_balance_q100 | abs_rel_diff_asset_balance_q100 |
|---|---|---|---|---|---|---|---|
| wbtc_v21 | 3 | 383 | 383 | 23,786,423 | 26,522,273 | 0 | 0 |
| cbbtc_v21 | 4 | 383 | 383 | 23,786,423 | 26,522,273 | 0 | 0 |
| tbtc_v21 | 5 | 383 | 383 | 23,786,423 | 26,522,273 | 0 | 2.220e-16 |
| wbtc_v3 | 7 | 189 | 189 | 25,175,573 | 26,522,273 | 0 | 0 |
| cbbtc_v3 | 8 | 189 | 189 | 25,175,573 | 26,522,273 | 0 | 0 |
| tbtc_v3 | 9 | 189 | 189 | 25,175,573 | 26,522,273 | 0 | 2.220e-16 |

### 7d. Counts and the primary log re-fetch

| pool | logs_TokenExchange | table_swaps | logs_Donation | table_donations | logs_AddLiquidity | table_AddLiquidity_plus_donation_mints | table_remove_events | swaps_without_tx_facts |
|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 32,888 | 32,888 | 23,528 | 23,528 | 42,057 | 42,057 | 13,988 | 0 |
| cbbtc_v21 | 40,063 | 40,063 | 22,650 | 22,650 | 40,502 | 40,502 | 12,551 | 0 |
| tbtc_v21 | 40,012 | 40,012 | 20,118 | 20,118 | 34,270 | 34,270 | 11,939 | 0 |
| wbtc_v3 | 8,656 | 8,656 | 6,309 | 6,309 | 12,439 | 12,439 | 5,264 | 0 |
| cbbtc_v3 | 10,205 | 10,205 | 7,682 | 7,682 | 14,653 | 14,653 | 5,730 | 0 |
| tbtc_v3 | 8,427 | 8,427 | 4,077 | 4,077 | 8,326 | 8,326 | 3,671 | 0 |

Independent re-fetch of the six pools' logs for blocks 26,395,134-26,576,636 (raw node replies, `eth_getLogs`), TokenExchange decoded and compared with the swap tables:

| pool | swaps_in_table | swaps_in_refetch | in_both | only_in_table | only_in_refetch | amounts_fee_ids_equal | emitted_price_scale_equal | timestamp_equal | buyer_equal |
|---|---|---|---|---|---|---|---|---|---|
| wbtc_v21 | 1,113 | 1,113 | 1,113 | 0 | 0 | 1,113 | 1,113 | 1,113 | 1,113 |
| cbbtc_v21 | 1,970 | 1,970 | 1,970 | 0 | 0 | 1,970 | 1,970 | 1,970 | 1,970 |
| tbtc_v21 | 1,444 | 1,444 | 1,444 | 0 | 0 | 1,444 | 1,444 | 1,444 | 1,444 |
| wbtc_v3 | 3,147 | 3,147 | 3,147 | 0 | 0 | 3,147 | 3,147 | 3,147 | 3,147 |
| cbbtc_v3 | 3,485 | 3,485 | 3,485 | 0 | 0 | 3,485 | 3,485 | 3,485 | 3,485 |
| tbtc_v3 | 2,902 | 2,902 | 2,902 | 0 | 0 | 2,902 | 2,902 | 2,902 | 2,902 |

## 8. What was fetched, gaps and caveats

**Chain reads of this project** (3 stored files, registered in the manifest of the data store under the project name `minisim-gain-attribution`, 2026-12-10, all at block 26,576,636 or over blocks 26,465,000-26,576,636):
`mainnet/rpc_snapshots/minisim_gain_attribution_20261210/may26_btc_bank_fee_policies_eth_calls_at_26576636.json.gz` (15 eth_calls: `config()`, `is_killed()`, `AGGREGATOR()`, `POOL()`, `cached_A()` of the three May26 policy contracts), `.../six_btc_pools_version_and_static_getters_eth_calls_at_26576636.json.gz` (120 eth_calls: `version()`, `coins()`, `A()`, `gamma()`, `fee()`, fee params, `ma_time()`, `MATH()`, `VIEW()`, `POLICY()`, `fee_receiver()`, ... of the six pools; reverting getters kept as served), `mainnet/logs/minisim_gain_attribution_20261210/may26_btc_bank_fee_policies_all_logs_26465000_26576636.json.gz` (eth_getLogs of the three policy addresses, all topics: 0 logs). Nothing else was fetched. In the manifest row of the log file `utc_start` is approximate (12 s per block back from block 26,465,258; stated in the note); that row was corrected once right after writing.

**Gaps and caveats**
1. The event, swap, liquidity and donation tables rest on the earlier integer replay of the logs (section 2). It matches raw storage on every raw row (20,351 rows) and the independent log re-fetch on every swap since block 26,395,134, but the per-operation pre/post values between two event states are replay values, not chain reads. Blocks before 26,395,134 are checked against raw storage only at the 50,000-block anchors (63-64 per legacy pool, 28-29 per May26 pool) and at the event blocks since 26,395,134.
2. One of the six source log folders (`logs/yb_six_pools_through_20260930`, 267 files) is not registered in the manifest; the other five sources, which overlap it, agree with it exactly on all 51 overlaps (per the acquisition job's tables).
3. May26 values between deployment (2026-05-21) and initialisation (2026-05-25, the first stored state) come from `policy_regimes.csv` (derived from stored eth_call anchors), not from a stored raw storage read; they appear in `pools.json` under `deployment_values` only.
4. The May26 fee policy (YBOraclizedPolicy from block 26,465,258) fee rule is not recomputed: the swap fee is the emitted one. Its config is the head value (30 bp base, capture 0.875, 200 bp fallback, relax 90 s); the policy emitted no log since block 26,465,000, but the config before that block (and the earlier price-scale controller contracts' configs) was not read.
5. `price_oracle` is the stored cached value (as of `last_timestamp`), not projected to the block time; marks "at price_oracle" are therefore stale by the age of the last update.
6. Pool value, value per share and fee valuation use the pool's own price_scale (before the swap); the external price is not applied. With price_scale far from the oracle (the pools were re-pegged in steps) this is an inventory mark only.
7. Fee income covers swap fees only. Add/remove fees are emitted in the events and kept raw (`fee_emitted_raw`), not valued.
8. The legacy pools each serve two LT/LevAMM generations (LT1 until 2025-11-12, LT2 after) on the same pool address; flows are not split by LT. `provider`, `receiver` and `donor` identify the LT contracts (addresses in the acquisition job's `verified_addresses.csv`).
9. Transaction facts exist for swap transactions only (112,589 transactions, all found). The named other-venue signature set is not exhaustive.
10. Many May26 swaps have a zero emitted fee: dust-size swaps (counts in section 6 and `swap_count_zero_fee`); they are in swap counts. Nothing was removed.
11. The API archive ends at block 26,522,287 (29 Nov 2026); its last daily bucket is incomplete.
12. Raw storage has no timestamps; state times are block timestamps from the headers/logs; the creation-block numbers come from the acquisition job's creation search and the creation times from the stored header table.
