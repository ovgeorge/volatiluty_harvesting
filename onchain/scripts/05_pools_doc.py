"""pools.json and pools.md: identity, lifetime, code, parameters with change history, policies and realised fees."""
import sys, gzip, csv
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))
from common import *

BLK = pd.read_parquet(DS / 'ethereum/mainnet/headers/normalized/blocks.parquet', columns=['block_number', 'timestamp_seconds'])
REG = pd.read_csv('/home/george/yb/repeg_and_arbitrage/marks_and_policy_ledger/policy_regimes.csv')
PEV = pd.read_csv(ACQ / 'tables/f1_parameter_and_policy_events_all_six_pools.csv')
LED = pd.read_csv('/home/george/yb/repeg_and_arbitrage/marks_and_policy_ledger/policy_ledger.csv', low_memory=False)
SNAP = DS / 'ethereum/mainnet/rpc_snapshots/minisim_gain_attribution_20261210'

def iso(ts): return pd.to_datetime(int(ts), unit='s', utc=True).strftime('%Y-%m-%dT%H:%M:%SZ')

def history(ev, col, fmt=lambda x: x):
    """Change points of a column over the event-state series: (block, time, old, new). First row has old=None."""
    out = []; prev = object()
    for r in ev[['block', 'timestamp', col]].itertuples(index=False):
        v = r[2]
        key = None if (isinstance(v, float) and np.isnan(v)) else v
        if key != prev:
            out.append(dict(block=int(r.block), time=iso(r.timestamp), old=None if isinstance(prev, object) and prev.__class__ is object else fmt(prev),
                            new=fmt(key)))
            prev = key
    return out

def dec_word(h): return int(h[2:], 16)
def ci(x):  # json-safe
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating,)): return None if np.isnan(x) else float(x)
    return x

