#!/usr/bin/env python
"""Stage 3: on-chain side of the comparison, same windows (runs/tables/windows.csv), same normalisation, both driving prices.

Per (window unit, driving price) one row of measures (runs/tables/onchain_measures.csv/.parquet), the daily series of the
life windows (onchain_daily_series.parquet), swap facts by window (onchain_swap_facts.csv), window-start state
(onchain_window_start_state.csv).

Definitions (window [t0, t1], t on the 12 s grid, P(t) = driving price at the slot, state(t) = end state of the last event
block with timestamp <= t; flows are events with t0 < timestamp <= t1)

 supply used for value per LP share:  S_eff(t) = lp_supply - donation_unlocked_shares(t)   (PRIMARY, suffix none/_eff)
   lp_supply (totalSupply) includes the shares the pool minted to itself for donations (donation_shares).  They are released
   (burned) linearly over 7 days, so the claim of the holders on pool value rises as shares unlock.  The contract itself
   evaluates re-pegs on the supply without the unlocked donation shares, and the unlocked amount at any time t is known from
   the stored fields (formula below, reproduces the stored column to 1e-13).  Variants reported: _all (divide by lp_supply:
   stored virtual_price, donations enter only when released and burned at an operation) and _exall (divide by lp_supply -
   donation_shares: donations count at once, locked claim ignored).
   unlocked(t) = min(ds, ds (t - last_release)/duration) * (1 - clip((expiry - t)/period, 0, 1))
 V(t) = (bal_crvusd + bal_asset P(t)) / S(t)   value per LP share marked at the external price
 lnM1 = ln(vp(t1)/vp(t0)), vp = xcp / S  (all: stored virtual_price)
 lnM2 = ln(1 + (xcp_profit(t1) - xcp_profit(t0)) / vp(t0))   (the simulator's xcp_profit starts at 1 with vp 1 and adds increments
        relative to the initial xcp; on chain increments are in units of vp, so they are scaled by the start vp); lnM2_ratio = ln(xp1/xp0)
 lnM3 = ln( V(t1) / (V(t0) sqrt(P1/P0)) )     lnM4 = ln( V(t1) / (V(t0) (1+P1/P0)/2) )
 lnM5_rule = ln( V(t1)/V(t0) / B_rule )  with the harness benchmark family (5 bp, one leg) on the driving price of the window
 donations (log growth) = sum ln(1 + donation value / pool value before), pool value at price_scale; ratio_sum = sum of the ratios
 fee income = sum fee_crvusd / pool value before the swap; turnover = sum volume_crvusd / pool value before the swap
 time-average |ln(P/price_scale)| over the 12 s grid; RV = sum of squared 12 s log returns of the driving price; units = / (RV/8)

  ./py ../runs/scripts/s03_onchain.py [--procs 24]
"""
import argparse, os, sys, json
import multiprocessing as mp
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import benchmarks, measures

T = f"{RUNS}/tables"
_depth = {}


def depth_fn(A):
    if A is None or not np.isfinite(A):
        return lambda z: np.ones_like(np.asarray(z, float))
    if A not in _depth:
        d = pd.read_csv(f"{T}/depth_table_A5_A9.csv")
        d = d[(d.curve == "stableswap") & (d.A == A) & (d.z >= 0)].sort_values("z")
        _depth[A] = (d.z.values, d.c.values)
    zz, cc = _depth[A]
    return lambda z: np.interp(np.abs(z), zz, cc)


class Chain:
    def __init__(self, pool):
        e = events(pool)
        self.pool = pool
        self.ts = e.ts.values
        self.b0 = e.bal_crvusd.values; self.b1 = e.bal_asset.values
        self.supply = e.lp_supply.values; self.vp = e.virtual_price.values
        self.xp = e.xcp_profit.values; self.scale = e.price_scale.values
        self.xcp = self.vp * self.supply
        self.ds = e.donation_shares.values
        self.lr = e.last_donation_release_ts.values.astype(float)
        self.du = e.donation_duration_s.values.astype(float)
        self.ex = e.donation_protection_expiry_ts.values.astype(float)
        self.pe = e.donation_protection_period_s.values.astype(float)
        self.val_scale = e.pool_value_crvusd_at_price_scale.values

    def idx(self, t):
        return np.searchsorted(self.ts, t, side="right") - 1

    def unlocked(self, i, t):
        t = np.asarray(t, float)
        base = np.minimum(self.ds[i], self.ds[i] * (t - self.lr[i]) / self.du[i])
        prot = 1.0 - np.clip((self.ex[i] - t) / self.pe[i], 0, 1)
        return base * prot

    def supplies(self, i, t):
        u = self.unlocked(i, t)
        return {"all": self.supply[i], "eff": self.supply[i] - u, "exall": self.supply[i] - self.ds[i]}, u


