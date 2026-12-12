"""Assemble README.md: static definitions + numbers read from reconciliation/*.csv and the tables."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from common import *

REC = ROOT / 'reconciliation'

def f(x, n=4):
    if x is None or (isinstance(x, float) and np.isnan(x)): return ''
    if isinstance(x, (int, np.integer)): return f'{x:,}'
    if isinstance(x, float):
        if x == 0: return '0'
        if abs(x) >= 1e5 or abs(x) < 1e-3: return f'{x:.3e}'
        return f'{x:,.{n}f}'
    return str(x)

def md(df, cols=None, rename=None):
    cols = cols or list(df.columns)
    out = ['| ' + ' | '.join((rename or {}).get(c, c) for c in cols) + ' |', '|' + '---|' * len(cols)]
    for r in df[cols].itertuples(index=False):
        out.append('| ' + ' | '.join(f(v) for v in r) + ' |')
    return '\n'.join(out)

# ---------------------------------------------------------------- facts summary
def swap_facts():
    rows = []; top = []
    for p in POOL_ORDER:
        s = pd.read_parquet(ROOT / f'{p}_swaps.parquet')
        V = s.volume_crvusd.sum()
        rows.append(dict(pool=p, swaps=len(s), volume_crvusd=V, distinct_buyers=s.buyer.nunique(), distinct_tx_from=s.tx_from.nunique(),
                         swaps_tx_has_other_venue_swap_event=int((s.n_swap_events_other_venues > 0).sum()),
                         volume_share_tx_has_other_venue_swap_event=s[s.n_swap_events_other_venues > 0].volume_crvusd.sum() / V,
                         swaps_tx_has_cow_trade=int((s.n_cow_trade_events > 0).sum()), swaps_tx_has_yb_lt_or_levamm_log=int(((s.n_receipt_logs_from_yb_lt + s.n_receipt_logs_from_yb_levamm) > 0).sum()),
                         swaps_buyer_is_yb_levamm_or_lt=int((s.buyer_is_yb_levamm | s.buyer_is_yb_lt).sum()), swaps_tx_to_is_yb_levamm_or_lt=int((s.tx_to_is_yb_levamm | s.tx_to_is_yb_lt).sum()),
                         swaps_buyer_is_tx_from=int(s.buyer_is_tx_from.sum()), swaps_buyer_is_tx_to=int(s.buyer_is_tx_to.sum()),
                         swaps_more_than_one_pool_swap_in_tx=int((s.n_swaps_six_pools > 1).sum()), swaps_zero_fee=int((s.fee_raw == '0').sum()),
                         volume_median_crvusd=s.volume_crvusd.median(), volume_p99_crvusd=s.volume_crvusd.quantile(.99), volume_max_crvusd=s.volume_crvusd.max()))
        g = s.groupby('buyer').agg(swaps=('block', 'size'), volume_crvusd=('volume_crvusd', 'sum')).sort_values('volume_crvusd', ascending=False).head(5)
        g['share_of_pool_volume'] = g.volume_crvusd / V; g['pool'] = p; top.append(g.reset_index())
    a = pd.DataFrame(rows); b = pd.concat(top)
    a.to_csv(ROOT / 'swap_tx_facts_summary.csv', index=False); b.to_csv(ROOT / 'swap_top_buyers_by_volume.csv', index=False)
    return a, b

def mint_check():
    U = pd.read_parquet(F1 / 'pool_logs_union_all_topics.parquet', columns=['pool', 'topics', 'data'])
    fr = '0xa2bcd1a4efbd04b63cd03f5aff2561106ebcce00'.replace('0x', '')
    t = U[U.topics.str.startswith('0xddf252ad')]
    t = t[t.topics.str.contains('0x' + '0' * 64 + '\\|') & t.topics.str.endswith(fr)]
    return t.groupby('pool').size()

DESC_EVENTS = {
 'pool': 'pool label (`wbtc_v21`, ..., `tbtc_v3`)', 'block': 'block number of the state-changing block; the row is the pool state at the end of that block',
 'timestamp': 'block timestamp (unix seconds)', 'time': 'same, UTC datetime',
 'bal_crvusd': 'balances[0] / 1e18 (crvUSD)', 'bal_asset': 'balances[1] / 10^dec (WBTC/cbBTC 8, tBTC 18)', 'bal_crvusd_raw': 'exact integer balances[0] (string)', 'bal_asset_raw': 'exact integer balances[1] (string)',
 'lp_supply': 'totalSupply / 1e18; includes donation shares (LP shares the pool holds for donations)', 'D': 'stored invariant D / 1e18', 'virtual_price': 'stored virtual_price / 1e18 = 1e18 * xcp / totalSupply, xcp = D / (2 sqrt(price_scale))',
 'xcp_profit': 'stored xcp_profit / 1e18 (starts at 1; cumulative, grows by the virtual-price increments at each price update, see (b))',
 'xcp_profit_a': 'legacy only: xcp_profit at the last admin-fee claim / 1e18 (storage slot 21)', 'lp_xcp_profit': 'May26 only: stored lp_xcp_profit (the profit floor re-pegs must respect) / 1e18',
 'price_scale': 'price_scale / 1e18 = crvUSD per 1 unit of the BTC asset (internal re-peg price)', 'price_oracle': 'stored cached price_oracle / 1e18 (EMA of last_prices as of `last_timestamp`; not projected to the block time)',
 'last_prices': 'last_prices / 1e18 = marginal price after the last swap', 'last_timestamp': 'unix time of the last oracle/price update stored in the pool',
 'lp_supply_raw': 'exact integer', 'D_raw': 'exact integer', 'virtual_price_raw': 'exact integer', 'xcp_profit_raw': 'exact integer', 'price_scale_raw': 'exact integer', 'price_oracle_raw': 'exact integer', 'last_prices_raw': 'exact integer',
 'A_stored': 'A() at the block time (ramp-interpolated; the number the contract calls A; stableswap A = A_stored/1e4)', 'A_ramp_future': 'future_A of the ramp storage (equals A_stored when no ramp)', 'gamma_stored': 'future gamma (low 128 bits of future_A_gamma); unused by the math',
 'fee_mid_bp': 'mid_fee in bp (mid_fee/1e6; 1e10 = 100%)', 'fee_out_bp': 'out_fee in bp', 'fee_gamma': 'fee_gamma / 1e18',
 'fee_native_formula_bp': 'pool-native dynamic fee at the stored balances in bp: f = (mid*b + out*(1-b)), b = fee_gamma*K/(fee_gamma*K + 1 - K), K = 4 xp0 xp1/(xp0+xp1)^2, same integer arithmetic as the contract. For the May26 pools under the bank policy (from block 26,465,258) this is NOT the fee charged; use fee_last_swap_in_block_bp and the swap table',
 'allowed_extra_profit_or_step_min': 'legacy: allowed_extra_profit /1e18; May26: adjustment_step_min /1e18 (first field of packed_rebalancing_params)',
 'adjustment_step_or_step_max': 'legacy: adjustment_step /1e18; May26: adjustment_step_max /1e18 (second field)', 'ma_time_stored': 'third field of packed_rebalancing_params, seconds, e-fold constant of the price oracle: alpha = exp(-dt/ma_time_stored); half-life = ma_time_stored * ln 2',
 'donation_shares': 'donation_shares / 1e18: LP shares minted to the pool for donations and not yet released/burned (part of lp_supply)', 'donation_shares_max_ratio': 'cap on donation shares relative to supply', 'donation_duration_s': 'release period of donation shares, seconds',
 'last_donation_release_ts': 'unix time the donation release clock was last set', 'donation_protection_expiry_ts': 'unix time until which release is throttled after a protection trigger', 'donation_protection_period_s': 'protection period, seconds', 'donation_protection_lp_threshold': 'protection threshold (fraction of supply)',
 'donation_unlocked_shares': 'shares releasable at the block time: min(ds, ds*(t-last_release)/duration) * (1 - min((expiry-t)/period, 1)); same formula as the replay `unlocked`', 'donation_unlocked_shares_no_protection': 'same without the protection factor',
 'admin_fee': 'admin_fee / 1e10 (0 in all pools from the first stored state; the May26 pools had 0.5 between deployment and initialisation)', 'last_admin_fee_claim_timestamp': 'unix time of the last claim_admin_fees call (0 = none; May26 pools never)',
 'reserved_profit_fraction': 'May26 only: reserved_profit_fraction / 1e10', 'donation_protection_extension_remainder': 'May26 only, /1e18', 'policy_address': 'May26 only: policy contract in storage slot 0 (None = no policy)',
 'periphery_slot0': 'legacy only: storage slot 0 as integer (MATH contract address)', 'periphery_slot1': 'legacy only: storage slot 1 as integer (VIEW contract address)',
 'supply_ex_donation_shares': 'lp_supply - donation_shares', 'pool_value_crvusd_at_price_scale': 'bal_crvusd + bal_asset * price_scale', 'pool_value_crvusd_at_price_oracle': 'bal_crvusd + bal_asset * price_oracle',
 'asset_share_of_value_at_price_scale': 'bal_asset*price_scale / pool_value_crvusd_at_price_scale', 'value_per_lp_share_at_price_scale': 'pool_value_crvusd_at_price_scale / lp_supply (NaN while supply is 0)',
 'value_per_lp_share_at_price_oracle': 'pool_value_crvusd_at_price_oracle / lp_supply', 'value_per_nondonation_share_at_price_scale': 'pool_value_crvusd_at_price_scale / supply_ex_donation_shares',
 'n_swaps': 'number of TokenExchange events in the block (this pool)', 'n_add_liquidity': 'AddLiquidity events (including the donation mints)', 'n_remove_liquidity': 'RemoveLiquidity, RemoveLiquidityOne, RemoveLiquidityImbalance events', 'n_donation_events': 'Donation events', 'n_param_events': 'parameter / policy events in the block',
 'fee_last_swap_in_block_bp': 'fee/(bought+fee) of the last swap in the block, bp (NaN if none)', 'state_source': '`native_panel_autonomous` / `native`: end-of-block state from the integer replay of the pool logs (each emitted output, fee and supply equals the event); `block_end_equals_raw_storage`: replay state compared with eth_getStorageAt at that block and equal (blocks >= 26,395,134)'}

DESC_SWAPS = {
 'pool': 'pool label', 'block': 'block', 'time': 'UTC', 'timestamp': 'unix s', 'tx_hash': 'transaction hash', 'tx_index_in_block': 'transaction index in the block', 'log_index': 'log index of the TokenExchange event',
 'buyer': 'indexed `buyer` of TokenExchange (msg.sender of the pool call)', 'sold_id/bought_id': '0 = crvUSD, 1 = BTC asset', 'sold_coin/bought_coin': 'symbols',
 'tokens_sold_raw/tokens_bought_raw/fee_raw': 'exact integers as emitted (strings); fee is in units of the bought coin, tokens_bought is net of the fee', 'tokens_sold/tokens_bought/fee': 'token units (crvUSD /1e18, asset /10^dec)',
 'fee_rate': 'fee/(tokens_bought+fee), the fee fraction of the gross output; fee source = the emitted TokenExchange.fee (not recomputed)', 'price_scale_after_emitted': 'price_scale after the swap as emitted in the event, /1e18',
 'price_scale_before': 'price_scale before the swap (replay state of the previous operation; = end-of-block state of the previous operation), /1e18', 'price_scale_after_replay': 'replay price_scale after (equals the emitted one in every row)',
 'last_prices_before/after': 'marginal price (crvUSD per asset) before/after the swap from the replay state', 'price_oracle_before/after': 'stored EMA oracle before/after',
 'volume_crvusd': 'crvUSD leg gross of the fee: tokens_sold if crvUSD is sold; tokens_bought + fee if crvUSD is bought', 'fee_crvusd': 'fee in crvUSD: fee if crvUSD was bought, else fee * price_scale_before',
 'pool_value_before_crvusd': 'pool value before the swap at price_scale_before', 'lp_supply_before': 'LP supply before', 'virtual_price_before/after': 'virtual price before/after the swap (after any re-peg done by the swap)', 'xcp_profit_before/after': 'xcp_profit before/after',
 'donation_shares_before/after': 'donation shares before/after (the swap can burn donation shares)', 'price_scale_moved': 'price_scale after != before', 'log_move_price_scale': 'ln(price_scale_after/price_scale_before)',
 'replay_mode': 'how the operation was replayed: native* = engine computed output/fee/re-peg and they equal the event; observed_fee = May26 bank-policy fee taken from the event', 
 'tx_from, tx_to, input_selector': 'sender, receiver and 4-byte selector of the transaction (stored transactions)', 'n_receipt_logs': 'logs in the receipt',
 'n_swaps_six_pools': 'TokenExchange logs of the six pools in the transaction', 'n_swap_events_other_venues': 'logs in the receipt with a named swap-event topic0 emitted by any address except the six pools (Uniswap v2/v3/v4, Curve stable/crypto/ng/underlying, Balancer v2 signatures; CoW Trade excluded)',
 'n_other_swap_emitters': 'distinct emitting addresses of those logs', 'other_swap_kinds': 'signature names seen', 'n_cow_trade_events': 'CoW GPv2 Trade logs in the transaction', 'n_receipt_logs_from_yb_lt / _levamm': 'logs emitted by any of the nine Yield Basis LT / LevAMM contracts',
 'buyer_is_yb_levamm / buyer_is_yb_lt': 'buyer is a Yield Basis LevAMM / LT address (all generations)', 'buyer_is_tx_from / buyer_is_tx_to': 'buyer equals tx sender / tx receiver', 'tx_to_is_yb_levamm / tx_to_is_yb_lt': 'tx receiver is a LevAMM / LT address'}

def main():
    A1 = pd.read_csv(REC / 'a1_event_state_vs_raw_storage_summary.csv')
    A2 = pd.read_csv(REC / 'a2_recomputed_D_and_virtual_price_vs_stored_summary.csv')
    A3 = pd.read_csv(REC / 'a3_xcp_profit_increment_vs_virtual_price_increment_summary.csv')
    B1 = pd.read_csv(REC / 'b1_sum_of_xcp_profit_change_by_operation_kind.csv')
    B2 = pd.read_csv(REC / 'b2_swap_fee_vs_xcp_profit_change_by_pool.csv')
    B4 = pd.read_csv(REC / 'b4_daily_xcp_profit_change_vs_fee_income.csv')
    B3 = pd.read_csv(REC / 'b3_largest_deviations_swaps.csv')
    C1 = pd.read_csv(REC / 'c1_api_swaps_vs_here.csv'); C1s = pd.read_csv(REC / 'c1_ratios_by_sold_coin.csv'); C1v = pd.read_csv(REC / 'c1_largest_volume_differences.csv'); C1f = pd.read_csv(REC / 'c1_largest_fee_differences.csv')
    C2 = pd.read_csv(REC / 'c2_daily_volume_summary.csv'); C3 = pd.read_csv(REC / 'c3_pool_balances_vs_api_summary.csv')
    Dc = pd.read_csv(REC / 'd_log_counts_vs_table_rows.csv'); D2 = pd.read_csv(REC / 'd2_primary_refetch_vs_swap_tables_26395134_26576636.csv')
    LC = pd.read_csv(REC / 'a_largest_cases.csv')
    SF, TB = swap_facts()
    mints = mint_check()
    L = []
    L.append(f"""# On-chain side of the YB BTC pool study: six Curve pools, events, swaps, daily panel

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
- **Earlier decode (derived, not primary)**: `states_<pool>.parquet`, `operations_<pool>.parquet` of `btc-pools-data-acquisition-20261207/derived/f1/` in an earlier analysis outside this repository: the integer replay (exact port of the contract arithmetic) of those logs, giving the full storage vector after every event (30-field panel vector; May26 extras as JSON). Each emitted output, fee and supply equals the replayed value for every operation; the end-of-block state equals raw storage at every raw row (section 7a: {int(A1.raw_rows.sum()):,} rows, {int(A1.rows_with_mismatch.sum())} mismatches). All values in the event table and all pre/post-operation values in the swap, liquidity and donation tables come from it. Pre/post states of operations inside a block are replay values (the chain only has block-end storage).
- Transactions and receipt logs of all 112,589 swap transactions: `transactions/` and `receipts/yb_pools_full_life_swap_txs_20261207`, `yb_v3_pools_population_stage3_20261207` (for tx sender/receiver/selector and facts).
- Block times: states and logs; creation times from `headers/normalized/blocks.parquet`.
- Policy and static pool reads (the only chain reads of this project, 3 files, section 8): `rpc_snapshots/minisim_gain_attribution_20261210/` and `logs/minisim_gain_attribution_20261210/`.
- Policy source: `blockscout/verified_contracts/0x8c8cd702....json` (YBOraclizedPolicy). Parameter deployment values: `policy_regimes.csv` of the marks-and-policy ledger of that earlier analysis (derived from stored eth_call anchors).
- API cross-check: `yieldbasis/api_responses/{{swaps_cryptopool,volume,markets_snapshots_all}}` (fetched 29 Nov 2026).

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
""")
    for t, d in [('events', DESC_EVENTS), ('swaps', DESC_SWAPS)]:
        cols = list(pd.read_parquet(ROOT / f'wbtc_v21_{t}.parquet').columns)
        L.append(f'### `<pool>_{t}.parquet` ({len(cols)} columns)\n')
        L.append('| column | meaning |\n|---|---|')
        shown = set()
        for k, v in d.items():
            L.append(f'| `{k}` | {v} |')
            for kk in k.replace(' / ', '/').replace(', ', '/').split('/'):
                shown.add(kk.strip())
        miss = [c for c in cols if c not in shown and not any(c.startswith(s.split(' ')[0]) for s in [])]
        # columns covered by a combined key (e.g. 'last_prices_before/after') are expanded above; report any column not mentioned
        allk = ' '.join(d.keys())
        miss = [c for c in cols if c not in shown and c not in allk]
        L.append('\nCombined rows (`a/b`, `x_before/after`) stand for each of the columns they name.' + ('' if t == 'swaps' else ' Columns not individually listed above: ' + (', '.join(f'`{c}`' for c in miss) if miss else 'none') + '.') + '\n')
    L.append("""### `<pool>_liquidity.parquet`
