#!/usr/bin/env python
"""Stage 9: term-by-term accounting of the pool result, chain and simulator, every pool, both driving prices, from stored data.

For a window [t0, t] (all in natural-log growth, per LP share, relative to t0):

  M1   = ln virtual-price growth (xcp per share)
  F    = ln fee counter growth (xcp_profit; chain: ln(1 + (xcp_profit(t) - xcp_profit(t0)) / vp(t0)))
  Fsw  = chain only: sum over swaps of fee_crvusd / pool value before the swap
  D    = donations: sum ln(1 + donation value / pool value before) (simulator: cumulative ln of the boost factor)
  R    = F + D - M1            xcp given up at re-pegs (defined as the residual of the virtual-price account)
  Open = M1 - M3               loss not yet booked: value at the external price against xcp, a function of A and z = ln(P/scale)
  M3   = ln V / (V0 sqrt(P/P0))        marked gain
  H    = ln cosh(x/2) = M3 - M4        50/50 HODL against sqrt, x = ln(P/P0)
  M4   = ln V / (V0 (1 + P/P0)/2)      LP against HODL
  so  M4 = F + D - R - Open - H   exactly (R and Open are defined by it; the check is that Open is the function of z it should be).

Reference quantities on the same clock:
  RV8  = cumulative realized variance / 8 of the driving price (12 s returns)
  cRV8 = sum c(z) dRV/8, c = depth of the curve at distance z from the scale (table depth_table_A5_A9.csv; 1 for constant product)
         chain: z on the 12 s grid (cRV8_12s) and z sampled hourly at the start of each hour (cRV8); simulator: hourly only.
  leak = F - cRV8;  unlev = RV8 - H;  lev = (cRV8 - RV8) - R - Open;  M4 = leak + unlev + lev + D.

Chain state at t = end state of the last event block with timestamp <= t, supply = lp_supply - unlocked donation shares (s03).
kind 'sched' = state-carrying runs with the parameter schedule (stage 10-12).
Chain series are evaluated at the hourly timestamps of the simulator series of the same unit and driver.

  ./py ../runs/scripts/s09_terms.py
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import s03_onchain as oc

T = f"{RUNS}/tables"


def cum_at(ts_events, vals, t):
    """cumulative sum of vals over events with ts <= t (events sorted by ts)."""
    c = np.r_[0.0, np.cumsum(vals)]
    return c[np.searchsorted(ts_events, t, side="right")]


def chain_series(pool, driver, tt):
    ch = oc.Chain(pool)
    A = A_OF[ver_of(pool)]
    cfn = oc.depth_fn(A)
    t_all, p_all = market(source_name(pool, driver))
    t0, t1 = int(tt[0]), int(tt[-1])
    m = (t_all >= t0) & (t_all <= t1)
    t, p = t_all[m], p_all[m]
    sl = np.searchsorted(t, tt)
    assert (t[sl] == tt).all()
    ii = ch.idx(tt); pp = p[sl]
    Su, _ = ch.supplies(ii, tt)
    S = Su["eff"]
    V = (ch.b0[ii] + ch.b1[ii] * pp) / S
    vps = ch.xcp[ii] / S
    x = np.log(pp / pp[0])
    M1 = np.log(vps / vps[0])
    M3 = np.log(V / V[0]) - 0.5 * x
    H = np.log(np.cosh(x / 2))
    F = np.log1p((ch.xp[ii] - ch.xp[ii[0]]) / ch.vp[ii[0]])
    s = swaps(pool); ok = np.isfinite(s.fee_crvusd / s.pool_value_before_crvusd).values
    fs = cum_at(s.ts.values[ok], (s.fee_crvusd / s.pool_value_before_crvusd).values[ok], tt)
    d = donations(pool); r = (d.value_crvusd / d.pool_value_before_crvusd).values; ok = np.isfinite(r)
    dc = cum_at(d.ts.values[ok], np.log1p(r[ok]), tt)
    # depth-weighted realized variance
    zf = np.log(p / ch.scale[ch.idx(t)])
    r2 = np.r_[0.0, np.diff(np.log(p)) ** 2]
    rv8 = np.cumsum(r2) / 8
    crv_full = np.cumsum(np.r_[0.0, cfn(zf[:-1]) * r2[1:]]) / 8
    z = zf[sl]
    crv_h = np.r_[0.0, np.cumsum(cfn(z[:-1]) * np.diff(rv8[sl]))]
    return pd.DataFrame(dict(t=tt, x=x, M1=M1, F=F, Fsw=fs - fs[0], D=dc - dc[0], M3=M3, H=H, M4=M3 - H, z=z,
                             scale=ch.scale[ii], RV8=rv8[sl], cRV8=crv_h, cRV8_12s=crv_full[sl]))


def sim_series(g, A):
    cfn = oc.depth_fn(A)
    g = g.sort_values("i")
    rv8 = g.rv_cum.values / 8
    z = g.z.values
    crv = np.r_[0.0, np.cumsum(cfn(z[:-1]) * np.diff(rv8))]
    return pd.DataFrame(dict(t=g.t.values, x=g.x_net.values, M1=g.lnM1.values, F=g.lnM2.values, Fsw=np.nan, D=g.donation_log.values,
                             M3=g.lnM3.values, H=g.lnM3.values - g.lnM4.values, M4=g.lnM4.values, z=z, scale=np.nan,
                             RV8=rv8, cRV8=crv, cRV8_12s=np.nan))


def finish(df):
    df["R"] = df.F + df.D - df.M1
    df["Open"] = df.M1 - df.M3
    df["leak"] = df.F - df.cRV8
    df["unlev"] = df.RV8 - df.H
    df["lev"] = (df.cRV8 - df.RV8) - df.R - df.Open
    df["days"] = (df.t - df.t.iloc[0]) / 86400.0
    return df


TERMS = ["F", "D", "R", "M1", "Open", "M3", "H", "M4", "leak", "unlev", "lev", "cRV8", "RV8", "z"]


def main():
    out, term, resid, skipped = [], [], [], []
    for kind in ["life", "regime", "legacy_cut", "sched"]:
        f = f"{T}/sim_sched_series.parquet" if kind == "sched" else f"{T}/sim_P0_series_{kind}.parquet"
        if not os.path.exists(f):
            print("keep stored rows of", kind, "(no", f, ")"); skipped.append(kind); continue
        sim = pd.read_parquet(f)
        sim = sim[sim.cid.str.startswith("A|real|") | sim.cid.str.startswith("A|nat|") | sim.cid.str.startswith("cp|real|")]
        for (unit, src), gu in sim.groupby(["unit", "source"], sort=False):
            window, pool = unit.split("__")
            driver = driver_of_source(src)
            A = A_OF[ver_of(pool)]
            tt = np.sort(gu.t.unique())
            c = finish(chain_series(pool, driver, tt)); c["src"] = "chain"
            parts = [c]
            for cid, g in gu.groupby("cid", sort=False):
                s = finish(sim_series(g, A if cid.startswith("A|") else None)); s["src"] = cid
                assert len(s) == len(c) and (s.t.values == c.t.values).all(), (unit, src, cid)
                parts.append(s)
                dd = {k: s[k].values - c[k].values for k in TERMS}
                for k in TERMS:
                    j = int(np.argmax(np.abs(dd[k])))
                    resid.append(dict(pool=pool, window=window, kind=kind, driver=driver, cid=cid, term=k, chain_end=c[k].iloc[-1],
                                      sim_end=s[k].iloc[-1], sim_minus_chain_end=dd[k][-1], rms=float(np.sqrt(np.mean(dd[k] ** 2))),
                                      min=dd[k].min(), max=dd[k].max(), t_maxabs=pd.to_datetime(c.t.iloc[j], unit="s", utc=True).isoformat(),
                                      mean_abs_z_chain=float(np.abs(c.z).mean()), mean_abs_z_sim=float(np.abs(s.z).mean())))
            for p_ in parts:
                p_.insert(0, "driver", driver); p_.insert(0, "kind", kind); p_.insert(0, "window", window); p_.insert(0, "pool", pool)
                last = p_.iloc[-1].to_dict()
                last["mean_abs_z"] = float(np.abs(p_.z).mean()); last["c_bar_rv"] = last["cRV8"] / last["RV8"] if last["RV8"] > 0 else np.nan
                term.append(last)
                # keep daily rows (every 24th hourly row and the last) in the series table
                keep = np.unique(np.r_[np.arange(0, len(p_), 24), len(p_) - 1])
                out.append(p_.iloc[keep])
            print(unit, driver, len(parts) - 1, "sim configs", flush=True)
    ser = pd.concat(out, ignore_index=True); te = pd.DataFrame(term); rs = pd.DataFrame(resid)
    if skipped:   # kinds whose simulator series are not present here: keep their rows from the stored tables
        def keep(new, path, read):
            if not os.path.exists(path):
                return new
            old = read(path); old = old[old.kind.isin(skipped)]
            return pd.concat([old, new], ignore_index=True)
        ser = keep(ser, f"{T}/terms_daily_series.parquet", pd.read_parquet)
        te = keep(te, f"{T}/terms_terminal.csv", pd.read_csv); rs = keep(rs, f"{T}/terms_sim_minus_chain.csv", pd.read_csv)
    ser.to_parquet(f"{T}/terms_daily_series.parquet"); te.to_csv(f"{T}/terms_terminal.csv", index=False)
    rs.to_csv(f"{T}/terms_sim_minus_chain.csv", index=False)
    print(len(ser), len(te), len(rs))


if __name__ == "__main__":
    main()