def main():
    snap_cfg = json.load(gzip.open(SNAP / 'may26_btc_bank_fee_policies_eth_calls_at_26576636.json.gz', 'rt'))
    snap_get = json.load(gzip.open(SNAP / 'six_btc_pools_version_and_static_getters_eth_calls_at_26576636.json.gz', 'rt'))
    res = {}
    md = []
    for p in POOL_ORDER:
        cfg = POOLS[p]; dec = cfg['dec']; legacy = cfg['version'] == 'v21'
        ev = pd.read_parquet(ROOT / f'{p}_events.parquet'); sw = pd.read_parquet(ROOT / f'{p}_swaps.parquet')
        dn = pd.read_parquet(ROOT / f'{p}_donations.parquet'); lq = pd.read_parquet(ROOT / f'{p}_liquidity.parquet')
        ev = ev.copy()
        # lifetime
        cb = BLK[BLK.block_number == cfg['created']]
        created_ts = int(cb.timestamp_seconds.iloc[0]) if len(cb) else None
        liq = ev[ev.lp_supply > 0]
        first_liq = liq.iloc[0]
        d = dict(pool=p, address=cfg['address'], wrapper=cfg['wrapper'], version=cfg['version'],
                 coins=[dict(index=0, symbol='crvUSD', address=CRVUSD, decimals=18), dict(index=1, symbol=cfg['wrapper'], address=cfg['token'], decimals=dec)],
                 lp_token='the pool contract itself (ERC20, 18 decimals)',
                 creation_block=cfg['created'], creation_time=iso(created_ts) if created_ts else None,
                 creation_block_source='derived creation-block search of the earlier acquisition (btc-pools-data-acquisition-20261207 readiness note); time from ~/datasets/ethereum/mainnet/headers/normalized/blocks.parquet',
                 first_state_block=int(ev.block.iloc[0]), first_state_time=iso(ev.timestamp.iloc[0]),
                 first_liquidity_block=int(first_liq.block), first_liquidity_time=iso(first_liq.timestamp),
                 last_event_block=int(ev.block.iloc[-1]), last_event_time=iso(ev.timestamp.iloc[-1]),
                 last_block_with_liquidity=int(liq.block.iloc[-1]), last_block_with_liquidity_time=iso(liq.timestamp.iloc[-1]),
                 liquidity_at_head=bool(ev.lp_supply.iloc[-1] > 0), data_head_block=HEAD, data_head_time=iso(HEAD_TS),
                 min_lp_supply_after_first_liquidity=float(liq.lp_supply.min()))
        # code
        g = {x['function'] + str(x['arg']): x['reply'] for x in snap_get if x['pool'] == p}
        def gv(fn, arg=''):
            r = g.get(fn + str(arg), {})
            return r.get('result') if 'result' in r else None
        ver = gv('version()'); vs = bytes.fromhex(ver[2 + 128:2 + 128 + 2 * dec_word('0x' + ver[2 + 64:2 + 128])]).decode() if ver else None
        addr = lambda h: '0x' + h[-40:] if h else None
        d['code'] = dict(
            version_string_on_chain=vs,
            family='Curve Twocrypto-type pool (2 coins, LP token = pool, price_scale with oracle-driven re-pegs, donations, Vyper 0.4.3) with StableswapMath: stableswap-type invariant, amplification A only; gamma is stored but unused by the math',
            math_contract=addr(gv('MATH()')), views_contract=addr(gv('VIEW()')),
            fee_receiver=addr(gv('fee_receiver()')), policy_slot_at_head=addr(gv('POLICY()')) if not legacy else None,
            source_note=('legacy: Twocrypto "v2.1.0d" (source stored at curve/demand_hedge_cost/.../20261018-bayesian-flow/source/pool.vy); admin fee and re-peg rule as in the source; '
                         'no LP-xcp floor storage, no reserved_profit_fraction, no policy hook' if legacy else
                         'May26: Twocrypto "v3.0.0" (source port in yb/repeg_and_arbitrage/historical_exposure_panel/src/replacement_vendor/cryptopool.py); adds policy hook (price_scale target and fee), lp_xcp_profit floor, reserved_profit_fraction, donation parameters, LP allowlist'),
            invariant=('stableswap invariant on xp = [balance0, balance1*precision*price_scale/1e18]; Ann = A_stored*N/A_MULTIPLIER with A_MULTIPLIER = 1e4, N = 2, '
                       'i.e. Curve stableswap A = A_stored/1e4 = %g; fee = dynamic fee of Curve crypto pools (mid_fee at balance, out_fee at imbalance, fee_gamma). gamma is unused.' % ((amplification_head := ev.A_stored.iloc[-1]) / 1e4)))
        # parameters now
        last = ev.iloc[-1]
        d['parameters_at_head'] = dict(
            A_stored=int(last.A_stored), A_curve_stableswap=last.A_stored / 1e4, gamma_stored=int(last.gamma_stored),
            mid_fee_bp=float(last.fee_mid_bp), out_fee_bp=float(last.fee_out_bp), fee_gamma=float(last.fee_gamma),
            allowed_extra_profit=None if not legacy else float(last.allowed_extra_profit_or_step_min),
            adjustment_step=None if not legacy else float(last.adjustment_step_or_step_max),
            adjustment_step_min=None if legacy else float(last.allowed_extra_profit_or_step_min),
            adjustment_step_max=None if legacy else float(last.adjustment_step_or_step_max),
            ma_time_stored=int(last.ma_time_stored), ma_time_stored_meaning='e-fold time constant in seconds: oracle alpha = exp(-dt/ma_time_stored); half-life = ma_time_stored*ln2',
            ma_time_half_life_s=float(last.ma_time_stored) * math.log(2), ma_time_getter_on_chain=dec_word(gv('ma_time()')) if gv('ma_time()') else None,
            admin_fee_fraction=float(last.admin_fee), reserved_profit_fraction=None if legacy else float(last.reserved_profit_fraction),
            profit_share_reserved_from_repegs=('0.5 (fixed rule in the code: a re-peg is allowed only while vp_after >= max(1, (xcp_profit+1)/2) + allowed_extra_profit, i.e. half of the profit is kept)' if legacy else float(last.reserved_profit_fraction)),
            donation=dict(duration_s=int(last.donation_duration_s), shares_max_ratio=float(last.donation_shares_max_ratio),
                          protection_period_s=int(last.donation_protection_period_s), protection_lp_threshold=float(last.donation_protection_lp_threshold),
                          protection_extension_remainder=None if legacy else float(last.donation_protection_extension_remainder),
                          donation_shares_at_head=float(last.donation_shares)),
            policy_contract=None if legacy else last.policy_address)
        # histories
        H = {}
        H['A_stored'] = history(ev, 'A_ramp_future', int)
        H['gamma_stored'] = history(ev, 'gamma_stored', int)
        H['mid_fee_bp'] = history(ev, 'fee_mid_bp', float)
        H['out_fee_bp'] = history(ev, 'fee_out_bp', float)
        H['fee_gamma'] = history(ev, 'fee_gamma', float)
        H['allowed_extra_profit' if legacy else 'adjustment_step_min'] = history(ev, 'allowed_extra_profit_or_step_min', float)
        H['adjustment_step' if legacy else 'adjustment_step_max'] = history(ev, 'adjustment_step_or_step_max', float)
        H['ma_time_stored'] = history(ev, 'ma_time_stored', int)
        H['admin_fee'] = history(ev, 'admin_fee', float)
        if not legacy:
            H['reserved_profit_fraction'] = history(ev, 'reserved_profit_fraction', float)
            H['policy_contract'] = history(ev, 'policy_address', lambda x: x)
        else:
            H['periphery_MATH_slot0'] = history(ev, 'periphery_slot0', lambda x: x)
            H['periphery_VIEW_slot1'] = history(ev, 'periphery_slot1', lambda x: x)
        H['donation_duration_s'] = history(ev, 'donation_duration_s', int)
        H['donation_shares_max_ratio'] = history(ev, 'donation_shares_max_ratio', float)
        H['donation_protection_period_s'] = history(ev, 'donation_protection_period_s', int)
        H['donation_protection_lp_threshold'] = history(ev, 'donation_protection_lp_threshold', float)
        d['parameter_history_from_state_series'] = H
        d['parameter_history_note'] = ('Each list starts with the first state of the stored series (old=null). The state series starts at the first event block the replay '
                                       'holds; for the May26 pools that is the initialisation block (before the first deposit), so values before it (deployment values) are in deployment_values.')
        rg = REG[(REG.pool == cfg['address']) & (REG.pool_generation.str.contains('v3' if not legacy else 'v2.1'))]
        # deployment values (policy_regimes.csv: eth_call at deployment/closing states)
        r0 = rg.iloc[0]
        d['deployment_values'] = dict(
            source='yb/repeg_and_arbitrage/marks_and_policy_ledger/policy_regimes.csv, row "pool deployment" (derived from stored eth_call anchors at the deployment block)',
            start_block=int(r0.start_block), mid_fee_raw=int(r0.mid_fee_raw), out_fee_raw=int(r0.out_fee_raw), fee_gamma_raw=int(r0.fee_gamma_raw),
            adjustment_step=r0.adjustment_step, reserved_profit_fraction_raw=None if legacy else int(r0.reserved_profit_fraction),
            admin_fee_raw=int(r0.admin_fee) if not legacy else 0, ma_time_raw=int(r0.ma_time_raw),
            donation_protection_period_s=int(r0.donation_protection_period_s), donation_protection_lp_threshold_raw=int(r0.donation_protection_lp_threshold),
            donation_shares_max_ratio_raw=int(r0.donation_shares_max_ratio), donation_duration_s=int(r0.donation_duration_s),
            initial_A_gamma=str(r0.initial_A_gamma))
        d['parameter_events_from_logs'] = [dict(block=int(r.block), time=(iso(r.timestamp) if not pd.isna(r.timestamp) else None), kind=r.kind,
                                                fields=json.loads(r.fields), tx=(r.tx if isinstance(r.tx, str) else None), note=r.note)
                                           for r in PEV[PEV.pool == p].itertuples()]
        # lifetime totals
        d['lifetime_totals'] = dict(swaps=int(len(sw)), swap_volume_crvusd=float(sw.volume_crvusd.sum()), swap_fees_crvusd=float(sw.fee_crvusd.sum()),
                                    donation_events=int(len(dn)), donations_crvusd=float(dn.value_crvusd.sum()),
                                    liquidity_events=int(len(lq)), pool_value_at_head_crvusd_price_scale=float(last.pool_value_crvusd_at_price_scale),
                                    lp_supply_at_head=float(last.lp_supply), virtual_price_at_head=float(last.virtual_price), xcp_profit_at_head=float(last.xcp_profit))
        # ---------- fee actually charged (v3: by policy regime; legacy: single regime) ----------
        e2 = ev[['block', 'fee_mid_bp', 'fee_out_bp', 'fee_gamma', 'policy_address', 'reserved_profit_fraction']].copy()
        e2['policy_address'] = e2.policy_address.fillna('none'); e2['regime_start_block'] = e2.block
        s2 = sw.sort_values('block').copy()
        # parameters in force at a swap = state at the last event block strictly before the swap block
        m = pd.merge_asof(s2, e2.rename(columns={'block': 'ref_block'}), left_on='block', right_on='ref_block', allow_exact_matches=False, direction='backward')
        m['regime'] = (m.policy_address.astype(str) + '|' + m.fee_mid_bp.astype(str) + '|' + m.fee_out_bp.astype(str) + '|' + m.fee_gamma.astype(str))
        rows = []
        for key, gdf in m.groupby('regime', sort=False):
            q = gdf.fee_rate.quantile([0, .01, .05, .25, .5, .75, .95, .99, 1]) * 1e4
            rows.append(dict(policy_address=gdf.policy_address.iloc[0], mid_fee_bp=float(gdf.fee_mid_bp.iloc[0]), out_fee_bp=float(gdf.fee_out_bp.iloc[0]),
                             fee_gamma=float(gdf.fee_gamma.iloc[0]), first_swap_block=int(gdf.block.min()), last_swap_block=int(gdf.block.max()),
                             swaps=int(len(gdf)), volume_crvusd=float(gdf.volume_crvusd.sum()), fee_crvusd=float(gdf.fee_crvusd.sum()),
                             volume_weighted_fee_bp=float(gdf.fee_crvusd.sum() / gdf.volume_crvusd.sum() * 1e4),
                             swap_fee_bp_quantiles={('min' if k == 0 else 'max' if k == 1 else f'p{int(k*100)}'): float(v) for k, v in q.items()}))
        d['realised_swap_fee_by_parameter_regime'] = rows
        mo = s2.assign(month=pd.to_datetime(s2.timestamp, unit='s', utc=True).dt.strftime('%Y-%m')).groupby('month').apply(
            lambda x: pd.Series(dict(swaps=len(x), volume_crvusd=x.volume_crvusd.sum(), volume_weighted_fee_bp=x.fee_crvusd.sum() / x.volume_crvusd.sum() * 1e4,
                                     median_fee_bp=x.fee_rate.median() * 1e4)), include_groups=False)
        d['realised_swap_fee_by_month'] = {k: {kk: float(vv) for kk, vv in v.items()} for k, v in mo.iterrows()}
        if not legacy:
            cf = [x for x in snap_cfg if x['pool'] == p and x['function'] == 'config()'][0]['reply']['result'][2:]
            w = [int(cf[i:i + 64], 16) for i in range(0, len(cf), 64)]
            d['bank_policy_config_at_head'] = dict(
                policy=POLICY_ADDR[p], contract='YBOraclizedPolicy (Blockscout verified source: ~/datasets/blockscout/verified_contracts/%s.json)' % POLICY_ADDR[p],
                read='eth_call config() at block 26,576,636 (stored: rpc_snapshots/minisim_gain_attribution_20261210), no SetPolicyConfig/other policy log in blocks 26,465,000-26,576,636',
                fee=dict(base_fee_bp=w[0] / 1e6, capture=w[1] / 1e18, fallback_fee_bp=w[2] / 1e6, relax_time_s=w[3]),
                driver=dict(fast_half_life_s=w[4], slow_half_life_s=w[5], trend_gate=w[6] / 1e18, step_cap=w[7] / 1e18, report_lifetime_s=w[8]),
                active_from_block=int(PEV[(PEV.pool == p) & (PEV.kind == 'SetPolicyContract')].block.max()),
                fee_rule_text='a swap toward the oracle report pays base_fee plus capture*(edge above base_fee), at most fallback_fee; every other operation pays fallback_fee; discount fades with sqrt(report age), gone at relax_time')
        res[p] = d
    (ROOT / 'pools.json').write_text(json.dumps(res, indent=1, default=ci))
    return res