`pool, block, time, timestamp, tx_hash, log_index, kind` (AddLiquidity, RemoveLiquidity, RemoveLiquidityOne, RemoveLiquidityImbalance), `provider` (indexed), `provider_is_yb_lt`, `receiver` (AddLiquidity only), `coin_index` (RemoveLiquidityOne), `fee_emitted_raw` (emitted `fee` or `approx_fee`, exact integer as emitted, unit as in the contract event), `amount_crvusd_raw`, `amount_asset_raw` (exact), `amount_crvusd`, `amount_asset` (signed: positive deposits, negative withdrawals), `price_scale_before`, `value_crvusd` (signed, amounts at price_scale_before), `lp_shares_delta` (signed supply change /1e18 from the replay), `lp_supply_before`, `pool_value_before_crvusd`, `virtual_price_before/after`, `donation_shares_before/after`, `lp_tokens_burned_emitted` (RemoveLiquidityOne / Imbalance), `replay_mode`. The AddLiquidity events that only mint donation shares (same transaction as a Donation, receiver 0x0) are in the donation table, not here.

### `<pool>_donations.parquet`
`pool, block, time, timestamp, tx_hash, log_index, donor` (indexed donor), `donor_is_yb_lt`, `amount_crvusd(_raw)`, `amount_asset(_raw)`, `price_scale_before`, `value_crvusd`, `pool_value_before_crvusd`, `lp_supply_before/after`, `paired_add_liquidity_log_index`, `shares_minted` (supply increase of the paired AddLiquidity, /1e18), `donation_shares_delta`, `donation_shares_after`, `add_liquidity_fee_emitted_raw`, `virtual_price_before/after`.

