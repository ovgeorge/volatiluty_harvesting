"""Per-transaction facts for every swap of the six pools, from stored transactions and receipt logs.

Writes work/tx_facts.parquet (one row per swap transaction hash). Facts only, no classification:
  tx_from, tx_to, input_selector, tx_index, n_receipt_logs,
  n_swap_events_other_venues  = receipt logs with a named swap-event topic0 emitted by an address that is not one of the six pools,
  n_other_swap_emitters       = distinct such addresses,
  other_swap_kinds            = '|'-joined names of the swap-event signatures seen there (uniswap_v2, uniswap_v3, ...),
  n_swaps_six_pools           = TokenExchange logs of the six pools in the transaction,
  n_cow_trade_events          = CoW GPv2Settlement Trade logs,
  n_receipt_logs_from_yb_lt / _levamm = receipt logs emitted by any of the nine Yield Basis LT / LevAMM contracts (verified_addresses.csv).
The named signature set is fixed below; it is not an exhaustive list of exchanges.
"""
import sys, glob
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from common import *
from Crypto.Hash import keccak

def topic(sig):
    k = keccak.new(digest_bits=256); k.update(sig.encode()); return '0x' + k.hexdigest()

SIGS = {
 'uniswap_v2': 'Swap(address,uint256,uint256,uint256,uint256,address)',
 'uniswap_v3': 'Swap(address,address,int256,int256,uint160,uint128,int24)',
 'uniswap_v4': 'Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)',
 'curve_stable_tokenexchange': 'TokenExchange(address,int128,uint256,int128,uint256)',
 'curve_crypto_tokenexchange_5': 'TokenExchange(address,uint256,uint256,uint256,uint256)',
 'curve_ng_tokenexchange_7': 'TokenExchange(address,uint256,uint256,uint256,uint256,uint256,uint256)',
 'curve_tokenexchange_underlying': 'TokenExchangeUnderlying(address,int128,uint256,int128,uint256)',
 'balancer_v2': 'Swap(bytes32,address,address,uint256,uint256)',
 'cow_trade': 'Trade(address,address,address,uint256,uint256,uint256,bytes)',
}
T2N = {topic(v): k for k, v in SIGS.items()}
POOL_ADDR = {c['address'] for c in POOLS.values()}
_v = pd.read_csv(ACQ / 'tables/verified_addresses.csv')
LT_ADDR = set(_v.LT.str.lower()); LEV_ADDR = set(_v.LevAMM.str.lower())

def main():
    hashes = set()
    for p in POOLS:
        o = load_ops(p)
        hashes |= set(o.loc[o.kind == 'TokenExchange', 'transaction_hash'])
    print('swap tx', len(hashes), flush=True)
    # transactions
    tx = []
    for d in ['yb_pools_full_life_swap_txs_20261207', 'yb_v3_pools_population_stage3_20261207']:
        for f in sorted(glob.glob(str(DS / f'ethereum/mainnet/transactions/{d}/transactions_shard*.parquet'))):
            t = pd.read_parquet(f, columns=['transaction_hash', 'block_number', 'transaction_index', 'from', 'to', 'input_selector'])
            tx.append(t[t.transaction_hash.isin(hashes)])
    tx = pd.concat(tx).drop_duplicates('transaction_hash').rename(columns={'from': 'tx_from', 'to': 'tx_to', 'transaction_index': 'tx_index'})
    print('tx rows', len(tx), 'missing', len(hashes - set(tx.transaction_hash)), flush=True)
    # receipt logs
    agg = []
    for d in ['yb_pools_full_life_swap_txs_20261207', 'yb_v3_pools_population_stage3_20261207']:
        for f in sorted(glob.glob(str(DS / f'ethereum/mainnet/receipts/{d}/all_receipt_logs_shard*.parquet'))):
            r = pd.read_parquet(f, columns=['transaction_hash', 'address', 'topic0'])
            r = r[r.transaction_hash.isin(hashes)]
            r['kind'] = r.topic0.map(T2N)
            n_logs = r.groupby('transaction_hash').size().rename('n_receipt_logs')
            sw = r[r.kind.notna()]
            ours = sw[sw.address.isin(POOL_ADDR) & (sw.kind == 'curve_ng_tokenexchange_7')].groupby('transaction_hash').size().rename('n_swaps_six_pools')
            oth = sw[~sw.address.isin(POOL_ADDR) & (sw.kind != 'cow_trade')]
            n_oth = oth.groupby('transaction_hash').size().rename('n_swap_events_other_venues')
            n_em = oth.groupby('transaction_hash').address.nunique().rename('n_other_swap_emitters')
            kinds = oth.groupby('transaction_hash').kind.agg(lambda x: '|'.join(sorted(set(x)))).rename('other_swap_kinds')
            cow = sw[sw.kind == 'cow_trade'].groupby('transaction_hash').size().rename('n_cow_trade_events')
            n_lt = r[r.address.isin(LT_ADDR)].groupby('transaction_hash').size().rename('n_receipt_logs_from_yb_lt')
            n_lev = r[r.address.isin(LEV_ADDR)].groupby('transaction_hash').size().rename('n_receipt_logs_from_yb_levamm')
            agg.append(pd.concat([n_logs, ours, n_oth, n_em, kinds, cow, n_lt, n_lev], axis=1))
            print(f, len(r), flush=True)
    agg = pd.concat(agg)
    agg = agg[~agg.index.duplicated(keep='first')]
    out = tx.merge(agg, left_on='transaction_hash', right_index=True, how='left')
    for c in ['n_swaps_six_pools', 'n_swap_events_other_venues', 'n_other_swap_emitters', 'n_cow_trade_events', 'n_receipt_logs_from_yb_lt', 'n_receipt_logs_from_yb_levamm']:
        out[c] = out[c].fillna(0).astype(int)
    out['other_swap_kinds'] = out['other_swap_kinds'].fillna('')
    out.to_parquet(WORK / 'tx_facts.parquet', index=False)
    print(out.describe(include='all').T.head(20)); print('with receipts', out.n_receipt_logs.notna().sum())

if __name__ == '__main__':
    main()
