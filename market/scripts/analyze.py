"""Diagnostics, RV signature table, README for the 12 s series."""
import pandas as pd, numpy as np, os, datetime as dt
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import os
D=os.environ.get('VH_DATASETS', '/home/george/datasets')+'/wrapper_panel/'
S=['wbtc','cbbtc','tbtc','btc_usd']
NAME={'wbtc':'WBTC/crvUSD','cbbtc':'cbBTC/crvUSD','tbtc':'tBTC/crvUSD','btc_usd':'BTC/USD (Binance BTCUSDT x Coinbase USDT-USD)'}
FILE={'wbtc':'wbtc_crvusd','cbbtc':'cbbtc_crvusd','tbtc':'tbtc_crvusd','btc_usd':'btc_usd'}
ts=lambda x: dt.datetime.fromtimestamp(int(x),dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
L=[]; w=L.append
Z={s:np.load(f'{OUT}/{FILE[s]}_12s.npz') for s in S}
t=Z['wbtc']['t']; fresh=Z['wbtc']['fresh']; n=len(t)
# ---------- gaps (same for all four series: slots without a block)
miss=~fresh
runs=[];i=0
while i<n:
    if miss[i]:
        j=i
        while j<n and miss[j]: j+=1
        runs.append((i,j-i)); i=j
    else: i+=1
rl=np.array([r[1] for r in runs])
gap_dist=pd.Series(rl).value_counts().sort_index()
top=sorted(runs,key=lambda r:-r[1])[:10]
# ---------- component diagnostics on the block grid
cols=['block_number','t_utc_s','WBTC_USD','cbBTC_USD','tBTC_USD','crvUSD_USD','BTC_USD','usdt_usd','age_usdt_usd','age_wbtcusdt','age_btcusdt',
      'qblock_cbbtc_wbtc','qblock_tbtc_wbtc','qblock_crvusd_usdc','qblock_crvusd_usdt','age_q_cbbtc_wbtc','age_q_tbtc_wbtc','age_q_crvusd_usdc','age_q_crvusd_usdt']
a=pd.read_parquet(D+'v2/block_panel.parquet',columns=cols); a=a[a.t_utc_s>=1758585600]
b=pd.read_parquet(D+'v2_extension_to_26562877/block_panel.parquet',columns=cols)
df=pd.concat([a,b],ignore_index=True)
ch=lambda x: float((np.diff(x)!=0).mean())
comp=pd.DataFrame({
 'WBTC/USD (Binance WBTCUSDT x USDT/USD)':[ch(df.WBTC_USD.values)],
 'Binance WBTCUSDT leg alone (WBTC_USD/usdt_usd)':[ch((df.WBTC_USD/df.usdt_usd).values)],
 'BTC/USD (Binance BTCUSDT x USDT/USD)':[ch(df.BTC_USD.values)],
 'USDT/USD (Coinbase 1-min candle)':[ch(df.usdt_usd.values)],
 'Curve cbBTC/WBTC cross':[ch((df.cbBTC_USD/df.WBTC_USD).values)],
 'Curve tBTC/WBTC cross':[ch((df.tBTC_USD/df.WBTC_USD).values)],
 'crvUSD/USD (two Curve pools, USDCUSDT, USDT/USD)':[ch(df.crvUSD_USD.values)],
 'qblock cbBTC/WBTC':[ch(df.qblock_cbbtc_wbtc.values)],
 'qblock tBTC/WBTC':[ch(df.qblock_tbtc_wbtc.values)],
 'qblock crvUSD/USDC':[ch(df.qblock_crvusd_usdc.values)],
 'qblock crvUSD/USDT':[ch(df.qblock_crvusd_usdt.values)],
}).T.rename(columns={0:'share of consecutive blocks where value changed'})
lag=pd.DataFrame({k:(df.block_number-df['qblock_'+k]).describe(percentiles=[.5,.99,.999]) for k in ['cbbtc_wbtc','tbtc_wbtc','crvusd_usdc','crvusd_usdt']}).T
agedesc=pd.DataFrame({k:df[k].describe(percentiles=[.5,.95,.99,.999]) for k in ['age_wbtcusdt','age_btcusdt','age_usdt_usd']}).T
# ---------- per-series stats
def unchanged_runs(p,fr):
    # runs of identical consecutive slot prices
    same=np.r_[False,np.diff(p)==0]
    runs=[];i=0;N=len(p)
    while i<N:
        if same[i]:
            j=i
            while j<N and same[j]: j+=1
            runs.append((i-1,j-i+1)); i=j  # start slot, length in slots (including first)
        else: i+=1
    return runs
ser_rows=[]
for s in S:
    p=Z[s]['price']; fr=Z[s]['fresh']
    assert (np.diff(t)==12).all()
    r=np.diff(np.log(p))
    ur=unchanged_runs(p,fr)
    ul=np.array([x[1] for x in ur]) if ur else np.array([0])
    topu=sorted(ur,key=lambda x:-x[1])[:5]
    ar=np.abs(r); o=np.argsort(-ar)[:10]
    ser_rows.append(dict(s=s,p=p,r=r,zero=float((r==0).mean()),
        zero_fresh=float((r[fr[1:]&fr[:-1]]==0).mean()),topu=topu,ul=ul,o=o,ar=ar,pmin=p.min(),pmax=p.max(),
        pminat=t[p.argmin()],pmaxat=t[p.argmax()],
        q=np.quantile(ar,[.5,.99,.999,.9999])))
# ---------- RV table
INT={'12s':1,'1min':5,'5min':25,'1h':300,'1d':7200}
YEAR=365.25*86400
mon=pd.to_datetime(t,unit='s',utc=True).strftime('%Y-%m')
months=sorted(set(mon))
rows=[]
for s in S:
    lp=np.log(Z[s]['price'])
    for m in months:
        ix=np.where(mon==m)[0]
        for nm,k in INT.items():
            sub=lp[ix[0]:ix[-1]+1:k]
            r=np.diff(sub)
            if len(r)==0: continue
            rv=float((r**2).sum()); ann=rv*YEAR/(len(r)*k*12)
            rows.append(dict(series=s,month=m,interval=nm,interval_s=k*12,n_returns=len(r),frac_zero_returns=float((r==0).mean()),
                             rv_sum=rv,rv_annualized=ann,rv_over_8_pct_per_year=ann/8*100))
rv=pd.DataFrame(rows); rv.to_csv(f'{OUT}/rv_signature_by_month.csv',index=False)
# ---------- README
w('# Market price inputs: crvUSD per wrapper token, 12-second slot grid\n')
w('## How to read this document\n\n**What it is.** The four 12-second price series that drive the simulator in README.md (section 2, Prices), with the facts needed to judge them: how each is assembled, how often it actually changes, gaps, and realized variance by month. Built in December 2026 from primary data that is not part of this repository. It supports README.md section 3.4, which compares fees with the loss to arbitrage measured on BTC/USD and on each wrapper series; the tables here show why the wrapper series carry extra 12-second variance (their legs update at different rates).\n\n| Term | Meaning |\n|---|---|\n| wrapper | one of the three BTC tokens held by the pools: WBTC, cbBTC or tBTC |\n| wrapper series | the price of the wrapper in crvUSD (`wbtc_crvusd` and so on), in crvUSD per token; README.md calls it the wrapper own-price series |\n| `btc_usd` | BTC/USD, in US dollars; README.md uses it unless it says otherwise |\n| slot, fresh, forward-filled | a slot is one 12-second step of the grid; it is fresh if an Ethereum block exists in it, and forward-filled (the previous price repeated) if not |\n| log return | ln(price at the end of a slot / price at its start), a plain fraction (0.01 is 1 point) |\n| RV | realized variance: the sum of squared log returns inside a calendar month at the stated sampling interval, annualised (a fraction of variance per year, not a volatility and not a percentage) |\n| RV/8 | annualised RV divided by 8, in percent per year; the constant-product loss to arbitrage that README.md uses as its yardstick |\n\n')
w('All files here are derived data; built by `scripts/build_series.py` then `scripts/analyze.py` (run in that order, `uv run --no-project --with numpy --with pandas --with pyarrow python scripts/<name>.py`). No primary data was downloaded or written for these files (primary data is not part of this repository).\n')
w('## Files\n')
w('| file | contents |\n|---|---|')
for s in S: w(f'| `{FILE[s]}_12s.npz` | {NAME[s]} |')
w('| `rv_signature_by_month.csv` | realized variance table (long format) |\n')
w('Schema of every npz: `t` int64 unix seconds, strictly increasing, 12 s apart, every value is 11 mod 12 (Ethereum slot times); `price` float64; `fresh` bool (True: an Ethereum block with this slot timestamp exists in the panel, False: no block in that slot, price forward-filled from the previous slot); `block` int64 (block number of the row used; for forward-filled slots, the last earlier block). `fresh` and `block` are identical across the four files.\n')
w('## Source and construction\n')
w('Source: `v2/block_panel.parquet` of the block-level price panel (primary data, not part of this repository; the scripts read it from the directory named by `VH_DATASETS`) (rows with `t_utc_s` >= 2025-09-23 00:00:00 UTC, blocks 23,422,006 to 26,517,182) concatenated with `v2_extension_to_26562877/block_panel.parquet` of the same panel (blocks 26,517,183 to 26,562,877, 2026-11-29 to 2026-12-05). The extension reproduces the earlier extension exactly on shared blocks per the manifest, so `v2_extension_to_26557225` is not used. `v1` is not used (it lacks the quotes of 2025-09-23 00:00 to 22:58). Block numbers are contiguous across the join (asserted). The panel carries no NaN in the used columns.\n')
w('Formulas, per block row: `wbtc_crvusd = WBTC_USD / crvUSD_USD`, `cbbtc_crvusd = cbBTC_USD / crvUSD_USD`, `tbtc_crvusd = tBTC_USD / crvUSD_USD`, `btc_usd = BTC_USD` (as stored). The panel stamps a block row with the block\'s own timestamp but uses only observations available strictly before it (Curve quote of the previous block, Binance seconds before the stamp, last completed Coinbase minute), per the README of the panel itself (not part of this repository).\n')
w(f'Coverage: {ts(t[0])} to {ts(t[-1])} UTC, {n:,} slots, {int(fresh.sum()):,} fresh, {int(miss.sum()):,} forward-filled ({miss.mean()*100:.3f} percent). Earliest stored date is 2025-09-23 (panel block grid start); latest stored block is 26,562,877. Nothing is missing from the store for this range.\n')
w('## How the underlying marks are formed (read this before using 12 s variance)\n')
w('* WBTC/USD = Binance WBTCUSDT last non-empty second x Coinbase USDT-USD last completed 1-minute candle. WBTCUSDT trades sparsely: the age of the last Binance WBTC trade at a block has the distribution below.')
w('* cbBTC/USD and tBTC/USD = WBTC/USD x a Curve cross (cbBTC/WBTC and tBTC/WBTC `get_dy` of one whole token each way, sqrt of forward/reverse, fee cancelled). No CEX market exists for cbBTC or tBTC, so their USD marks are the WBTC mark times an on-chain cross; their price moves are WBTC (sparse Binance) plus the Curve cross.')
w('* crvUSD/USD = sqrt(q_USDC x USDCUSDT x q_USDT) x USDT/USD from two Curve crvUSD pools, Binance USDCUSDT and Coinbase USDT-USD (a 1-minute candle, so it changes at most once a minute).')
w('* BTC/USD = Binance BTCUSDT last non-empty second x Coinbase USDT-USD 1-minute.')
w('* Each wrapper/crvUSD series therefore mixes legs with different update rates. The table gives the share of consecutive blocks (12 s) on which each component value actually changed (block grid, blocks with consecutive timestamps and gaps alike):\n')
w(comp.to_markdown(floatfmt='.4f') if False else '| component | share of consecutive blocks where value changed |\n|---|---|\n'+'\n'.join(f'| {k} | {v:.4f} |' for k,v in comp.iloc[:,0].items()))
w('\nNote: the Curve cbBTC/WBTC and tBTC/WBTC crosses change on only a small share of blocks (table above): these marks move only when a trade or rebalance changes the pool quote, so the wrapper-specific part of cbBTC and tBTC is a step series on a thin venue. The WBTC/USD leg is a Binance trade price that is stale for a median of 24 s. The USDT-USD factor cancels in the ratio wrapper/crvUSD. The crvUSD leg changes on 62 percent of blocks (Curve quotes and Binance USDCUSDT), and its quote noise is part of every wrapper/crvUSD series; at 12 s the wrapper/crvUSD RV exceeds the BTC/USD RV in most months and falls toward it at longer intervals (see tables).\n')
w('\nBlocks since the Curve quote was taken (`block_number - qblock`):\n')
w('| quote | mean | median | 99th | 99.9th | max |\n|---|---|---|---|---|---|')
for k,r_ in lag.iterrows(): w(f"| {k} | {r_['mean']:.3f} | {r_['50%']:.0f} | {r_['99%']:.0f} | {r_['99.9%']:.0f} | {r_['max']:.0f} |")
w('\nAge in seconds of the underlying Binance / Coinbase observation at each block:\n')
w('| source | median | 95th | 99th | 99.9th | max |\n|---|---|---|---|---|---|')
for k,r_ in agedesc.iterrows(): w(f"| {k} | {r_['50%']:.3f} | {r_['95%']:.3f} | {r_['99%']:.3f} | {r_['99.9%']:.3f} | {r_['max']:.1f} |")
w('\nMeasured on the final 12 s series (share of consecutive slots with exactly zero log return; second column restricts to pairs where both slots are fresh):\n')
w('| series | zero-return share, all slots | both slots fresh | median abs 12 s log return | 99th | 99.9th | 99.99th |\n|---|---|---|---|---|---|---|')
for d in ser_rows: w(f"| {FILE[d['s']]} | {d['zero']:.4f} | {d['zero_fresh']:.4f} | {d['q'][0]:.2e} | {d['q'][1]:.2e} | {d['q'][2]:.2e} | {d['q'][3]:.2e} |")
w('\nMeaning: where the zero-return share is high, the 12 s grid is carrying a mark that did not move in that slot (trade-less WBTCUSDT second, Coinbase 1-minute USDT-USD) and 12 s realized variance is understated relative to a continuously observed price; compare the RV signature tables below (RV that rises with the sampling interval at short intervals is the footprint of this).\n')
w('## Gaps (slots with no block; forward-filled)\n')
w('Identical for all four series. Gap length is the number of consecutive empty slots (a run of k empty slots means a k+1 slot = 12(k+1) s step between blocks).\n')
w('| missing slots in a row | number of runs | slots |\n|---|---|---|')
for k,v in gap_dist.items(): w(f'| {k} | {v} | {k*v} |')
w(f'\nTotal runs {len(rl):,}, total missing slots {int(rl.sum()):,}. Longest runs, one by one:\n')
w('| first empty slot (UTC) | empty slots | duration s |\n|---|---|---|')
for i,k in top: w(f'| {ts(t[i])} | {k} | {12*k} |')
w('\nNo block-grid gap is a data outage: blocks are contiguous (every block number present); empty slots are missed Ethereum proposals only.\n')
w('## Per-series facts\n')
for d in ser_rows:
    s=d['s']
    w(f"### {FILE[s]} ({NAME[s]})\n")
    w(f"* price range {d['pmin']:.6g} at {ts(d['pminat'])} to {d['pmax']:.6g} at {ts(d['pmaxat'])}; first {d['p'][0]:.6g}, last {d['p'][-1]:.6g}.")
    ul=d['ul']
    w(f"* runs of exactly unchanged price: {len(ul):,} runs, median length {int(np.median(ul))} slots, 99th pct {int(np.quantile(ul,.99))}, longest below.")
    for st,k in d['topu']: w(f"  * unchanged {k} slots ({12*k} s) from {ts(t[st])}")
    w('* Largest absolute 12 s log returns (listed, not removed; whether any is a data error is your call):')
    w('\n  | slot end (UTC) | block | log return | slot fresh, prev fresh |\n  |---|---|---|---|')
    for o in d['o']:
        w(f"  | {ts(t[o+1])} | {int(Z[s]['block'][o+1])} | {d['r'][o]:+.5f} | {bool(Z[s]['fresh'][o+1])}, {bool(Z[s]['fresh'][o])} |")
    w('')
w('## Realized variance signature by calendar month\n')
w('Definition: for each series and month, take the slots of that month, sub-sample every k-th slot from the first slot of the month (12 s, 1 min = 5 slots, 5 min = 25, 1 h = 300, 1 d = 7200), sum squared log returns within the month; annualized = sum x (365.25 d / covered seconds), covered seconds = number of returns x interval. RV/8 = annualized RV / 8, in percent per year (annualized variance, so the percent is of variance, not of vol). Sep 2025 starts on the 23rd and Dec 2026 ends on the 5th. Number of returns and zero-return shares are in the CSV (`n_returns`, `frac_zero_returns`). Forward-filled slots enter as zero returns.\n')
hdr='| month | '+' | '.join(f'RV {k}' for k in INT)+' | '+' | '.join(f'RV/8 {k} %' for k in INT)+' |\n|'+'---|'*(1+2*len(INT))
for s in S:
    w(f'### {FILE[s]}\n'); w(hdr)
    x=rv[rv.series==s]
    for m in months:
        y=x[x.month==m].set_index('interval')
        w(f'| {m} | '+' | '.join(f"{y.loc[k,'rv_annualized']:.4g}" if k in y.index else '' for k in INT)+' | '+' | '.join(f"{y.loc[k,'rv_over_8_pct_per_year']:.4g}" if k in y.index else '' for k in INT)+' |')
    w('')
open(f'{OUT}/README.md','w').write('\n'.join(L))
