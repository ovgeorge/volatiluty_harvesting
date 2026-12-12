"""Reconciliation tables (no verdicts): written to onchain/reconciliation/*.csv and reconciliation/summary.md.

(a) event-state table vs raw storage; virtual_price / D / xcp_profit recomputed from balances, D, supply
(b) summed swap fees vs growth of xcp_profit (per operation, by operation kind, per day)
(c) Yield Basis public API archive vs this on-chain build (swaps, daily volume, pool balances at API sample blocks)
(d) log counts per event kind vs table row counts
"""
import sys, glob
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from common import *

OUT = ROOT / 'reconciliation'; OUT.mkdir(exist_ok=True)
APID = DS / 'yieldbasis/api_responses'
QS = [0, .01, .05, .25, .5, .75, .95, .99, 1]
MD = []

def qtab(x, name):
    x = pd.Series(x).dropna()
    if not len(x): return {}
    q = x.quantile(QS)
    return {f'{name}_q{int(k*100):02d}': float(v) for k, v in q.items()}

def newton_invariant(amp, x):
    total = sum(x)
    if total == 0: return 0
    d, ann = total, amp * 2
    for _ in range(255):
        product = d * d // x[0] * d // x[1] // 4
        prev = d
        d = (ann * total // 10000 + 2 * product) * d // ((ann - 10000) * d // 10000 + 3 * product)
        if abs(d - prev) <= 1: return d
    return None

# ------------------------------------------------------------------ (a)
V3_SLOT = {1: 'price_scale', 2: 'price_oracle', 3: 'last_prices', 4: 'last_timestamp', 5: 'initial_A_gamma', 6: 'initial_A_gamma_time',
           7: 'future_A_gamma', 8: 'future_A_gamma_time', 9: 'donation_shares', 10: 'donation_shares_max_ratio', 11: 'donation_duration',
           12: 'last_donation_release_ts', 13: 'donation_protection_expiry_ts', 14: 'donation_protection_period', 15: 'donation_protection_lp_threshold',
           16: 'donation_protection_extension_remainder', 21: 'D', 22: 'xcp_profit', 23: 'lp_xcp_profit', 24: 'virtual_price',
           25: 'packed_rebalancing_params', 26: 'packed_fee_params', 27: 'reserved_profit_fraction', 28: 'admin_fee',
           29: 'last_admin_fee_claim_timestamp', 32: 'totalSupply'}
V21_SLOT = {2: 'price_scale', 3: 'price_oracle', 4: 'last_prices', 5: 'last_timestamp', 6: 'initial_A_gamma', 7: 'initial_A_gamma_time', 8: 'future_A_gamma',
            9: 'future_A_gamma_time', 10: 'donation_shares', 11: 'donation_shares_max_ratio', 12: 'donation_duration', 13: 'last_donation_release_ts',
            14: 'donation_protection_expiry_ts', 15: 'donation_protection_period', 16: 'donation_protection_lp_threshold', 17: 'balance0', 18: 'balance1',
            19: 'D', 20: 'xcp_profit', 21: 'xcp_profit_a', 22: 'virtual_price', 23: 'packed_rebalancing_params', 24: 'packed_fee_params',
            25: 'admin_fee', 26: 'last_admin_fee_claim_timestamp', 29: 'totalSupply', 0: 'slot0_MATH', 1: 'slot1_VIEW'}

def check_raw(p):
    cfg = POOLS[p]; legacy = cfg['version'] == 'v21'
    s, vecs, extras = load_states(p)
    raw = pd.read_parquet(RAW_STATE_DIR / f"raw_storage_slots_{cfg['pid']}_{'23450000' if legacy else '25150000'}_26576636.parquet")
    blocks = s.block.values
    rows = []; field_mis = {}
    for r in raw.itertuples():
        slots = [int(x, 16) for x in json.loads(r.slots_hex_json)]
        i = int(np.searchsorted(blocks, r.block, side='right') - 1)
        if i < 0:
            rows.append(dict(pool=p, block=r.block, kind=r.kind, state_block=None, n_fields=0, n_mismatch=0)); continue
        v, e = vecs[i], extras[i]
        mism = []
        if legacy:
            for k, name in V21_SLOT.items():
                if slots[k] != v[k]: mism.append(name)
        else:
            for k, name in V3_SLOT.items():
                sv = e[name]
                if slots[k] != sv: mism.append(name)
            if slots[17] != e['balances'][0] or slots[18] != e['balances'][1]: mism.append('balances')
            if slots[19] != e['admin_balances'][0] or slots[20] != e['admin_balances'][1]: mism.append('admin_balances')
            pa = e['policy']['address'] if e.get('policy') else '0x' + '0' * 40
            if slots[0] != int(pa, 16): mism.append('policy_slot0')
        for m in mism: field_mis[m] = field_mis.get(m, 0) + 1
        rows.append(dict(pool=p, block=int(r.block), kind=r.kind, state_block=int(blocks[i]), same_block=bool(blocks[i] == r.block),
                         n_fields=len(V21_SLOT) if legacy else len(V3_SLOT) + 4, n_mismatch=len(mism), mismatching_fields='|'.join(mism)))
    return pd.DataFrame(rows), field_mis

def recompute(p):
    cfg = POOLS[p]; dec = cfg['dec']; legacy = cfg['version'] == 'v21'
    s, vecs, extras = load_states(p)
    rows = []
    for i, v in enumerate(vecs):
        ts = int(s.timestamp.iloc[i]); sup = v[29]
        if sup == 0 or v[17] == 0 or v[18] == 0: continue
        xp = [v[17], v[18] * 10 ** (18 - dec) * v[2] // WAD]
        amp = amplification(v, ts)
        D_re = newton_invariant(amp, xp)
        xcp = v[19] * WAD // 2 // isqrt(WAD * v[2]); vp_re = WAD * xcp // sup
        rows.append(dict(pool=p, block=int(s.block.iloc[i]), D=v[19], D_re=D_re, vp=v[22], vp_re=vp_re, xcp_profit=v[20]))
    d = pd.DataFrame(rows)
    d['D_rel_diff'] = (d.D_re.astype(float) - d.D.astype(float)) / d.D.astype(float)
    d['vp_rel_diff'] = (d.vp_re.astype(float) - d.vp.astype(float)) / d.vp.astype(float)
    d['vp_diff_wei'] = (d.vp_re - d.vp).astype(float)
    dvp = d.vp.astype(float).diff(); dxp = d.xcp_profit.astype(float).diff()
    d['d_xcp_minus_d_vp'] = dxp - dvp
    return d

# ------------------------------------------------------------------ (b)
def fee_vs_xcp(p):
    cfg = POOLS[p]
    ol = pd.read_parquet(WORK / f'{p}_ops_light.parquet'); sw = pd.read_parquet(ROOT / f'{p}_swaps.parquet')
    ol['dxcp'] = (ol.xcp_post - ol.xcp_pre) / 1e18
    ol['dvp'] = (ol.vp_post - ol.vp_pre) / 1e18
    tot = ol.groupby('kind').agg(n=('dxcp', 'size'), sum_d_xcp_profit=('dxcp', 'sum'), sum_d_virtual_price=('dvp', 'sum'),
                                 n_negative_d_xcp=('dxcp', lambda x: int((x < -1e-18).sum())), sum_negative_d_xcp=('dxcp', lambda x: float(x[x < 0].sum()))).reset_index()
    tot.insert(0, 'pool', p)
    s = sw.copy()
    s['dxcp'] = s.xcp_profit_after - s.xcp_profit_before
    s['dvp_rel'] = (s.virtual_price_after - s.virtual_price_before) / s.virtual_price_before
    s['fee_share'] = s.fee_crvusd / s.pool_value_before_crvusd
    s['pred_dxcp'] = s.virtual_price_before * s.fee_share
    s['ratio'] = s.dxcp / s.pred_dxcp
    return tot, s


def check_refetch(TOPX):
    """(d2) primary re-fetch of the six pools' logs, blocks 26,395,134-26,576,636: exact comparison with the swap/donation tables."""
    import gzip
    d = json.load(gzip.open(DS / 'ethereum/mainnet/pool_logs/yb_btc_pools_data_acquisition_20261207/six_btc_pools_all_logs_independent_refetch_26395134_26576636.json.gz', 'rt'))
    addr2pool = {c['address']: p for p, c in POOLS.items()}
    rows = []
    for l in d:
        if l['topics'][0] == TOPX['TokenExchange']:
            w = [int(l['data'][2 + 64 * i: 2 + 64 * (i + 1)], 16) for i in range(6)]
            rows.append(dict(pool=addr2pool[l['address']], block=int(l['blockNumber'], 16), tx_hash=l['transactionHash'], log_index=int(l['logIndex'], 16),
                             ts=int(l['blockTimestamp'], 16), sold_id=w[0], tokens_sold_raw=str(w[1]), bought_id=w[2], tokens_bought_raw=str(w[3]), fee_raw=str(w[4]), price_scale=w[5], buyer='0x' + l['topics'][1][-40:]))
    R = pd.DataFrame(rows)
    out = []
    for p in POOL_ORDER:
        sw = pd.read_parquet(ROOT / f'{p}_swaps.parquet'); sw = sw[sw.block >= 26_395_134]
        r = R[R.pool == p]
        m = sw.merge(r, on=['tx_hash', 'log_index'], how='outer', suffixes=('', '_refetch'), indicator=True)
        both = m[m._merge == 'both']
        out.append(dict(pool=p, swaps_in_table=len(sw), swaps_in_refetch=len(r), in_both=len(both), only_in_table=int((m._merge == 'left_only').sum()), only_in_refetch=int((m._merge == 'right_only').sum()),
                        amounts_fee_ids_equal=int(((both.tokens_sold_raw == both.tokens_sold_raw_refetch) & (both.tokens_bought_raw == both.tokens_bought_raw_refetch) & (both.fee_raw == both.fee_raw_refetch) & (both.sold_id == both.sold_id_refetch)).sum()),
                        emitted_price_scale_equal=int((both.price_scale_after_emitted * 1e18 - both.price_scale).abs().lt(both.price_scale * 1e-12).sum()),
                        timestamp_equal=int((both.timestamp == both.ts).sum()), buyer_equal=int((both.buyer == both.buyer_refetch).sum())))
    pd.DataFrame(out).to_csv(OUT / 'd2_primary_refetch_vs_swap_tables_26395134_26576636.csv', index=False)

def main():
    # (a1)
    res_raw = []; fm_all = []
    for p in POOL_ORDER:
        r, fm = check_raw(p); res_raw.append(r)
        for k, v in fm.items(): fm_all.append(dict(pool=p, field=k, rows_mismatching=v))
    R = pd.concat(res_raw); R.to_csv(OUT / 'a1_event_state_vs_raw_storage_rows.csv', index=False)
    A1 = R.groupby('pool').agg(raw_rows=('block', 'size'), rows_on_state_block=('same_block', 'sum'), rows_all_fields_equal=('n_mismatch', lambda x: int((x == 0).sum())),
                               rows_with_mismatch=('n_mismatch', lambda x: int((x > 0).sum())), max_fields_mismatching=('n_mismatch', 'max')).reset_index()
    A1.to_csv(OUT / 'a1_event_state_vs_raw_storage_summary.csv', index=False)
    pd.DataFrame(fm_all, columns=['pool', 'field', 'rows_mismatching']).to_csv(OUT / 'a1_event_state_vs_raw_storage_field_mismatches.csv', index=False)
    # (a2, a3)
    RC = []; a2 = []; a3 = []
    for p in POOL_ORDER:
        d = recompute(p); RC.append(d)
        a2.append(dict(pool=p, states=len(d), D_exact=int((d.D_re == d.D).sum()), D_not_equal=int((d.D_re != d.D).sum()),
                       vp_exact=int((d.vp_re == d.vp).sum()), vp_not_equal=int((d.vp_re != d.vp).sum()),
                       **qtab(d.D_rel_diff.abs(), 'abs_D_rel_diff'), **qtab(d.vp_rel_diff.abs(), 'abs_vp_rel_diff'), **qtab(d.vp_diff_wei, 'vp_diff_wei')))
        dd = d.d_xcp_minus_d_vp.dropna()
        a3.append(dict(pool=p, steps=len(dd), steps_dxcp_equals_dvp=int((dd == 0).sum()), steps_not_equal=int((dd != 0).sum()),
                       sum_dxcp_minus_dvp=float(dd.sum()) / 1e18,
                       xcp_profit_total_growth=float(d.xcp_profit.iloc[-1] - d.xcp_profit.iloc[0]) / 1e18, vp_total_growth=float(d.vp.iloc[-1] - d.vp.iloc[0]) / 1e18,
                       **qtab(dd / 1e18, 'dxcp_minus_dvp')))
    RC = pd.concat(RC)
    pd.DataFrame(a2).to_csv(OUT / 'a2_recomputed_D_and_virtual_price_vs_stored_summary.csv', index=False)
    pd.DataFrame(a3).to_csv(OUT / 'a3_xcp_profit_increment_vs_virtual_price_increment_summary.csv', index=False)
    # largest cases
    big = []
    for p, g in RC.groupby('pool'):
        for col in ['D_rel_diff', 'vp_rel_diff']:
            t = g.reindex(g[col].abs().sort_values(ascending=False).index).head(5)
            for r in t.itertuples():
                big.append(dict(pool=p, metric=col, block=r.block, stored=getattr(r, col.split('_')[0]), recomputed=getattr(r, col.split('_')[0] + '_re'), rel_diff=getattr(r, col)))
        t = g.reindex(g.d_xcp_minus_d_vp.abs().sort_values(ascending=False).index).head(5)
        for r in t.itertuples(): big.append(dict(pool=p, metric='d_xcp_profit_minus_d_virtual_price', block=r.block, rel_diff=r.d_xcp_minus_d_vp / 1e18))
    pd.DataFrame(big).to_csv(OUT / 'a_largest_cases.csv', index=False)
    # (b)
    tots = []; sw_all = []
    for p in POOL_ORDER:
        t, s = fee_vs_xcp(p); tots.append(t); sw_all.append(s)
    pd.concat(tots).to_csv(OUT / 'b1_sum_of_xcp_profit_change_by_operation_kind.csv', index=False)
    rows = []
    for p, s in zip(POOL_ORDER, sw_all):
        for name, g in [('all swaps', s), ('swaps with price_scale unchanged', s[~s.price_scale_moved]), ('swaps with price_scale moved', s[s.price_scale_moved])]:
            rows.append(dict(pool=p, subset=name, swaps=len(g), sum_fee_crvusd=g.fee_crvusd.sum(), sum_d_xcp_profit=g.dxcp.sum(), sum_pred_d_xcp_profit_from_fee=g.pred_dxcp.sum(),
                             ratio_of_sums=g.dxcp.sum() / g.pred_dxcp.sum() if g.pred_dxcp.sum() else np.nan, n_d_xcp_negative=int((g.dxcp < 0).sum()),
                             sum_d_xcp_negative=g.dxcp[g.dxcp < 0].sum(), **qtab(g.ratio.replace([np.inf, -np.inf], np.nan), 'per_swap_ratio')))
    pd.DataFrame(rows).to_csv(OUT / 'b2_swap_fee_vs_xcp_profit_change_by_pool.csv', index=False)
    SW = pd.concat(sw_all)
    SW['abs_dev'] = (SW.dxcp - SW.pred_dxcp).abs()
    SW.sort_values('abs_dev', ascending=False).groupby('pool').head(5)[['pool', 'block', 'tx_hash', 'log_index', 'volume_crvusd', 'fee_crvusd', 'price_scale_moved', 'log_move_price_scale', 'dxcp', 'pred_dxcp', 'ratio']].to_csv(OUT / 'b3_largest_deviations_swaps.csv', index=False)
    # per day
    drows = []
    for p in POOL_ORDER:
        D = pd.read_parquet(ROOT / f'{p}_daily.parquet')
        D['d_xcp_profit'] = D.xcp_profit - D.xcp_profit_prev_close
        D['pred'] = D.virtual_price_prev_close * D.fee_income_over_pool_value
        g = D[D.swap_count > 0].copy(); g['ratio'] = g.d_xcp_profit / g.pred
        drows.append(dict(pool=p, days_with_swaps=len(g), sum_d_xcp_profit=g.d_xcp_profit.sum(), sum_pred=g.pred.sum(), ratio_of_sums=g.d_xcp_profit.sum() / g.pred.sum(),
                          days_d_xcp_negative=int((g.d_xcp_profit < 0).sum()), **qtab(g.ratio.replace([np.inf, -np.inf], np.nan), 'daily_ratio')))
        g['dev'] = (g.d_xcp_profit - g.pred)
        g.reindex(g.dev.abs().sort_values(ascending=False).index).head(5)[['pool', 'date', 'swap_count', 'volume_crvusd', 'fee_income_crvusd', 'd_xcp_profit', 'pred', 'sum_abs_log_move_price_scale', 'donations_crvusd', 'lp_deposits_crvusd', 'lp_withdrawals_crvusd']].to_csv(OUT / f'b4_largest_daily_deviations_{p}.csv', index=False)
    pd.DataFrame(drows).to_csv(OUT / 'b4_daily_xcp_profit_change_vs_fee_income.csv', index=False)
    # (d) counts
    cnt = []
    U = pd.read_parquet(F1 / 'pool_logs_union_all_topics.parquet', columns=['pool', 'topics'])
    U['t0'] = U.topics.str.split('|').str[0]
    from Crypto.Hash import keccak
    def topic(sig):
        k = keccak.new(digest_bits=256); k.update(sig.encode()); return '0x' + k.hexdigest()
    TOP = {'TokenExchange': topic('TokenExchange(address,uint256,uint256,uint256,uint256,uint256,uint256)'),
           'AddLiquidity': topic('AddLiquidity(address,address,uint256[2],uint256,uint256,uint256)'),
           'RemoveLiquidity': topic('RemoveLiquidity(address,uint256[2],uint256)'), 'Donation': topic('Donation(address,uint256[2])')}
    for p in POOL_ORDER:
        sw = pd.read_parquet(ROOT / f'{p}_swaps.parquet'); dn = pd.read_parquet(ROOT / f'{p}_donations.parquet'); lq = pd.read_parquet(ROOT / f'{p}_liquidity.parquet')
        u = U[U.pool == p].t0.value_counts()
        cnt.append(dict(pool=p, logs_TokenExchange=int(u.get(TOP['TokenExchange'], 0)), table_swaps=len(sw), logs_Donation=int(u.get(TOP['Donation'], 0)), table_donations=len(dn),
                        logs_AddLiquidity=int(u.get(TOP['AddLiquidity'], 0)), table_AddLiquidity_plus_donation_mints=int((lq.kind == 'AddLiquidity').sum()) + len(dn),
                        logs_RemoveLiquidity_all_kinds=None, table_remove_events=int((lq.kind != 'AddLiquidity').sum()),
                        swaps_without_tx_facts=int(sw.tx_from.isna().sum())))
    pd.DataFrame(cnt).to_csv(OUT / 'd_log_counts_vs_table_rows.csv', index=False)
    check_refetch(TOP)
    SW.to_parquet(WORK / 'swaps_with_xcp_check.parquet', index=False)

    # (c1) API swaps
    api = []
    for f in sorted(glob.glob(str(APID / 'swaps_cryptopool/*.json'))):
        api += json.load(open(f))['data']
    A = pd.DataFrame(api); A['log_index'] = A.logIndex.astype(int)
    addr2pool = {c['address']: p for p, c in POOLS.items()}
    A['pool'] = A.poolAddress.map(addr2pool)
    A6 = A[A.pool.notna()].copy()
    A6['api_volume'] = A6.volumeUsdRaw.astype(float) / 1e18; A6['api_fee_usd'] = A6.feeUsdRaw.astype(float) / 1e18
    A6['api_price_scale'] = A6.priceScaleRaw.astype(float) / 1e18
    SWm = SW.merge(A6[['transactionHash', 'log_index', 'pool', 'marketId', 'api_volume', 'api_fee_usd', 'api_price_scale', 'tokensSold', 'tokensBought', 'feeRaw']],
                   left_on=['tx_hash', 'log_index', 'pool'], right_on=['transactionHash', 'log_index', 'pool'], how='left')
    api_max = int(A.blockNumber.max())
    SWm = SWm[SWm.block <= api_max]
    SWm['in_api'] = SWm.transactionHash.notna()
    SWm['tokens_equal'] = (SWm.tokens_sold_raw == SWm.tokensSold) & (SWm.tokens_bought_raw == SWm.tokensBought)
    SWm['fee_raw_equal'] = SWm.fee_raw == SWm.feeRaw
    SWm['vol_ratio'] = SWm.volume_crvusd / SWm.api_volume
    SWm['fee_ratio'] = SWm.fee_crvusd / SWm.api_fee_usd
    SWm['scale_equal'] = (SWm.price_scale_after_emitted - SWm.api_price_scale).abs() < 1e-9 * SWm.api_price_scale
    mine_keys = set(zip(SW.tx_hash, SW.log_index, SW.pool))
    api_not_mine = A6[(A6.blockNumber >= SW.block.min())]
    api_not_mine = api_not_mine[[(t, l, p) not in mine_keys for t, l, p in zip(api_not_mine.transactionHash, api_not_mine.log_index, api_not_mine.pool)]]
    rows = []
    for p, g in SWm.groupby('pool'):
        gi = g[g.in_api]
        rows.append(dict(pool=p, api_max_block=api_max, swaps_here_up_to_api_block=len(g), found_in_api=len(gi), not_in_api=len(g) - len(gi),
                         api_rows_not_found_here=int((api_not_mine.pool == p).sum()), tokens_sold_bought_equal=int(gi.tokens_equal.sum()), fee_raw_equal=int(gi.fee_raw_equal.sum()),
                         price_scale_equal=int(gi.scale_equal.sum()), volume_equal_rel_1e9=int(((gi.vol_ratio - 1).abs() < 1e-9).sum()),
                         sum_volume_here=float(gi.volume_crvusd.sum()), sum_volume_api=float(gi.api_volume.sum()),
                         sum_fee_here_crvusd=float(gi.fee_crvusd.sum()), sum_fee_api_usd=float(gi.api_fee_usd.sum()),
                         **qtab(gi.vol_ratio, 'volume_ratio_here_over_api'), **qtab(gi.fee_ratio.replace([np.inf, -np.inf], np.nan), 'fee_ratio_here_over_api')))
    pd.DataFrame(rows).to_csv(OUT / 'c1_api_swaps_vs_here.csv', index=False)
    gi = SWm[SWm.in_api]
    gi.reindex((gi.vol_ratio - 1).abs().sort_values(ascending=False).index).head(15)[['pool', 'block', 'tx_hash', 'log_index', 'sold_coin', 'volume_crvusd', 'api_volume', 'vol_ratio', 'fee_crvusd', 'api_fee_usd', 'fee_ratio']].to_csv(OUT / 'c1_largest_volume_differences.csv', index=False)
    gi.reindex((gi.fee_ratio - 1).abs().sort_values(ascending=False).index).head(15)[['pool', 'block', 'tx_hash', 'log_index', 'sold_coin', 'volume_crvusd', 'fee_crvusd', 'api_fee_usd', 'fee_ratio', 'fee_raw']].to_csv(OUT / 'c1_largest_fee_differences.csv', index=False)
    # by direction
    gi.groupby(['pool', 'sold_coin']).apply(lambda g: pd.Series(dict(n=len(g), **qtab(g.vol_ratio, 'vol_ratio'), **qtab(g.fee_ratio.replace([np.inf, -np.inf], np.nan), 'fee_ratio')))).reset_index().to_csv(OUT / 'c1_ratios_by_sold_coin.csv', index=False)

    # (c2) API daily volume
    vol = pd.DataFrame(json.load(open(APID / 'volume/snapshots_daily_all_includeLegacy.json'))['data'])
    vol['date'] = pd.to_datetime(vol.bucketStart.astype(int), unit='s', utc=True).dt.strftime('%Y-%m-%d')
    vol['api_volume'] = vol.swapVolumeUsdRaw.astype(float) / 1e18; vol['api_fees'] = vol.swapFeesUsdRaw.astype(float) / 1e18
    MK = {'wbtc_v21': ['0', '3'], 'cbbtc_v21': ['1', '4'], 'tbtc_v21': ['2', '5'], 'wbtc_v3': ['7'], 'cbbtc_v3': ['8'], 'tbtc_v3': ['9']}
    rows = []
    for p in POOL_ORDER:
        D = pd.read_parquet(ROOT / f'{p}_daily.parquet')
        a = vol[vol.marketId.isin(MK[p])].groupby('date')[['api_volume', 'api_fees']].sum()
        m = D.set_index('date')[['volume_crvusd', 'fee_income_crvusd', 'swap_count']].join(a, how='inner')
        m['vol_ratio'] = m.volume_crvusd / m.api_volume; m['fee_ratio'] = m.fee_income_crvusd / m.api_fees
        m = m[m.api_volume > 0]
        m.reset_index().to_csv(OUT / f'c2_daily_volume_here_vs_api_{p}.csv', index=False)
        rows.append(dict(pool=p, days_compared=len(m), first_day=m.index.min(), last_day=m.index.max(), sum_volume_here=m.volume_crvusd.sum(), sum_volume_api=m.api_volume.sum(),
                         sum_fee_here=m.fee_income_crvusd.sum(), sum_fee_api=m.api_fees.sum(), **qtab(m.vol_ratio, 'daily_volume_ratio_here_over_api'), **qtab(m.fee_ratio, 'daily_fee_ratio_here_over_api')))
    pd.DataFrame(rows).to_csv(OUT / 'c2_daily_volume_summary.csv', index=False)

    # (c3) API balances at sample blocks vs here
    mk = pd.DataFrame(json.load(open(APID / 'markets_snapshots_all/daily_all_includeLegacy.json'))['data'])
    mk = mk[mk.crvUsdBalanceRaw.notna()]
    MK1 = {'3': 'wbtc_v21', '4': 'cbbtc_v21', '5': 'tbtc_v21', '7': 'wbtc_v3', '8': 'cbbtc_v3', '9': 'tbtc_v3'}
    rows = []
    for mid, p in MK1.items():
        ev = pd.read_parquet(ROOT / f'{p}_events.parquet'); g = mk[mk.marketId == mid].copy()
        g['i'] = np.searchsorted(ev.block.values, g.sampleBlockNumber.values, side='right') - 1
        g = g[g.i >= 0]
        e = ev.iloc[g.i.values]
        g['b0_here'] = e.bal_crvusd.values; g['b1_here'] = e.bal_asset.values
        g['b0_api'] = g.crvUsdBalanceRaw.astype(float) / 1e18; g['b1_api'] = g.assetBalanceRaw.astype(float) / 10 ** POOLS[p]['dec']
        g['b0_exact'] = (g.crvUsdBalanceRaw.astype(object) == e.bal_crvusd_raw.values); g['b1_exact'] = (g.assetBalanceRaw.astype(object) == e.bal_asset_raw.values)
        g['rel0'] = g.b0_here / g.b0_api - 1; g['rel1'] = g.b1_here / g.b1_api - 1
        g['pool'] = p; g['state_block'] = e.block.values
        g[['pool', 'marketId', 'sampleBlockNumber', 'state_block', 'b0_api', 'b0_here', 'b1_api', 'b1_here', 'b0_exact', 'b1_exact', 'rel0', 'rel1']].to_csv(OUT / f'c3_pool_balances_at_api_sample_blocks_{p}.csv', index=False)
        rows.append(dict(pool=p, market=mid, snapshots=len(g), both_balances_exactly_equal=int((g.b0_exact & g.b1_exact).sum()),
                         first_sample_block=int(g.sampleBlockNumber.min()), last_sample_block=int(g.sampleBlockNumber.max()),
                         **qtab(g.rel0.abs(), 'abs_rel_diff_crvusd_balance'), **qtab(g.rel1.abs(), 'abs_rel_diff_asset_balance')))
    pd.DataFrame(rows).to_csv(OUT / 'c3_pool_balances_vs_api_summary.csv', index=False)
    print('done')

if __name__ == '__main__':
    main()