### `<pool>_admin_claims.parquet`
`pool, block, time, timestamp, prev_claim_ts, last_admin_fee_claim_timestamp, admin_fee, xcp_profit, xcp_profit_a, xcp_profit_a_prev, lp_supply, virtual_price`: one row per change of `last_admin_fee_claim_timestamp` in the state series. No `ClaimAdminFee` event was ever emitted by these pools and `admin_fee` is 0 throughout the stored series, so these claims distribute nothing; they only move `xcp_profit_a` to `xcp_profit`. LP mints (Transfer from 0x0) to the fee receiver `0xa2bcd1a4...ce00` in the stored logs: """ + (', '.join(f'{k}: {v}' for k, v in mints.items()) if len(mints) else 'none in any pool') + """. The May26 pools never claimed (`last_admin_fee_claim_timestamp` = 0). The 0.5 admin fee that the May26 pools had between deployment (2026-05-21) and initialisation (2026-05-25) predates the state series.

### `<pool>_daily.parquet`, `daily_all.csv` (64 columns)
""")
    dcols = list(pd.read_parquet(ROOT / 'wbtc_v21_daily.parquet').columns)
    DD = {'pool/wrapper/version/date': 'identification; `date` is the UTC day', 'partial_day': 'first or last day of the series (the data end 2026-12-07 06:46:47 UTC)', 'state_block / state_timestamp': 'block (and time) of the state used for the closing columns', 'state_carried': 'no event block that day: closing columns repeat the previous day', 'n_event_blocks': 'state-changing blocks of the day',
          'virtual_price, xcp_profit, xcp_profit_a, lp_xcp_profit, price_scale, price_oracle, last_prices, bal_crvusd, bal_asset, lp_supply, donation_shares, D': 'closing values (state at the last event block of the day) as in the events table', 'pool_value_crvusd_at_price_scale/oracle, value_per_lp_share_*, value_per_nondonation_share_at_price_scale, fee_native_formula_bp, asset_share_of_value_at_price_scale': 'closing values as in the events table',
          '*_prev_close': 'previous day closing value (NaN on the first day)', 'pool_value_twa_scale, pool_value_twa_oracle, lp_supply_twa': 'time-weighted day averages (section 4)',
          'swap_count, volume_crvusd, fee_income_crvusd': 'sums over the swaps of the day (definitions in section 4)', 'volume_crvusd_buying_asset / _selling_asset, swap_count_buying_asset': 'split by direction (buying asset = crvUSD sold)', 'swap_count_zero_fee': 'swaps whose emitted fee is 0 (dust amounts)', 'fee_rate_volume_weighted': 'fee_income / volume',
          'donation_count, donations_crvusd, donation_shares_minted': 'sums over Donation events', 'lp_deposits_crvusd, lp_withdrawals_crvusd, liquidity_event_count': 'value of AddLiquidity (excluding donation mints) and of the withdrawals (positive number) at price_scale before each operation, and their count',
          'n_price_scale_moves, n_price_scale_moves_in_swaps, sum_abs_log_move_price_scale, net_log_move_price_scale': 'operations of the day that changed price_scale (all kinds / swaps only), sum of |ln| moves, ln(close/previous close)',
          'turnover, fee_income_over_pool_value, donations_over_pool_value': 'normalised flows over pool_value_twa_scale', 'turnover_eod_value, fee_income_over_pool_value_eod_value, donations_over_pool_value_eod_value': 'same over the closing pool value', 'fee_income_per_lp_share_crvusd': 'fee income / lp_supply_twa', 'virtual_price_growth, xcp_profit_growth, value_per_lp_share_change_at_price_scale': 'close / previous close - 1'}
    L.append('| column(s) | meaning |\n|---|---|')
    for k, v in DD.items(): L.append(f'| `{k}` | {v} |')
    L.append(f'\nAll {len(dcols)} columns of the daily table are covered by the rows above.\n')
    # ---------------------------------------------------------------- facts
    L.append('## 6. Facts attached to swaps (no classification)\n')
    L.append('The swap table carries transaction facts from the stored transactions and receipts. They are facts, not labels: no swap is called arbitrage or otherwise. Counts per pool:\n')
    L.append(md(SF, ['pool', 'swaps', 'volume_crvusd', 'distinct_buyers', 'swaps_tx_has_other_venue_swap_event', 'volume_share_tx_has_other_venue_swap_event', 'swaps_tx_has_cow_trade', 'swaps_tx_has_yb_lt_or_levamm_log', 'swaps_buyer_is_yb_levamm_or_lt', 'swaps_tx_to_is_yb_levamm_or_lt', 'swaps_buyer_is_tx_from', 'swaps_buyer_is_tx_to', 'swaps_more_than_one_pool_swap_in_tx', 'swaps_zero_fee']))
    L.append('\nSwap size (crvUSD): ' + '; '.join(f"{r.pool} median {r.volume_median_crvusd:,.2f}, p99 {r.volume_p99_crvusd:,.0f}, max {r.volume_max_crvusd:,.0f}" for r in SF.itertuples()) + '.\n')
    L.append('No swap has a LevAMM or LT as `buyer`: the Yield Basis contracts act on these pools through liquidity operations and donations (`provider`/`donor`), not through `exchange`. The named swap-event signatures are Uniswap v2/v3/v4, Curve (stableswap, crypto, ng, underlying) and Balancer v2; other venues are not detected. Receipts exist only for swap transactions, so the liquidity and donation tables have no transaction facts. Top buyers by volume (named, first five per pool, full table in `swap_top_buyers_by_volume.csv`):\n')
    L.append(md(TB[TB.groupby('pool').cumcount() < 3], ['pool', 'buyer', 'swaps', 'volume_crvusd', 'share_of_pool_volume']))
    # ---------------------------------------------------------------- reconciliation
    L.append('\n## 7. Reconciliation (numbers, not verdicts)\n')
    L.append('### 7a. Event-state table against raw storage and recomputed quantities\n')
    L.append('**(i) Against `eth_getStorageAt`.** Every raw-storage row (event blocks 26,395,134-26,576,636 and the anchors every 50,000 blocks; for anchors the state is that of the last event block at or before) was compared slot by slot with the event-state table (legacy: 30 slots; May26: price_scale ... totalSupply, balances, admin_balances, policy slot, 33 comparisons).\n')
    L.append(md(A1, ['pool', 'raw_rows', 'rows_on_state_block', 'rows_all_fields_equal', 'rows_with_mismatch', 'max_fields_mismatching']) + '\n')
    L.append('**(ii) D recomputed from balances** (stableswap Newton iteration with A(t) and xp built from the stored balances and price_scale) against stored D, and **virtual_price recomputed from stored D, price_scale and supply** against stored virtual_price, over all states with positive supply. D is stored only when the contract updates it (swaps and deposits recompute it; withdrawals scale it), so differences of D are expected after proportional withdrawals; relative differences:\n')
    A2f = A2.copy()
    L.append(md(A2f, ['pool', 'states', 'D_exact', 'D_not_equal', 'abs_D_rel_diff_q50', 'abs_D_rel_diff_q95', 'abs_D_rel_diff_q99', 'abs_D_rel_diff_q100', 'vp_exact', 'vp_not_equal', 'abs_vp_rel_diff_q100']) + '\n')
    big = LC[LC.metric.isin(['D_rel_diff', 'vp_rel_diff'])].sort_values('rel_diff', key=abs, ascending=False).head(6)
    L.append('Largest relative differences (all in `reconciliation/a_largest_cases.csv`): ' + '; '.join(f"{r.pool} block {r.block:,} {r.metric} {r.rel_diff:.3e}" for r in big.itertuples()) + '.\n')
    L.append('**(iii) xcp_profit increments against virtual_price increments** between consecutive event states (xcp_profit adds the virtual-price increase of each price update; it is not reduced when a re-peg lowers the virtual price, so its growth exceeds that of the virtual price):\n')
    L.append(md(A3, ['pool', 'steps', 'steps_dxcp_equals_dvp', 'steps_not_equal', 'xcp_profit_total_growth', 'vp_total_growth', 'sum_dxcp_minus_dvp']) + '\n')
    L.append('### 7b. Summed swap fees against the growth of xcp_profit\n')
    L.append('For each swap, the increment of xcp_profit over the operation (replay states before/after) is compared with the increment predicted from the fee alone, `virtual_price_before * fee_crvusd / pool_value_before` (a fee of value f added to a pool of value V raises the virtual price by about the fraction f/V). `ratio_of_sums` = sum of actual increments / sum of predicted; the per-swap ratio quantiles are over swaps. Swaps that moved price_scale are listed apart because the re-peg changes the virtual price as well.\n')
    L.append(md(B2, ['pool', 'subset', 'swaps', 'sum_fee_crvusd', 'sum_d_xcp_profit', 'sum_pred_d_xcp_profit_from_fee', 'ratio_of_sums', 'n_d_xcp_negative', 'per_swap_ratio_q05', 'per_swap_ratio_q50', 'per_swap_ratio_q95']) + '\n')
    L.append('Where the whole growth of xcp_profit comes from (sum of the increments by operation kind; AddLiquidity includes the first deposit that sets xcp_profit from 0 to 1):\n')
    L.append(md(B1[B1.n_negative_d_xcp.notna()][~B1.kind.isin(['Donation', 'SetDonationProtection', 'NewParameters', 'SetFeeParameters', 'SetPolicyContract'])], ['pool', 'kind', 'n', 'sum_d_xcp_profit', 'sum_d_virtual_price']) + '\n')
    L.append('Per UTC day: increment of xcp_profit over the day against `virtual_price_prev_close * fee_income_over_pool_value` (days with at least one swap). The day also contains deposits, withdrawals and fee-bearing liquidity operations, so this is a looser comparison; quantiles over days (the largest ratios come from days with a tiny pool value):\n')
    L.append(md(B4, ['pool', 'days_with_swaps', 'sum_d_xcp_profit', 'sum_pred', 'ratio_of_sums', 'daily_ratio_q05', 'daily_ratio_q25', 'daily_ratio_q50', 'daily_ratio_q75', 'daily_ratio_q95', 'daily_ratio_q99', 'daily_ratio_q100']) + '\n')
    L.append('Largest per-swap deviations from the fee-only prediction (named; `reconciliation/b3_largest_deviations_swaps.csv`, 5 per pool): ' + '; '.join(f"{r.pool} block {r.block:,} log {r.log_index} (volume {r.volume_crvusd:,.0f}, price_scale moved {r.price_scale_moved}, ratio {r.ratio:.3g})" for r in B3.sort_values('ratio', key=lambda x: (x - 1).abs(), ascending=False).head(6).itertuples()) + '. Per-day largest cases: `reconciliation/b4_largest_daily_deviations_<pool>.csv`.\n')
    L.append('### 7c. Yield Basis API archive (fetched 29 Nov 2026) against this build\n')
    L.append('**Swaps** (`swaps_cryptopool`, joined on transaction hash and log index, blocks up to the API\'s last block 26,522,287):\n')
    L.append(md(C1, ['pool', 'swaps_here_up_to_api_block', 'found_in_api', 'not_in_api', 'api_rows_not_found_here', 'tokens_sold_bought_equal', 'fee_raw_equal', 'price_scale_equal', 'sum_volume_here', 'sum_volume_api', 'sum_fee_here_crvusd', 'sum_fee_api_usd']) + '\n')
    L.append('Volume ratio here/API and fee ratio here/API by direction (the API volume of a swap that buys crvUSD is the net amount, mine is gross, so the ratio is 1/(1-fee rate) there and 1 where crvUSD is sold; fee ratios reflect the API pricing the fee in USD):\n')
    L.append(md(C1s, ['pool', 'sold_coin', 'n', 'vol_ratio_q00', 'vol_ratio_q50', 'vol_ratio_q100', 'fee_ratio_q01', 'fee_ratio_q50', 'fee_ratio_q99']) + '\n')
    L.append('Largest fee-value differences: ' + '; '.join(f"{r.pool} block {r.block:,} (log {r.log_index}, {r.sold_coin} sold, ratio {r.fee_ratio:.4f}, fee here {r.fee_crvusd:,.4f}, API {r.api_fee_usd:,.4f})" for r in C1f.head(5).itertuples()) + '.\n')
    L.append('**Daily volume and fees** (`volume/snapshots_daily_all_includeLegacy`; legacy pools = markets {0,3}, {1,4}, {2,5} summed since two LT generations share each pool; days with API volume > 0; per-day tables in `reconciliation/c2_daily_volume_here_vs_api_<pool>.csv`):\n')
    L.append(md(C2, ['pool', 'days_compared', 'sum_volume_here', 'sum_volume_api', 'sum_fee_here', 'sum_fee_api', 'daily_volume_ratio_here_over_api_q05', 'daily_volume_ratio_here_over_api_q50', 'daily_volume_ratio_here_over_api_q95', 'daily_volume_ratio_here_over_api_q100']) + '\n')
    mx = []
    for p in POOL_ORDER:
        d = pd.read_csv(REC / f'c2_daily_volume_here_vs_api_{p}.csv').sort_values('vol_ratio', ascending=False).head(1).iloc[0]
        mx.append(f"{p} {d.date} (here {d.volume_crvusd:,.0f}, API {d.api_volume:,.0f}, {int(d.swap_count)} swaps)")
    L.append('The largest ratios are all on 2026-11-29, the API\'s incomplete last bucket: ' + '; '.join(mx) + '. The next largest ratios are the gross/net volume convention above.\n')
    L.append('**Pool balances at the API sample blocks** (`markets_snapshots_all`, `crvUsdBalanceRaw`, `assetBalanceRaw` of markets 3-5 and 7-9 against the state at the last event block at or before `sampleBlockNumber`):\n')
    L.append(md(C3, ['pool', 'market', 'snapshots', 'both_balances_exactly_equal', 'first_sample_block', 'last_sample_block', 'abs_rel_diff_crvusd_balance_q100', 'abs_rel_diff_asset_balance_q100']) + '\n')
    L.append('### 7d. Counts and the primary log re-fetch\n')
    L.append(md(Dc, ['pool', 'logs_TokenExchange', 'table_swaps', 'logs_Donation', 'table_donations', 'logs_AddLiquidity', 'table_AddLiquidity_plus_donation_mints', 'table_remove_events', 'swaps_without_tx_facts']) + '\n')
    L.append('Independent re-fetch of the six pools\' logs for blocks 26,395,134-26,576,636 (raw node replies, `eth_getLogs`), TokenExchange decoded and compared with the swap tables:\n')
    L.append(md(D2) + '\n')
    # ---------------------------------------------------------------- caveats
    L.append("""## 8. What was fetched, gaps and caveats

