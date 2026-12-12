"""Build 12-second slot series (crvUSD per wrapper token, and BTC/USD) from the registered wrapper panel.
Read-only on ~/datasets; writes npz next to this script's parent dir."""
import pandas as pd, numpy as np, os
import os
D=os.environ.get('VH_DATASETS', '/home/george/datasets')+'/wrapper_panel/'
OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START=1758585600  # 2025-09-23 00:00:00 UTC
cols=['block_number','t_utc_s','WBTC_USD','cbBTC_USD','tBTC_USD','crvUSD_USD','BTC_USD']
a=pd.read_parquet(D+'v2/block_panel.parquet',columns=cols); a=a[a.t_utc_s>=START]
b=pd.read_parquet(D+'v2_extension_to_26562877/block_panel.parquet',columns=cols)
df=pd.concat([a,b],ignore_index=True)
assert df.block_number.is_unique and (df.block_number.diff().dropna()==1).all()
assert (df.t_utc_s.diff().dropna()>0).all() and (df.t_utc_s%12==11).all()
assert not df[cols].isna().any().any()
t0,t1=int(df.t_utc_s.iloc[0]),int(df.t_utc_s.iloc[-1])
grid=np.arange(t0,t1+1,12,dtype=np.int64)
idx=((df.t_utc_s.values-t0)//12).astype(np.int64)
fresh=np.zeros(len(grid),bool); fresh[idx]=True
# last observed block index for each slot (forward fill)
src=np.full(len(grid),-1,np.int64); src[idx]=np.arange(len(df)); src=np.maximum.accumulate(src)
assert (src>=0).all()
blk=df.block_number.values[src]
def save(name,price):
    p=price[src]
    np.savez(f'{OUT}/{name}_12s.npz',t=grid,price=p,fresh=fresh,block=blk)
    print(name,len(grid),'fresh',fresh.sum(),'ffill',(~fresh).sum())
crv=df.crvUSD_USD.values
for n,c in [('wbtc','WBTC_USD'),('cbbtc','cbBTC_USD'),('tbtc','tBTC_USD')]:
    save(f'{n}_crvusd',df[c].values/crv)
save('btc_usd',df.BTC_USD.values)
# component table for diagnostics
pass
