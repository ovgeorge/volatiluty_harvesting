"""Daily tables per pool and combined daily_all.csv. See README.md for column definitions."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from common import *

def twa_by_day(t, V, days_start, t_end):
    """time-weighted mean of piecewise-constant V (valid from t[i] until t[i+1], last until t_end) over [d, d+86400)."""
    t = np.asarray(t, float); V = np.asarray(V, float)
    seg = np.diff(np.append(t, t_end))
    cum = np.concatenate([[0.0], np.cumsum(V * seg)])
    def I(x):
        x = np.clip(x, t[0], t_end)
        k = np.clip(np.searchsorted(t, x, side='right') - 1, 0, len(t) - 1)
        return cum[k] + V[k] * (x - t[k])
    a = np.clip(days_start, t[0], t_end); b = np.clip(days_start + 86400, t[0], t_end)
    with np.errstate(all='ignore'):
        return np.where(b > a, (I(b) - I(a)) / (b - a), np.nan)

def daily(p):
    cfg = POOLS[p]; legacy = cfg['version'] == 'v21'
    ev = pd.read_parquet(ROOT / f'{p}_events.parquet')
    sw = pd.read_parquet(ROOT / f'{p}_swaps.parquet')
    dn = pd.read_parquet(ROOT / f'{p}_donations.parquet')
    lq = pd.read_parquet(ROOT / f'{p}_liquidity.parquet')
    ol = pd.read_parquet(WORK / f'{p}_ops_light.parquet')
    head_ts = HEAD_TS   # timestamp of block 26,576,636 (a stored anchor row of wbtc_v21)
    day = lambda ts: (ts // 86400) * 86400
    ev['day'] = day(ev.timestamp)
    first_day = int(ev.day.min()); last_day = int(day(head_ts))
    days = np.arange(first_day, last_day + 1, 86400)
    D = pd.DataFrame({'day': days})
    # state at the last event block of the day (carried forward on days without an event)
    last = ev.groupby('day').tail(1).set_index('day')
    keep = ['block', 'timestamp', 'virtual_price', 'xcp_profit', 'xcp_profit_a', 'lp_xcp_profit', 'price_scale', 'price_oracle', 'last_prices',
            'bal_crvusd', 'bal_asset', 'lp_supply', 'donation_shares', 'D', 'pool_value_crvusd_at_price_scale',
            'pool_value_crvusd_at_price_oracle', 'value_per_lp_share_at_price_scale', 'value_per_lp_share_at_price_oracle',
            'value_per_nondonation_share_at_price_scale', 'fee_native_formula_bp', 'asset_share_of_value_at_price_scale']
    st = last[keep].rename(columns={'block': 'state_block', 'timestamp': 'state_timestamp'})
    D = D.merge(st, left_on='day', right_index=True, how='left')
    D['state_carried'] = D.state_block.isna()
    D[st.columns] = D[st.columns].ffill()
    nb = ev.groupby('day').size().rename('n_event_blocks'); D = D.merge(nb, left_on='day', right_index=True, how='left')
    D['n_event_blocks'] = D.n_event_blocks.fillna(0).astype(int)
    D['state_block'] = D.state_block.astype(int)
    # opening state for growth rates: previous day's close
    D['virtual_price_prev_close'] = D.virtual_price.shift()
    D['xcp_profit_prev_close'] = D.xcp_profit.shift()
    D['price_scale_prev_close'] = D.price_scale.shift()
    D['lp_supply_prev_close'] = D.lp_supply.shift()
    D['pool_value_prev_close_scale'] = D.pool_value_crvusd_at_price_scale.shift()
    # time-weighted pool value / supply
    for col, name in [('pool_value_crvusd_at_price_scale', 'pool_value_twa_scale'), ('pool_value_crvusd_at_price_oracle', 'pool_value_twa_oracle'),
                      ('lp_supply', 'lp_supply_twa')]:
        D[name] = twa_by_day(ev.timestamp.values, ev[col].values, days, head_ts)
    # flows
    sw['day'] = day(sw.timestamp)
    g = sw.groupby('day')
    f = pd.DataFrame({
        'swap_count': g.size(), 'volume_crvusd': g.volume_crvusd.sum(), 'fee_income_crvusd': g.fee_crvusd.sum(),
        'volume_crvusd_buying_asset': sw[sw.sold_id == 0].groupby('day').volume_crvusd.sum(),
        'volume_crvusd_selling_asset': sw[sw.sold_id == 1].groupby('day').volume_crvusd.sum(),
        'swap_count_buying_asset': sw[sw.sold_id == 0].groupby('day').size(),
        'swap_count_zero_fee': sw[sw.fee_raw == '0'].groupby('day').size(),
        'fee_rate_volume_weighted': g.apply(lambda x: x.fee_crvusd.sum() / x.volume_crvusd.sum() if x.volume_crvusd.sum() else np.nan),
    })
    dn['day'] = day(dn.timestamp); gd = dn.groupby('day')
    f2 = pd.DataFrame({'donation_count': gd.size(), 'donations_crvusd': gd.value_crvusd.sum(),
                       'donation_shares_minted': gd.shares_minted.sum()})
    lq['day'] = day(lq.timestamp)
    f3 = pd.DataFrame({'lp_deposits_crvusd': lq[lq.kind == 'AddLiquidity'].groupby('day').value_crvusd.sum(),
                       'lp_withdrawals_crvusd': -lq[lq.kind != 'AddLiquidity'].groupby('day').value_crvusd.sum(),
                       'liquidity_event_count': lq.groupby('day').size()})
    ol['day'] = day(ol.timestamp)
    ol['moved'] = ol.ps_pre != ol.ps_post
    ol['absmove'] = np.where(ol.moved & (ol.ps_pre > 0) & (ol.ps_post > 0), np.abs(np.log(ol.ps_post / ol.ps_pre)), 0.0)
    ol['swap_moved'] = ol.moved & (ol.kind == 'TokenExchange')
    go = ol.groupby('day')
    f4 = pd.DataFrame({'n_price_scale_moves': go.moved.sum(), 'n_price_scale_moves_in_swaps': go.swap_moved.sum(),
                       'sum_abs_log_move_price_scale': go.absmove.sum()})
    for x in [f, f2, f3, f4]:
        D = D.merge(x, left_on='day', right_index=True, how='left')
    cnt_cols = ['swap_count', 'swap_count_buying_asset', 'swap_count_zero_fee', 'donation_count', 'liquidity_event_count', 'n_price_scale_moves', 'n_price_scale_moves_in_swaps']
    flow_cols = ['volume_crvusd', 'fee_income_crvusd', 'volume_crvusd_buying_asset', 'volume_crvusd_selling_asset', 'donations_crvusd',
                 'donation_shares_minted', 'lp_deposits_crvusd', 'lp_withdrawals_crvusd', 'sum_abs_log_move_price_scale']
    D[cnt_cols] = D[cnt_cols].fillna(0).astype(int)
    D[flow_cols] = D[flow_cols].fillna(0.0)
    D.loc[D.swap_count == 0, 'fee_rate_volume_weighted'] = np.nan
    D['net_log_move_price_scale'] = np.log(D.price_scale / D.price_scale_prev_close)
    # normalised
    with np.errstate(all='ignore'):
        D['turnover'] = D.volume_crvusd / D.pool_value_twa_scale
        D['fee_income_over_pool_value'] = D.fee_income_crvusd / D.pool_value_twa_scale
        D['donations_over_pool_value'] = D.donations_crvusd / D.pool_value_twa_scale
        D['turnover_eod_value'] = D.volume_crvusd / D.pool_value_crvusd_at_price_scale
        D['fee_income_over_pool_value_eod_value'] = D.fee_income_crvusd / D.pool_value_crvusd_at_price_scale
        D['donations_over_pool_value_eod_value'] = D.donations_crvusd / D.pool_value_crvusd_at_price_scale
        D['fee_income_per_lp_share_crvusd'] = D.fee_income_crvusd / D.lp_supply_twa
        D['virtual_price_growth'] = D.virtual_price / D.virtual_price_prev_close - 1
        D['xcp_profit_growth'] = D.xcp_profit / D.xcp_profit_prev_close - 1
        D['value_per_lp_share_change_at_price_scale'] = D.value_per_lp_share_at_price_scale / D.value_per_lp_share_at_price_scale.shift() - 1
    D['date'] = pd.to_datetime(D.day, unit='s', utc=True).dt.strftime('%Y-%m-%d')
    D['pool'] = p; D['wrapper'] = cfg['wrapper']; D['version'] = cfg['version']
    D['partial_day'] = False
    D.loc[D.index[0], 'partial_day'] = True; D.loc[D.index[-1], 'partial_day'] = True
    D = D.drop(columns=['day'])
    first = ['pool', 'wrapper', 'version', 'date', 'partial_day', 'state_block', 'state_timestamp', 'state_carried', 'n_event_blocks']
    D = D[first + [c for c in D.columns if c not in first]]
    D.to_parquet(ROOT / f'{p}_daily.parquet', index=False)
    return D

if __name__ == '__main__':
    allp = []
    for p in (sys.argv[1:] or POOL_ORDER):
        D = daily(p); allp.append(D); print(p, D.shape, D.date.iloc[0], D.date.iloc[-1], flush=True)
    if not sys.argv[1:]:
        pd.concat(allp).to_csv(ROOT / 'daily_all.csv', index=False, float_format='%.10g')