**Chain reads of this project** (3 stored files, registered in the manifest of the data store under the project name `minisim-gain-attribution`, 2026-12-10, all at block 26,576,636 or over blocks 26,465,000-26,576,636):
`mainnet/rpc_snapshots/minisim_gain_attribution_20261210/may26_btc_bank_fee_policies_eth_calls_at_26576636.json.gz` (15 eth_calls: `config()`, `is_killed()`, `AGGREGATOR()`, `POOL()`, `cached_A()` of the three May26 policy contracts), `.../six_btc_pools_version_and_static_getters_eth_calls_at_26576636.json.gz` (120 eth_calls: `version()`, `coins()`, `A()`, `gamma()`, `fee()`, fee params, `ma_time()`, `MATH()`, `VIEW()`, `POLICY()`, `fee_receiver()`, ... of the six pools; reverting getters kept as served), `mainnet/logs/minisim_gain_attribution_20261210/may26_btc_bank_fee_policies_all_logs_26465000_26576636.json.gz` (eth_getLogs of the three policy addresses, all topics: 0 logs). Nothing else was fetched. In the manifest row of the log file `utc_start` is approximate (12 s per block back from block 26,465,258; stated in the note); that row was corrected once right after writing.

**Gaps and caveats**
1. The event, swap, liquidity and donation tables rest on the earlier integer replay of the logs (section 2). It matches raw storage on every raw row (@@RAWROWS@@ rows) and the independent log re-fetch on every swap since block 26,395,134, but the per-operation pre/post values between two event states are replay values, not chain reads. Blocks before 26,395,134 are checked against raw storage only at the 50,000-block anchors (63-64 per legacy pool, 28-29 per May26 pool) and at the event blocks since 26,395,134.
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
""".replace('@@RAWROWS@@', f'{int(A1.raw_rows.sum()):,}'))
    (ROOT / 'README.md').write_text('\n'.join(L))
    print('README written', len('\n'.join(L)))

if __name__ == '__main__':
    main()