def hourly_idx(n, stride=300):
    idx = np.arange(0, n, stride)
    if idx[-1] != n - 1:
        idx = np.concatenate([idx, [n - 1]])
    return idx


def one(args):
    wrow, driver = args
    pool = wrow["pool"]; unit = wrow["unit"]
    ch = Chain(pool)
    A = A_OF[ver_of(pool)]
    src = source_name(pool, driver)
    t_all, p_all = market(src)
    m = (t_all >= wrow["start_ts"]) & (t_all <= wrow["end_ts"])
    t, p = t_all[m], p_all[m]
    n = len(t)
    t0, t1 = int(t[0]), int(t[-1])
    i0 = ch.idx(t0); i1 = ch.idx(t1)
    S0, u0 = ch.supplies(i0, t0); S1, u1 = ch.supplies(i1, t1)
    P0, P1 = p[0], p[-1]
    fam = benchmarks.default_family(p, 12, 5e-4, 1)
    Bt = {k: float(v.value(np.array([n - 1]))[0]) for k, v in fam.items()}
    rv = measures.realized_variance(p); rv8 = rv / 8.0
    xnet = float(np.log(P1 / P0))
    row = dict(unit=unit, pool=pool, window=wrow["window"], kind=wrow["kind"], driver=driver, source=src, start_ts=t0, end_ts=t1,
               days=(t1 - t0) / 86400.0, n_slots=n, rv=rv, rv8=rv8, x_net=xnet, vr_hold=xnet ** 2 / rv if rv > 0 else np.nan,
               P0=P0, P1=P1)
    for lab, key in [("", "eff"), ("_all", "all"), ("_exall", "exall")]:
        V0 = (ch.b0[i0] + ch.b1[i0] * P0) / S0[key]; V1 = (ch.b0[i1] + ch.b1[i1] * P1) / S1[key]
        row["lnM3" + lab] = np.log(V1 / (V0 * np.sqrt(P1 / P0)))
        row["lnM4" + lab] = np.log(V1 / (V0 * 0.5 * (1 + P1 / P0)))
        row["V_over_V0" + lab] = V1 / V0
        row["lnM1" + lab] = np.log((ch.xcp[i1] / S1[key]) / (ch.xcp[i0] / S0[key]))
        if lab == "":
            for k in fam:
                row["lnM5_" + k] = np.log(V1 / V0 / Bt[k])
            best = max(Bt, key=Bt.get)
            row["best_rule"] = best
            row["lnM5_best"] = row["lnM5_" + best]
    vp0 = ch.vp[i0]
    row["lnM2"] = float(np.log1p((ch.xp[i1] - ch.xp[i0]) / vp0))
    row["lnM2_ratio"] = float(np.log(ch.xp[i1] / ch.xp[i0]))
    row["vp0"] = vp0; row["xcp_profit0"] = ch.xp[i0]; row["xcp_profit1"] = ch.xp[i1]
    # flows
    s = swaps(pool); sw = s[(s.ts > t0) & (s.ts <= t1)]
    Vb = sw.pool_value_before_crvusd.values
    row["n_swaps"] = len(sw)
    row["turnover"] = float((sw.volume_crvusd.values / Vb).sum())
    row["fee_income"] = float((sw.fee_crvusd.values / Vb).sum())
    row["volume_crvusd"] = float(sw.volume_crvusd.sum()); row["fee_income_crvusd"] = float(sw.fee_crvusd.sum())
    row["fee_rate_vw"] = float((sw.fee_rate * sw.volume_crvusd).sum() / sw.volume_crvusd.sum()) if len(sw) else np.nan
    row["turnover_over_start_value"] = row["volume_crvusd"] / ch.val_scale[i0]
    dn = donations(pool); dg = dn[(dn.ts > t0) & (dn.ts <= t1)]
    r = (dg.value_crvusd / dg.pool_value_before_crvusd).values
    r = r[np.isfinite(r)]
    row["n_donations"] = len(dg); row["donations"] = float(np.log1p(r).sum()); row["donations_ratio_sum"] = float(r.sum())
    row["donation_value_crvusd"] = float(dg.value_crvusd.sum())
    row["donation_rate_per_year"] = row["donations"] / ((t1 - t0) / YEAR_S)
    row["n_moves_swaps"] = int(sw.price_scale_moved.sum()); row["abs_move_swaps"] = float(sw.log_move_price_scale.abs().sum())
    ev_idx = np.arange(i0 + 1, i1 + 1)
    if len(ev_idx):
        ps = np.r_[ch.scale[i0], ch.scale[ev_idx]]
        d = np.diff(np.log(ps))
        row["n_moves_blocks"] = int((d != 0).sum()); row["abs_move_blocks"] = float(np.abs(d).sum())
    else:
        row["n_moves_blocks"] = 0; row["abs_move_blocks"] = 0.0
    lq = liquidity(pool); lw = lq[(lq.ts > t0) & (lq.ts <= t1)]
    row["lp_deposits_crvusd"] = float(lw.value_crvusd[lw.value_crvusd > 0].sum()); row["lp_withdrawals_crvusd"] = float(-lw.value_crvusd[lw.value_crvusd < 0].sum())
    row["n_liquidity_ops"] = len(lw)
    row["pool_value_start"] = float(ch.val_scale[i0]); row["pool_value_end"] = float(ch.val_scale[i1])
    row["lp_supply_start"] = float(ch.supply[i0]); row["lp_supply_end"] = float(ch.supply[i1])
    row["donation_shares_start"] = float(ch.ds[i0]); row["donation_shares_end"] = float(ch.ds[i1])
    # time-average deviation and depth
    ii = ch.idx(t)
    z = np.log(p / ch.scale[ii])
    dt = np.diff(t).astype(float)
    row["z0"] = float(z[0]); row["z1"] = float(z[-1])
    row["mean_abs_dev"] = float((np.abs(z[1:]) * dt).sum() / (t1 - t0)) if n > 1 else np.nan
    hi = hourly_idx(n)
    row["c_bar"] = float(depth_fn(A)(z[hi]).mean())
    row["c_bar_cp"] = 1.0
    # references (same formulas as harness.measures)
    sig = np.sqrt(rv / (n - 1)) if n > 1 else np.nan
    f = row["fee_rate_vw"]
    row["sigma_step"] = sig
    row["kappa_window"] = float(measures.kappa_of(f, sig)) if np.isfinite(f) else np.nan
    row["ref_kappa_window"] = row["kappa_window"] * rv8
    row["ref_c_kappa_window"] = row["c_bar"] * row["ref_kappa_window"]
    # units
    for k in list(row):
        if k.startswith("lnM") or k in ("donations", "fee_income", "donations_ratio_sum") or k.startswith("ref_"):
            if isinstance(row[k], (float, np.floating)):
                row[k + "_u"] = row[k] / rv8 if rv8 > 0 else np.nan
    # daily series for life windows
    series = None
    if wrow["kind"] == "life":
        tt = np.arange((t0 // 86400 + 1) * 86400, t1, 86400)
        slots = np.unique(np.concatenate([[0], np.searchsorted(t, tt, side="left"), [n - 1]]))
        slots = slots[slots < n]
        tt = t[slots]; pp = p[slots]; ii2 = ch.idx(tt)
        Su, uu = ch.supplies(ii2, tt)
        Vv = (ch.b0[ii2] + ch.b1[ii2] * pp) / Su["eff"]
        V0e = (ch.b0[i0] + ch.b1[i0] * P0) / S0["eff"]
        series = pd.DataFrame(dict(unit=unit, pool=pool, driver=driver, t=tt, days=(tt - t0) / 86400.0, P=pp,
                                   lnM1=np.log((ch.xcp[ii2] / Su["eff"]) / (ch.xcp[i0] / S0["eff"])),
                                   lnM1_all=np.log(ch.vp[ii2] / ch.vp[i0]),
                                   lnM2=np.log1p((ch.xp[ii2] - ch.xp[i0]) / vp0),
                                   lnM3=np.log(Vv / (V0e * np.sqrt(pp / P0))), lnM4=np.log(Vv / (V0e * 0.5 * (1 + pp / P0))),
                                   z=np.log(pp / ch.scale[ii2]), pool_value=ch.val_scale[ii2],
                                   rv_cum=measures.cum_rv(p)[slots]))
        series["rv8_cum"] = series.rv_cum / 8.0
    return row, series


def swap_facts(wrow):
    pool = wrow["pool"]; t0, t1 = wrow["start_ts"], wrow["end_ts"]
    s = swaps(pool); sw = s[(s.ts > t0) & (s.ts <= t1)].copy()
    Vb = sw.pool_value_before_crvusd
    sw["turn"] = sw.volume_crvusd / Vb; sw["fee_v"] = sw.fee_crvusd / Vb
    sw["moved"] = sw.price_scale_moved.astype(int)
    out = []
    tot_t, tot_f, tot_n = sw.turn.sum(), sw.fee_v.sum(), len(sw)

    def add(fact, val, g):
        out.append(dict(unit=wrow["unit"], pool=pool, window=wrow["window"], fact=fact, value=val, n_swaps=len(g),
                        volume_crvusd=float(g.volume_crvusd.sum()), turnover=float(g.turn.sum()), fee_income=float(g.fee_v.sum()),
                        share_of_turnover=float(g.turn.sum() / tot_t) if tot_t else np.nan,
                        share_of_fee_income=float(g.fee_v.sum() / tot_f) if tot_f else np.nan, n_price_scale_moves=int(g.moved.sum()),
                        sum_abs_log_move=float(g.log_move_price_scale.abs().sum())))

    add("all", "all", sw)
    for fact, mask in [("tx_has_other_venue_swap_event", sw.n_swap_events_other_venues > 0), ("tx_has_cow_trade", sw.n_cow_trade_events > 0),
                       ("tx_has_yb_lt_or_levamm_log", (sw.n_receipt_logs_from_yb_lt > 0) | (sw.n_receipt_logs_from_yb_levamm > 0)),
                       ("more_than_one_pool_swap_in_tx", sw.n_swaps_six_pools > 1), ("buyer_is_tx_from", sw.buyer_is_tx_from.astype(bool)),
                       ("buyer_is_tx_to", sw.buyer_is_tx_to.astype(bool)), ("zero_fee", sw.fee_raw.astype(str) == "0"),
                       ("sold_crvusd", sw.sold_id == 0), ("sold_asset", sw.sold_id == 1)]:
        add(fact, "true", sw[mask]); add(fact, "false", sw[~mask])
    top = sw.groupby("buyer").turn.sum().sort_values(ascending=False).head(5).index
    for b in top:
        add("buyer", b, sw[sw.buyer == b])
    add("buyer", "other_than_top5", sw[~sw.buyer.isin(top)])
    # size bands (quartiles of the window) for turnover and fee income
    if len(sw) >= 8:
        q = sw.volume_crvusd.quantile([.25, .5, .75, .9, .99]).values
        edges = [0] + list(q) + [np.inf]
        for a, b in zip(edges[:-1], edges[1:]):
            add("volume_crvusd_band", f"{a:.0f}-{b:.0f}", sw[(sw.volume_crvusd > a) & (sw.volume_crvusd <= b)] if a > 0 else sw[sw.volume_crvusd <= b])
    return out


def start_state(wrow):
    pool = wrow["pool"]; ch = Chain(pool)
    t0 = wrow["start_ts"]; i0 = ch.idx(t0)
    row = dict(unit=wrow["unit"], pool=pool, window=wrow["window"], start_utc=wrow["start_utc"], state_block=int(events(pool).block.iloc[i0]),
               state_ts=int(ch.ts[i0]), price_scale=float(ch.scale[i0]), pool_value=float(ch.val_scale[i0]), lp_supply=float(ch.supply[i0]),
               donation_shares=float(ch.ds[i0]), vp=float(ch.vp[i0]), xcp_profit=float(ch.xp[i0]))
    for driver in DRIVERS:
        t_all, p_all = market(source_name(pool, driver))
        i = np.searchsorted(t_all, t0)
        row[f"P_{driver}"] = float(p_all[i]); row[f"z0_{driver}"] = float(np.log(p_all[i] / ch.scale[i0]))
    e = events(pool)
    row["last_prices"] = float(e.last_prices.iloc[i0]); row["price_oracle"] = float(e.price_oracle.iloc[i0])
    row["asset_share_of_value"] = float(e.asset_share_of_value_at_price_scale.iloc[i0])
    return row


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--procs", type=int, default=24)
    a = ap.parse_args()
    W = pd.read_csv(f"{T}/windows.csv")
    jobs = [(r, d) for r in W.to_dict("records") for d in DRIVERS]
    # heavy first
    jobs.sort(key=lambda j: -j[0]["n_slots"])
    with mp.get_context("fork").Pool(a.procs) as pool:
        res = pool.map(one, jobs, chunksize=1)
        facts = pool.map(swap_facts, W.to_dict("records"), chunksize=1)
        st = pool.map(start_state, W.to_dict("records"), chunksize=1)
    rows = pd.DataFrame([r for r, _ in res]).sort_values(["kind", "unit", "driver"]).reset_index(drop=True)
    rows.to_csv(f"{T}/onchain_measures.csv", index=False); rows.to_parquet(f"{T}/onchain_measures.parquet", index=False)
    ser = pd.concat([s for _, s in res if s is not None], ignore_index=True)
    ser.to_parquet(f"{T}/onchain_daily_series.parquet", index=False)
    pd.DataFrame([x for f in facts for x in f]).to_csv(f"{T}/onchain_swap_facts.csv", index=False)
    pd.DataFrame(st).to_csv(f"{T}/onchain_window_start_state.csv", index=False)
    print(rows[rows.kind == "life"][["unit", "driver", "lnM1_u", "lnM2_u", "lnM3_u", "lnM4_u", "lnM5_best_u", "turnover", "fee_income", "donations", "rv8"]].to_string())


if __name__ == "__main__":
    main()