POLICY_ADDR = {'wbtc_v3': '0x8c8cd70277b02e24aa9afe3dbad1ee10443eff2d', 'cbbtc_v3': '0xe28a23c5bfd057dd0ed398fa6bb9d33abb41c044', 'tbtc_v3': '0x4eacfb0b18302d8203ed1e203ba2fd9d5ecfa86c'}

if __name__ == '__main__':
    main()


def write_md(res):
    L = []
    L += ['# Yield Basis BTC Curve pools: identity, lifetime, parameters and fee history', '',
          'Generated by `scripts/05_pools_doc.py` from the stored pool states (`<pool>_events.parquet`), swaps and the stored decoded logs; machine-readable copy in `pools.json`.',
          'Data head: block 26,576,636 (2026-12-07 06:46:47 UTC). Amounts of coin 0 are crvUSD (18 decimals); coin 1 is the BTC wrapper. LP token = the pool contract (18 decimals).', '',
          '## How to read this document', '', '**What it is.** One section per pool with its identity, lifetime, every parameter with the dates it changed, the fee actually charged, and the donation set-up, followed by the donation set-up common to all pools. It was generated on 10 December 2026 from the stored pool states. It supports the table of the two pool generations in README.md section 1 and the parameter schedule that the simulator follows in README.md sections 2 and 3.2. The data run to 7 December 2026 06:46:47 UTC, about two days past the end of README.md windows (5 December 2026 08:48 UTC).', '', "| Shorthand here | README.md's words |", '|---|---|', '| v21, legacy | the legacy pools: Twocrypto v2.1, created 24 Sep 2025, A = 9 |', '| v3, May26 | the May 2026 pools: Twocrypto v3, deployed 21 May and funded 25 May 2026, A = 5. They have four parameter periods separated by three changes (17 Aug, 7 Sep and 21 Nov 2026), which README.md calls the four periods of the swap fee |', '| A (stored / stableswap A) | the stored value is 10,000 times the stableswap A that README.md uses |', '| fee mid/out, fee_gamma | the fee when the pool is balanced (mid) and when it is far from balance (out), and the constant that sets how fast it moves between them; a flat fee has mid equal to out |', '| profit share reserved from re-pegs (`reserved_profit_fraction`) | the share of accumulated profit a re-peg must leave in the pool |', '| adjustment_step | the largest single re-peg step (a fraction of the distance to the market, or a cap, depending on the generation) |', '| ma_time | the averaging time of the pool own price oracle |', '| policy contract | a contract the May 2026 pools consult for their fee and price-scale rule; from 21 Nov 2026 it sets the fee of each trade |', '| donation shares, LT | LP shares the pool mints to itself for a donation and releases over seven days; LT is a Yield Basis contract that donates |', '| bp | basis point, 0.01% |', '', 'Units: fees in basis points, volumes and pool values in crvUSD, times in UTC. Each parameter table lists changes as old value to new value; an empty old value is the first stored value.', '', '**Later finding (README.md section 1, flat 1.00% fee for the legacy pools; `runs/README.md`, Definitions):** the column volume-weighted fee bp in the tables of fees charged is fee income valued at the price scale divided by crvUSD volume. It is not the rate charged: for the legacy pools it reads 103.5 although every swap pays 100 bp (see the percentile columns next to it). Use the percentile columns as the fee rate.', '',
          '## Pool code and invariant', '',
          '- **Legacy ("v21", Sept 2025)**: Curve `Twocrypto` pool, on-chain `version()` = `v2.1.0d`, Vyper 0.4.3. Periphery read from storage slots 0/1 and the `MATH()`/`VIEW()` getters: MATH `0x79839c2d74531a8222c0f555865aac1834e82e51`, VIEW `0x35048188c02cbc9239e1e5ecb3761ef9dfdcd31f` (the same for all three legacy pools). The earlier replay of the legacy logs with the StableswapMath formulas reproduces every emitted swap output and fee exactly, so the legacy invariant is the stableswap one with A only (the verified source of the pool is held outside this repository).',
          '  Re-peg rule (fixed in the code): a re-peg of price_scale is considered only if the virtual price computed on supply excluding unlocked donation shares is above `max(1, (xcp_profit + 1)/2) + allowed_extra_profit` (equivalently `2*vp - 1 > xcp_profit` up to allowed_extra_profit = 1e-10), and it is accepted only if the virtual price after the move stays at or above that floor (donation shares can be burned to restore it). So half of the cumulative profit `xcp_profit - 1` is kept from re-pegs. There is no `reserved_profit_fraction`, no policy hook; admin_fee is 0 (claims change `last_admin_fee_claim_timestamp` and `xcp_profit_a` only).',
          '- **May 2026 ("v3")**: `Twocrypto` `version()` = `v3.0.0` with the same StableswapMath (`0xbfddf58c...ea13`) and TwocryptoView (`0x1d788b7a...c867`), plus a policy hook (fee and price_scale target), an `lp_xcp_profit` floor, donation parameters and an LP allowlist. Re-peg rule: the floor `lp_xcp_profit` rises by `reserved_profit_fraction` of each increment of xcp_profit (times (1-admin_fee) terms; with admin_fee = 0 exactly that fraction), and a re-peg must keep the virtual price at or above the floor; `reserved_profit_fraction = 0.5` reproduces the legacy half rule.',
          '- **Invariant** (both): stableswap-type with amplification A only; `gamma` is stored (so `A()`/`gamma()` return both) but the math does not use it. xp = [b0, b1 * 10^(18-dec) * price_scale / 1e18]; Curve stableswap A = A_stored / 1e4 (Ann = N * A_stored / 1e4 in the contract).', '']
    L += ['## Summary', '', '| pool | address | creation block (UTC) | first liquidity block (UTC) | last event / last block with liquidity | coin 1 (decimals) | A (stored / stableswap A) | fee at head (mid/out, bp) | profit share reserved from re-pegs | ma_time (stored e-fold s / half-life s) | adjustment_step | admin_fee |', '|---|---|---|---|---|---|---|---|---|---|---|---|']
    for p, d in res.items():
        h = d['parameters_at_head']
        adj = ('%g' % h['adjustment_step']) if d['version'] == 'v21' else ('%g .. %g' % (h['adjustment_step_min'], h['adjustment_step_max']))
        prs = '0.5 (fixed rule)' if d['version'] == 'v21' else '%g' % h['reserved_profit_fraction']
        L.append(f"| {p} | `{d['address']}` | {d['creation_block']:,} ({d['creation_time']}) | {d['first_liquidity_block']:,} ({d['first_liquidity_time']}) | {d['last_event_block']:,} ({d['last_event_time']}); liquidity at head: {d['liquidity_at_head']} | {d['coins'][1]['symbol']} `{d['coins'][1]['address']}` ({d['coins'][1]['decimals']}) | {h['A_stored']:,} / {h['A_curve_stableswap']:g} | {h['mid_fee_bp']:g}/{h['out_fee_bp']:g} (gamma {h['fee_gamma']:g}) | {prs} | {h['ma_time_stored']} / {h['ma_time_half_life_s']:.1f} | {adj} | {h['admin_fee_fraction']:g} |")
    L += ['', 'ma_time is stored as the e-fold time constant (oracle weight alpha = exp(-dt/ma_time_stored)); the `ma_time()` getter returns the half-life (601 s legacy, 600 s May26). `allowed_extra_profit` (legacy) = 1e-10 of the virtual price. In the May26 pools the stored pair is (adjustment_step_min, adjustment_step_max) in place of (allowed_extra_profit, adjustment_step).', '']
    L += ['The state series of each pool starts at its first stored state: the first deposit (legacy) or the initialisation block before the first deposit (May26). The May26 pools were deployed earlier (blocks 25,145,898-25,145,901, 2026-05-21) and were initialised and funded on 2026-05-25 (blocks 25,170,944-25,170,969); their values between deployment and initialisation are in `deployment_values` of `pools.json` (fee 146/170 bp, fee_gamma 0.0542, admin_fee 0.5, reserved_profit_fraction 0.5).', '']
    for p, d in res.items():
        L += [f'## {p}', '', f"- address `{d['address']}`; created at block {d['creation_block']:,} ({d['creation_time']}); first state {d['first_state_block']:,} ({d['first_state_time']}); first liquidity block {d['first_liquidity_block']:,} ({d['first_liquidity_time']}); last event block {d['last_event_block']:,} ({d['last_event_time']}); last block with liquidity {d['last_block_with_liquidity']:,}; liquidity at the data head: {d['liquidity_at_head']}.",
              f"- lifetime totals: {d['lifetime_totals']['swaps']:,} swaps, volume {d['lifetime_totals']['swap_volume_crvusd']:,.0f} crvUSD, swap fees {d['lifetime_totals']['swap_fees_crvusd']:,.0f} crvUSD, {d['lifetime_totals']['donation_events']:,} donation events worth {d['lifetime_totals']['donations_crvusd']:,.0f} crvUSD, pool value at head {d['lifetime_totals']['pool_value_at_head_crvusd_price_scale']:,.0f} crvUSD (at price_scale), virtual price {d['lifetime_totals']['virtual_price_at_head']:.6f}, xcp_profit {d['lifetime_totals']['xcp_profit_at_head']:.6f}.", '']
        L += ['Parameter change history (old -> new), from the stored state series (a parameter with a single row never changed after the first state):', '', '| parameter | block | time (UTC) | old | new |', '|---|---|---|---|---|']
        for k, hist in d['parameter_history_from_state_series'].items():
            if k.startswith('periphery'): continue
            for r in hist:
                L.append(f"| {k} | {r['block']:,} | {r['time']} | {'' if r['old'] is None else r['old']} | {r['new']} |")
        L += ['']
        L += ['Parameter and policy events decoded from the pool logs (initialisation events have no log index in the replay tape):', '', '| block | time | event | fields | tx |', '|---|---|---|---|---|']
        for r in d['parameter_events_from_logs']:
            if r['kind'] in ('AddLiquidity', 'LPAllowlistChanged'): continue
            L.append(f"| {r['block']:,} | {r['time'] or ''} | {r['kind']} | `{json.dumps(r['fields'])}` | {(r['tx'] or '')[:12]} |")
        L += ['', 'Fee actually charged (emitted `TokenExchange.fee` / (bought + fee), per swap), by parameter regime (state at the last event block before the swap):', '',
              '| policy contract | mid/out bp, fee_gamma | swaps | volume crvUSD | volume-weighted fee bp | swap fee bp: min / p5 / p25 / p50 / p75 / p95 / max |', '|---|---|---|---|---|---|']
        for r in d['realised_swap_fee_by_parameter_regime']:
            q = r['swap_fee_bp_quantiles']
            L.append(f"| {r['policy_address']} | {r['mid_fee_bp']:g}/{r['out_fee_bp']:g}, {r['fee_gamma']:g} | {r['swaps']:,} | {r['volume_crvusd']:,.0f} | {r['volume_weighted_fee_bp']:.2f} | {q['min']:.2f} / {q['p5']:.2f} / {q['p25']:.2f} / {q['p50']:.2f} / {q['p75']:.2f} / {q['p95']:.2f} / {q['max']:.2f} |")
        if 'bank_policy_config_at_head' in d:
            b = d['bank_policy_config_at_head']
            L += ['', f"Fee policy in force from block {b['active_from_block']:,}: `{b['policy']}` (YBOraclizedPolicy). Config read at block 26,576,636: base_fee {b['fee']['base_fee_bp']:g} bp, capture {b['fee']['capture']:g}, fallback_fee {b['fee']['fallback_fee_bp']:g} bp, relax_time {b['fee']['relax_time_s']} s; driver: fast/slow EMA half-life {b['driver']['fast_half_life_s']}/{b['driver']['slow_half_life_s']} s, trend_gate {b['driver']['trend_gate']:g}, step_cap {b['driver']['step_cap']:g}, report_lifetime {b['driver']['report_lifetime_s']} s. No log was emitted by the policy contract in blocks 26,465,000-26,576,636, so the config was constant over that stretch (earlier history of this contract was not read). Rule: {b['fee_rule_text']}.",
                  '', 'The earlier May26 policies (EMA/adaptive price-scale controllers, e.g. 0xe050..., 0x0436...) are price_scale controllers; the fee under them was the pool-native dynamic fee of the parameters in the table above (the realised quantiles show it).']
        L += ['']
    L += ['## Donation set-up (all pools)', '',
          'Donations are made with `Donation(donor, token_amounts)` followed in the same transaction by an `AddLiquidity` with `receiver = 0x0` that mints LP shares to the pool itself (`donation_shares`). Those shares are released linearly over `donation_duration` (604,800 s = 7 days) from `last_donation_release_ts`; `donation_shares_max_ratio` (0.1) caps donation shares relative to supply; `donation_protection_period` / `donation_protection_lp_threshold` delay release after an LP-share-draining event. Parameter values and histories are in the per-pool tables above (legacy: protection 600 s / 0.2, then 60 s / 1.0 on 2025-10-02, then 3,600 s / 0.01 on 2026-06-16; May26: 600 s / 0.2, never changed). The donors are the Yield Basis LT contracts (column `donor_is_yb_lt` in `<pool>_donations.parquet`: true for every donation except one in cbbtc_v3 by `0xb101b2b0aa02b7167d238b98dc1b0b0404a760e8`).', '']
    (ROOT / 'pools.md').write_text('\n'.join(L))

if __name__ == '__main__':
    write_md(json.loads((ROOT / 'pools.json').read_text()))
