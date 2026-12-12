#!/usr/bin/env python
"""Stage 6: regime table, W-roll table, daily on-chain-minus-simulator contributions, figures (PNG + PDF in runs/figs)."""
import os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

T = f"{RUNS}/tables"; F = f"{RUNS}/figs"
os.makedirs(F, exist_ok=True)
COLS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00"]


def save(fig, name):
    fig.savefig(f"{F}/{name}.png", dpi=130, bbox_inches="tight"); fig.savefig(f"{F}/{name}.pdf", bbox_inches="tight"); plt.close(fig)


def main():
    comp = pd.read_parquet(f"{T}/comparison_long.parquet")
    ST = pd.read_csv(f"{T}/onchain_window_start_state.csv")
    W = pd.read_csv(f"{T}/windows.csv")
    # ---------- regime table
    h = comp[(comp.curve == "A") & (comp.fee_kind == "real") & (comp.boost_rate == 0) & comp.kind.isin(["regime", "legacy_cut"]) &
             comp.measure.isin(["lnM1", "lnM2", "lnM3", "lnM4", "lnM5_best"])]
    keep = ["pool", "window", "kind", "driver", "paramset", "measure", "chain", "chain_u", "P0", "P0_u", "P1_mean_u", "P1_sd_u", "P1_min_u", "P1_p10_u", "P1_p50_u",
            "P1_p90_u", "P1_max_u", "P1_n_below_P0", "P1_n", "P0_minus_P1mean_u", "P2_mean_u", "P2_n_below_P0", "chain_minus_P0_u", "rv8_path", "vr_hold_path", "x_net_path", "chain_z0"]
    r = h[keep].copy()
    for c in ["chain", "P0"]:
        r[c + "_pct"] = 100 * r[c]
    r = r.merge(W[["pool", "window", "start_utc", "end_utc", "days", "realized_fee_bp", "donation_rate_per_year"]], on=["pool", "window"], how="left")
    r.to_csv(f"{T}/regime_table.csv", index=False)
    ST[["unit", "pool", "window", "start_utc", "price_scale", "P_wrapper", "z0_wrapper", "P_btc_usd", "z0_btc_usd", "asset_share_of_value", "vp", "pool_value"]].to_csv(
        f"{T}/regime_start_imbalance.csv", index=False)
    # ---------- roll table
    hr = comp[(comp.kind == "roll") & (comp.fee_kind == "real") & (comp.boost_rate == 0) & comp.measure.isin(["lnM4", "lnM5_best", "lnM3", "lnM1"])]
    hr = hr[["pool", "window", "driver", "curve", "paramset", "measure", "chain", "chain_u", "P0", "P0_u", "P1_mean_u", "P1_sd_u", "P1_n_below_P0", "P1_n",
             "chain_minus_P0_u", "vr_hold_path", "x_net_path", "rv8_path"]]
    hr = hr.merge(W[["pool", "window", "start_utc", "end_utc", "days"]], on=["pool", "window"], how="left")
    hr["chain_pct"] = 100 * hr.chain; hr["P0_pct"] = 100 * hr.P0
    hr.to_csv(f"{T}/roll_table.csv", index=False)
    # ---------- daily differences
    cs = pd.read_parquet(f"{T}/onchain_daily_series.parquet")
    ss = pd.read_parquet(f"{T}/sim_P0_series_life.parquet")
    ss["driver"] = np.where(ss.source == BTC, "btc_usd", "wrapper")
    ss["pool"] = ss.unit.str.replace("life__", "", regex=False)
    tops, tots, series_rows = [], [], []
    for (pool, drv), g in cs.groupby(["pool", "driver"]):
        g = g.sort_values("t")
        for cid in sorted(ss[(ss.pool == pool) & (ss.driver == drv) & (ss.cid.str.startswith("A|real") & ss.cid.str.endswith("|b0"))].cid.unique()):
            s = ss[(ss.pool == pool) & (ss.driver == drv) & (ss.cid == cid)].sort_values("t")
            for m in ["lnM1", "lnM2", "lnM3"]:
                sim_i = np.interp(g.t.values, s.t.values, s[m].values)
                d = pd.DataFrame(dict(pool=pool, driver=drv, config=cid, measure=m, t=g.t.values, day=pd.to_datetime(g.t.values, unit="s").strftime("%Y-%m-%d"),
                                      chain_cum=g[m].values, sim_cum=sim_i))
                d["chain_inc"] = d.chain_cum.diff().fillna(d.chain_cum); d["sim_inc"] = d.sim_cum.diff().fillna(d.sim_cum)
                d["diff_inc"] = d.chain_inc - d.sim_inc
                d["rv_inc"] = g.rv_cum.diff().fillna(0).values
                d["x_inc"] = np.log(g.P.values / np.r_[g.P.values[0], g.P.values[:-1]])
                tot = d.diff_inc.sum()
                top = d.reindex(d.diff_inc.abs().sort_values(ascending=False).index).head(10)
                tops.append(top)
                tots.append(dict(pool=pool, driver=drv, config=cid, measure=m, total_chain_minus_sim=tot, chain_end=d.chain_cum.iloc[-1], sim_end=d.sim_cum.iloc[-1],
                                 n_days=len(d), top10_abs_sum=top.diff_inc.abs().sum(), top10_signed_sum=top.diff_inc.sum(), total_abs_sum=d.diff_inc.abs().sum()))
    tp = pd.concat(tops); tp.to_csv(f"{T}/daily_diff_top_days.csv", index=False)
    pd.DataFrame(tots).to_csv(f"{T}/daily_diff_totals.csv", index=False)
    # ---------- figures: life series
    for pool in POOLS:
        for drv in DRIVERS:
            fig, axs = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
            c = cs[(cs.pool == pool) & (cs.driver == drv)].sort_values("t")
            for ax, m, lab in zip(axs, ["lnM1", "lnM2", "lnM3"], ["M1 virtual price growth", "M2 xcp_profit growth", "M3 value/share vs sqrt(p)"]):
                ax.plot(pd.to_datetime(c.t, unit="s"), 100 * c[m], color="black", lw=1.6, label="on chain (daily)")
                for k, cid in enumerate(sorted(ss[(ss.pool == pool) & (ss.driver == drv) & (ss.cid.str.startswith("A|real") & ss.cid.str.endswith("|b0"))].cid.unique())):
                    s = ss[(ss.pool == pool) & (ss.driver == drv) & (ss.cid == cid)].sort_values("t")
                    ax.plot(pd.to_datetime(s.t, unit="s"), 100 * s[m], color=COLS[k % 5], lw=0.9, label=f"sim P0 {cid}")
                cps = sorted(ss[(ss.pool == pool) & (ss.driver == drv) & (ss.cid.str.startswith("cp|real") & ss.cid.str.endswith("|b0"))].cid.unique())[:1]
                for cid in cps:
                    s = ss[(ss.pool == pool) & (ss.driver == drv) & (ss.cid == cid)].sort_values("t")
                    ax.plot(pd.to_datetime(s.t, unit="s"), 100 * s[m], color="grey", lw=0.8, ls="--", label=f"sim P0 {cid} (c=1)")
                ax.set_ylabel(lab + " (log %)"); ax.grid(alpha=.3)
            axs[0].legend(fontsize=7, ncol=2); axs[0].set_title(f"{pool}, driving price {drv}: on chain against simulator (P0, no donations)")
            fig.autofmt_xdate()
            save(fig, f"series_{pool}_{drv}")
    # ---------- figure: seed distributions at W-life
    hl = comp[(comp.kind == "life") & (comp.curve == "A") & (comp.fee_kind == "real") & (comp.boost_rate == 0)]
    for drv in DRIVERS:
        fig, axs = plt.subplots(1, 4, figsize=(16, 5))
        for ax, m in zip(axs, ["lnM1", "lnM2", "lnM3", "lnM4"]):
            g = hl[(hl.measure == m) & (hl.driver == drv)].reset_index(drop=True)
            for i, r in g.iterrows():
                ax.plot([i, i], [r.P1_min_u, r.P1_max_u], color="grey", lw=1)
                ax.plot([i, i], [r.P1_p10_u, r.P1_p90_u], color="grey", lw=5, alpha=.5)
                ax.plot(i, r.P0_u, "o", color="#D55E00"); ax.plot(i, r.chain_u, "s", color="black")
            ax.set_xticks(range(len(g))); ax.set_xticklabels([f"{p}\n{q}" for p, q in zip(g.pool, g.paramset)], rotation=90, fontsize=6)
            ax.set_title(m + " (units RV/8)"); ax.grid(alpha=.3)
        fig.suptitle(f"W-life, A curve, realized fee, driving price {drv}: P1 min/p10-p90/max (grey), P0 (orange), on chain (black)")
        save(fig, f"life_distribution_{drv}")


if __name__ == "__main__":
    main()
