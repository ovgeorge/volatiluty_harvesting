"""Build, per pool: events, swaps, liquidity, donations, admin-claim tables (parquet) in onchain/.

Inputs: states_/operations_<pool>.parquet of btc-pools-data-acquisition-20261207/derived/f1 (decoded logs +
integer replay, equal to raw storage at every raw-storage row; see 05_reconcile.py), work/tx_facts.parquet.
Usage: python 02_build_pool_tables.py [pool ...]   (default: all six, in parallel)
"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from common import *
from concurrent.futures import ProcessPoolExecutor

LAST_KEYS = ['block', 'timestamp']
def F(l):
    return np.array([float(x) for x in l])
def S(x):  # exact integer -> string
    return str(int(x))

def levamm_lt_sets():
    v = pd.read_csv(ACQ / 'tables/verified_addresses.csv')
    return set(v.LevAMM.str.lower()), set(v.LT.str.lower()), v

def build(p):
    cfg = POOLS[p]; dec = cfg['dec']; legacy = cfg['version'] == 'v21'
    s, vecs, extras = load_states(p)
    o = load_ops(p)
    levamms, lts, _ = levamm_lt_sets()
    f = [json.loads(x) for x in o.fields_json]
    pre = [json.loads(x) for x in o.pre_state_json]
    post = [json.loads(x) for x in o.post_state_json]
    # ---------- light per-operation table (replayed pre/post vectors) ----------
    def ex(v, extra=None):
        return v
    od = pd.DataFrame(dict(
        block=o.block.values, timestamp=o.timestamp.values, log_index=o.log_index.values, tx=o.transaction_hash.values,
        kind=o.kind.values, replay_mode=o.replay_mode.values,
        ps_pre=F([a[2] for a in pre]), ps_post=F([a[2] for a in post]),
        orc_pre=F([a[3] for a in pre]), orc_post=F([a[3] for a in post]),
        lp_pre=F([a[4] for a in pre]), lp_post=F([a[4] for a in post]),
        vp_pre=F([a[22] for a in pre]), vp_post=F([a[22] for a in post]),
        xcp_pre=F([a[20] for a in pre]), xcp_post=F([a[20] for a in post]),
        D_pre=F([a[19] for a in pre]), D_post=F([a[19] for a in post]),
        sup_pre=F([a[29] for a in pre]), sup_post=F([a[29] for a in post]),
        b0_pre=F([a[17] for a in pre]), b1_pre=F([a[18] for a in pre]),
        b0_post=F([a[17] for a in post]), b1_post=F([a[18] for a in post]),
        ds_pre=F([a[10] for a in pre]), ds_post=F([a[10] for a in post])))
    od['fields'] = f
    # ---------- swaps ----------
    tf = pd.read_parquet(WORK / 'tx_facts.parquet').set_index('transaction_hash')
    sw = od[od.kind == 'TokenExchange'].copy()
    rows = []
    for r in sw.itertuples():
        x = r.fields
        sold, bought = int(x['sold_id']), int(x['bought_id'])
        ts_raw, tb_raw, fee_raw = int(x['tokens_sold']), int(x['tokens_bought']), int(x['fee'])
        d_sold = 18 if sold == 0 else dec; d_bought = 18 if bought == 0 else dec
        ps_b, ps_a = r.ps_pre / 1e18, r.ps_post / 1e18
        sold_u, bought_u, fee_u = ts_raw / 10**d_sold, tb_raw / 10**d_bought, fee_raw / 10**d_bought
        # crvUSD value of the swap: the crvUSD leg (sold amount, or bought amount plus fee)
        vol = sold_u if sold == 0 else bought_u + fee_u
        # fee asset is the bought coin: crvUSD if bought==0 else asset (valued at price_scale before the swap)
        fee_c = fee_u if bought == 0 else fee_u * ps_b
        rows.append(dict(
            pool=p, block=r.block, timestamp=r.timestamp, tx_hash=r.tx, log_index=r.log_index,
            buyer=x['buyer'].lower(), sold_id=sold, bought_id=bought,
            sold_coin='crvUSD' if sold == 0 else cfg['wrapper'], bought_coin='crvUSD' if bought == 0 else cfg['wrapper'],
            tokens_sold_raw=S(ts_raw), tokens_bought_raw=S(tb_raw), fee_raw=S(fee_raw),
            tokens_sold=sold_u, tokens_bought=bought_u, fee=fee_u,
            fee_rate=fee_raw / (tb_raw + fee_raw) if tb_raw + fee_raw else np.nan,
            price_scale_after_emitted=int(x['price_scale']) / 1e18,
            price_scale_before=ps_b, price_scale_after_replay=ps_a,
            last_prices_before=r.lp_pre / 1e18, last_prices_after=r.lp_post / 1e18,
            price_oracle_before=r.orc_pre / 1e18, price_oracle_after=r.orc_post / 1e18,
            volume_crvusd=vol, fee_crvusd=fee_c,
            pool_value_before_crvusd=r.b0_pre / 1e18 + r.b1_pre / 10**dec * ps_b,
            lp_supply_before=r.sup_pre / 1e18, virtual_price_before=r.vp_pre / 1e18, virtual_price_after=r.vp_post / 1e18,
            xcp_profit_before=r.xcp_pre / 1e18, xcp_profit_after=r.xcp_post / 1e18,
            donation_shares_before=r.ds_pre / 1e18, donation_shares_after=r.ds_post / 1e18,
            price_scale_moved=bool(r.ps_pre != r.ps_post),
            log_move_price_scale=float(np.log(r.ps_post / r.ps_pre)) if r.ps_pre and r.ps_post else np.nan,
            replay_mode=r.replay_mode))
    swaps = pd.DataFrame(rows)
    swaps['time'] = ts_utc(swaps.timestamp)
    swaps = swaps.merge(tf.drop(columns=['block_number']), left_on='tx_hash', right_index=True, how='left')
    swaps['buyer_is_yb_levamm'] = swaps.buyer.isin(levamms)
    swaps['buyer_is_yb_lt'] = swaps.buyer.isin(lts)
    swaps['buyer_is_tx_from'] = swaps.buyer == swaps.tx_from
    swaps['buyer_is_tx_to'] = swaps.buyer == swaps.tx_to
    swaps['tx_to_is_yb_levamm'] = swaps.tx_to.isin(levamms)
    swaps['tx_to_is_yb_lt'] = swaps.tx_to.isin(lts)
    swaps = swaps.rename(columns={'tx_index': 'tx_index_in_block'})
    cols = ['pool', 'block', 'time', 'timestamp', 'tx_hash', 'tx_index_in_block', 'log_index'] + \
           [c for c in swaps.columns if c not in ('pool', 'block', 'time', 'timestamp', 'tx_hash', 'tx_index_in_block', 'log_index')]
    swaps = swaps[cols]
    swaps.to_parquet(ROOT / f'{p}_swaps.parquet', index=False)

    # ---------- donations (Donation event + the AddLiquidity of the same transaction that mints its shares) ----------
    don_rows = []; add_is_don = np.zeros(len(od), bool)
    idx_don = np.where(od.kind.values == 'Donation')[0]
    for i in idx_don:
        r = od.iloc[i]; x = r.fields
        j = i + 1
        add = None
        while j < len(od) and od.tx.values[j] == r.tx:
            if od.kind.values[j] == 'AddLiquidity' and od.fields.values[j]['token_amounts'] == x['token_amounts']:
                add = j; break
            j += 1
        a0, a1 = int(x['token_amounts'][0]), int(x['token_amounts'][1])
        ps = r.ps_pre / 1e18
        val = a0 / 1e18 + a1 / 10**dec * ps
        d = dict(pool=p, block=int(r.block), timestamp=int(r.timestamp), tx_hash=r.tx, log_index=int(r.log_index),
                 donor=x['donor'].lower(), donor_is_yb_lt=x['donor'].lower() in lts,
                 amount_crvusd_raw=S(a0), amount_asset_raw=S(a1), amount_crvusd=a0 / 1e18, amount_asset=a1 / 10**dec,
                 price_scale_before=ps, value_crvusd=val, pool_value_before_crvusd=r.b0_pre / 1e18 + r.b1_pre / 10**dec * ps,
                 lp_supply_before=r.sup_pre / 1e18)
        if add is not None:
            ar = od.iloc[add]; add_is_don[add] = True
            d.update(paired_add_liquidity_log_index=int(ar.log_index), shares_minted=(ar.sup_post - ar.sup_pre) / 1e18,
                     donation_shares_delta=(ar.ds_post - ar.ds_pre) / 1e18, add_liquidity_fee_emitted_raw=S(ar.fields['fee']),
                     donation_shares_after=ar.ds_post / 1e18, lp_supply_after=ar.sup_post / 1e18,
                     virtual_price_before=ar.vp_pre / 1e18, virtual_price_after=ar.vp_post / 1e18)
        don_rows.append(d)
    dons = pd.DataFrame(don_rows); dons['time'] = ts_utc(dons.timestamp)
    dons.to_parquet(ROOT / f'{p}_donations.parquet', index=False)

    # ---------- liquidity ----------
    liq = []
    for i in np.where(od.kind.isin(['AddLiquidity', 'RemoveLiquidity', 'RemoveLiquidityOne', 'RemoveLiquidityImbalance']).values & ~add_is_don)[0]:
        r = od.iloc[i]; x = r.fields; k = r.kind; ps = r.ps_pre / 1e18
        d = dict(pool=p, block=int(r.block), timestamp=int(r.timestamp), tx_hash=r.tx, log_index=int(r.log_index), kind=k,
                 provider=x['provider'].lower(), provider_is_yb_lt=x['provider'].lower() in lts,
                 receiver=x.get('receiver', None), coin_index=x.get('coin_index', None))
        if k == 'RemoveLiquidityOne':
            ci = int(x['coin_index']); amt = int(x['coin_amount'])
            a0, a1 = (amt, 0) if ci == 0 else (0, amt)
            d['lp_tokens_burned_emitted'] = int(x['token_amount']) / 1e18
            d['fee_emitted_raw'] = S(x['approx_fee'])
        elif k == 'RemoveLiquidityImbalance':
            a0, a1 = map(int, x['token_amounts']); d['lp_tokens_burned_emitted'] = int(x['lp_token_amount']) / 1e18
            d['fee_emitted_raw'] = S(x['approx_fee'])
        else:
            a0, a1 = map(int, x['token_amounts']); d['fee_emitted_raw'] = S(x['fee']) if k == 'AddLiquidity' else None
        sign = 1 if k == 'AddLiquidity' else -1
        d.update(amount_crvusd_raw=S(a0), amount_asset_raw=S(a1), amount_crvusd=sign * a0 / 1e18, amount_asset=sign * a1 / 10**dec,
                 price_scale_before=ps, value_crvusd=sign * (a0 / 1e18 + a1 / 10**dec * ps),
                 lp_shares_delta=(r.sup_post - r.sup_pre) / 1e18, lp_supply_before=r.sup_pre / 1e18,
                 pool_value_before_crvusd=r.b0_pre / 1e18 + r.b1_pre / 10**dec * ps,
                 virtual_price_before=r.vp_pre / 1e18, virtual_price_after=r.vp_post / 1e18,
                 donation_shares_before=r.ds_pre / 1e18, donation_shares_after=r.ds_post / 1e18, replay_mode=r.replay_mode)
        liq.append(d)
    liq = pd.DataFrame(liq); liq['time'] = ts_utc(liq.timestamp)
    liq.to_parquet(ROOT / f'{p}_liquidity.parquet', index=False)

    # ---------- per-op light table for daily / reconciliation ----------
    od.drop(columns=['fields']).to_parquet(WORK / f'{p}_ops_light.parquet', index=False)

    # ---------- events (one row per state-changing block) ----------
    byblk = od.groupby('block')
    cnt = pd.DataFrame({
        'n_swaps': byblk.kind.apply(lambda k: int((k == 'TokenExchange').sum())),
        'n_add_liquidity': byblk.kind.apply(lambda k: int((k == 'AddLiquidity').sum())),
        'n_remove_liquidity': byblk.kind.apply(lambda k: int(k.str.startswith('RemoveLiquidity').sum())),
        'n_donation_events': byblk.kind.apply(lambda k: int((k == 'Donation').sum())),
        'n_param_events': byblk.kind.apply(lambda k: int(k.isin(['NewParameters', 'SetFeeParameters', 'SetPolicyContract', 'SetDonationProtection', 'SetDonationParameters', 'RampAgamma', 'StopRampA']).sum())),
    })
    last_fee = swaps.groupby('block').fee_rate.last().rename('fee_last_swap_in_block')
    ev = []
    for i in range(len(s)):
        v = vecs[i]; e = extras[i]; ts = int(s.timestamp.iloc[i]); b = int(s.block.iloc[i])
        sup = v[29]
        xp = [v[17], v[18] * 10 ** (18 - dec) * v[2] // WAD]
        packed_fee = v[24]; rp = v[23]
        d = dict(pool=p, block=b, timestamp=ts,
                 bal_crvusd=v[17] / 1e18, bal_asset=v[18] / 10**dec, bal_crvusd_raw=S(v[17]), bal_asset_raw=S(v[18]),
                 lp_supply=sup / 1e18, D=v[19] / 1e18, virtual_price=v[22] / 1e18, xcp_profit=v[20] / 1e18,
                 price_scale=v[2] / 1e18, price_oracle=v[3] / 1e18, last_prices=v[4] / 1e18, last_timestamp=v[5],
                 lp_supply_raw=S(sup), D_raw=S(v[19]), virtual_price_raw=S(v[22]), xcp_profit_raw=S(v[20]),
                 price_scale_raw=S(v[2]), price_oracle_raw=S(v[3]), last_prices_raw=S(v[4]),
                 A_stored=amplification(v, ts), A_ramp_future=v[8] >> 128, gamma_stored=v[8] & (2**128 - 1),
                 fee_mid_bp=(packed_fee >> 128) / 1e6, fee_out_bp=((packed_fee >> 64) & M64) / 1e6, fee_gamma=(packed_fee & M64) / 1e18,
                 fee_native_formula_bp=(fee_rate(packed_fee, xp) / 1e6) if xp[0] and xp[1] else np.nan,
                 allowed_extra_profit_or_step_min=(rp >> 128) / 1e18, adjustment_step_or_step_max=((rp >> 64) & M64) / 1e18,
                 ma_time_stored=rp & M64,
                 donation_shares=v[10] / 1e18, donation_shares_max_ratio=v[11] / 1e18, donation_duration_s=v[12],
                 last_donation_release_ts=v[13], donation_protection_expiry_ts=v[14],
                 donation_protection_period_s=v[15], donation_protection_lp_threshold=v[16] / 1e18,
                 donation_unlocked_shares=unlocked_shares(v[10], v[13], v[12], v[14], v[15], ts, True) / 1e18 if v[12] else 0.0,
                 donation_unlocked_shares_no_protection=unlocked_shares(v[10], v[13], v[12], v[14], v[15], ts, False) / 1e18 if v[12] else 0.0,
                 admin_fee=v[25] / 1e10, last_admin_fee_claim_timestamp=v[26])
        if legacy:
            d.update(xcp_profit_a=v[21] / 1e18, lp_xcp_profit=np.nan, reserved_profit_fraction=np.nan,
                     donation_protection_extension_remainder=np.nan, policy_address=None,
                     periphery_slot0=S(v[0]), periphery_slot1=S(v[1]))
        else:
            pol = e.get('policy')
            d.update(xcp_profit_a=np.nan, lp_xcp_profit=e['lp_xcp_profit'] / 1e18,
                     reserved_profit_fraction=e['reserved_profit_fraction'] / 1e10,
                     donation_protection_extension_remainder=e['donation_protection_extension_remainder'] / 1e18,
                     policy_address=(pol['address'] if pol else None), admin_fee=e['admin_fee'] / 1e10,
                     last_admin_fee_claim_timestamp=e['last_admin_fee_claim_timestamp'],
                     periphery_slot0=None, periphery_slot1=None)
        ev.append(d)
    ev = pd.DataFrame(ev)
    ev['time'] = ts_utc(ev.timestamp)
    ev['supply_ex_donation_shares'] = ev.lp_supply - ev.donation_shares
    ev['pool_value_crvusd_at_price_scale'] = ev.bal_crvusd + ev.bal_asset * ev.price_scale
    ev['pool_value_crvusd_at_price_oracle'] = ev.bal_crvusd + ev.bal_asset * ev.price_oracle
    ev['asset_share_of_value_at_price_scale'] = ev.bal_asset * ev.price_scale / ev.pool_value_crvusd_at_price_scale
    with np.errstate(all='ignore'):
        ev['value_per_lp_share_at_price_scale'] = ev.pool_value_crvusd_at_price_scale / ev.lp_supply.where(ev.lp_supply > 0)
        ev['value_per_lp_share_at_price_oracle'] = ev.pool_value_crvusd_at_price_oracle / ev.lp_supply.where(ev.lp_supply > 0)
        ev['value_per_nondonation_share_at_price_scale'] = ev.pool_value_crvusd_at_price_scale / ev.supply_ex_donation_shares.where(ev.supply_ex_donation_shares > 0)
    ev = ev.merge(cnt, left_on='block', right_index=True, how='left').merge(last_fee, left_on='block', right_index=True, how='left')
    ev['fee_last_swap_in_block_bp'] = ev.fee_last_swap_in_block * 1e4
    ev = ev.drop(columns=['fee_last_swap_in_block'])
    ev['state_source'] = s.replay_mode.values
    first = ev.index[ev.lp_supply > 0]
    ev.to_parquet(ROOT / f'{p}_events.parquet', index=False)

    # ---------- admin-fee claims ----------
    # legacy ClaimAdminFee is not emitted by these pools; claim = change of last_admin_fee_claim_timestamp (and xcp_profit_a)
    chg = ev[(ev.last_admin_fee_claim_timestamp != ev.last_admin_fee_claim_timestamp.shift()) & (ev.index > 0)].copy()
    chg['prev_claim_ts'] = ev.last_admin_fee_claim_timestamp.shift().loc[chg.index]
    chg['xcp_profit_a_prev'] = ev.xcp_profit_a.shift().loc[chg.index] if legacy else np.nan
    chg[['pool', 'block', 'time', 'timestamp', 'prev_claim_ts', 'last_admin_fee_claim_timestamp', 'admin_fee', 'xcp_profit',
         'xcp_profit_a', 'xcp_profit_a_prev', 'lp_supply', 'virtual_price']].to_parquet(ROOT / f'{p}_admin_claims.parquet', index=False)
    return p, len(ev), len(swaps), len(liq), len(dons), len(chg)

if __name__ == '__main__':
    pools = sys.argv[1:] or POOL_ORDER
    with ProcessPoolExecutor(min(6, len(pools))) as ex:
        for r in ex.map(build, pools):
            print(r, flush=True)
