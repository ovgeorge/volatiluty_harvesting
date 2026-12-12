#!/usr/bin/env python
"""Stage 7: assemble runs/README.md tables (runs/tables/md/*.md) from the comparison tables.  Header/caveat text is in README_head.md/README_tail.md."""
import os, sys, glob, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

T = f"{RUNS}/tables"; MD = f"{T}/md"
os.makedirs(MD, exist_ok=True)


def fmt(x, d=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return ""
    if isinstance(x, (int, np.integer)):
        return str(x)
    if isinstance(x, (float, np.floating)):
        return f"{x:.{d}g}" if abs(x) < 1e-3 and x != 0 else f"{x:.{d}f}"
    return str(x)


def md(df, d=3):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(fmt(r[c], d) for c in cols) + " |")
    return "\n".join(out)


def write(name, text):
    open(f"{MD}/{name}.md", "w").write(text + "\n")


def main():
    comp = pd.read_parquet(f"{T}/comparison_long.parquet")
    W = pd.read_csv(f"{T}/windows.csv")
    life = comp[(comp.kind == "life") & (comp.curve == "A") & (comp.fee_kind == "real") & (comp.boost_rate == 0)]
    lcp = comp[(comp.kind == "life") & (comp.curve == "cp") & (comp.fee_kind == "real") & (comp.boost_rate == 0)]
    order = {p: i for i, p in enumerate(POOLS)}

    def pick(df, m, drv):
        g = df[(df.measure == m) & (df.driver == drv)].copy()
        g["o"] = g.pool.map(order)
        return g.sort_values(["o", "paramset"])

    # ---- windows
    w = W[W.kind != "roll"][["unit", "start_utc", "end_utc", "days", "n_swaps", "realized_fee_bp", "fee_income_over_volume_bp", "n_donations", "donation_rate_per_year", "n_configs"]]
    write("windows", md(w, 3))
    # ---- life main tables
    for m, name in [("lnM1", "M1"), ("lnM2", "M2"), ("lnM3", "M3"), ("lnM4", "M4"), ("lnM5_best", "M5 best rule")]:
        for drv in DRIVERS:
            g = pick(life, m, drv)
            t = pd.DataFrame(dict(pool=g.pool, ps=g.paramset, chain_pct=100 * g.chain, chain_u=g.chain_u, P0_pct=100 * g.P0, P0_u=g.P0_u, P1_mean_u=g.P1_mean_u,
                                  P1_min=g.P1_min_u, P1_p10=g.P1_p10_u, P1_p50=g.P1_p50_u, P1_p90=g.P1_p90_u, P1_max=g.P1_max_u,
                                  P0_below=g.P1_n_below_P0.astype(int).astype(str) + "/" + g.P1_n.astype(int).astype(str), P0_minus_P1=g.P0_minus_P1mean_u,
                                  P1_sd=g.P1_sd_u, P2_mean=g.P2_mean_u, P2_sd=g.P2_sd_u, P0_minus_P2=g.P0_minus_P2mean_u, chain_minus_P0=g.chain_minus_P0_u, P5=g.P5_u))
            write(f"life_{name.split()[0]}_{drv}", md(t, 2))
    # CP reference rows
    for drv in DRIVERS:
        rows = []
        for m in ["lnM1", "lnM2", "lnM3", "lnM4", "lnM5_best"]:
            g = pick(lcp, m, drv)
            g = g[g.paramset.isin(["L", "R1"])]
            for _, r in g.iterrows():
                rows.append(dict(pool=r.pool, ps=r.paramset, measure=m, chain_u=r.chain_u, cp_P0_u=r.P0_u, cp_P1_mean_u=r.P1_mean_u, cp_P1_sd_u=r.P1_sd_u,
                                 cp_P0_below=f"{int(r.P1_n_below_P0)}/{int(r.P1_n)}", cp_P0_minus_P1=r.P0_minus_P1mean_u, cp_P2_mean_u=r.P2_mean_u))
        write(f"life_cp_{drv}", md(pd.DataFrame(rows), 2))
    # M5 rules
    for drv in DRIVERS:
        rows = []
        for _, r0 in pick(life, "lnM1", drv).iterrows():
            if r0.paramset not in ("L", "R3"):
                continue
            row = dict(pool=r0.pool, ps=r0.paramset)
            for rule in ["per1h", "per4h", "per1d", "per1w", "per30d", "band0.5", "band1", "band2", "band5", "band10"]:
                x = life[(life.unit == r0.unit) & (life.driver == drv) & (life.paramset == r0.paramset) & (life.measure == f"lnM5_{rule}")]
                if len(x):
                    row[rule + " chain"] = x.chain_u.iloc[0]; row[rule + " P0"] = x.P0_u.iloc[0]
            rows.append(row)
        write(f"life_M5rules_{drv}", md(pd.DataFrame(rows), 2))
    # flows and references
    for drv in DRIVERS:
        rows = []
        for _, r in pick(life, "lnM1", drv).iterrows():
            def g(m, col):
                x = life[(life.unit == r.unit) & (life.driver == drv) & (life.paramset == r.paramset) & (life.measure == m)]
                return x[col].iloc[0] if len(x) else np.nan
            rows.append(dict(pool=r.pool, ps=r.paramset, rv=r.rv_path, rv8=r.rv8_path, x_net=r.x_net_path, VR_hold=r.vr_hold_path,
                             chain_turnover=r.chain_turnover, sim_turnover=r.sim_turnover, chain_fee_income=r.chain_fee_income,
                             sim_fee_proxy=r.sim_fee_income_proxy, chain_donations=r.chain_donations, chain_n_swaps=r.chain_n_swaps,
                             sim_n_trades=g("n_trades", "P0"), chain_n_moves=g("n_moves", "chain"), sim_n_moves=g("n_moves", "P0"),
                             chain_abs_move=g("abs_move", "chain"), sim_abs_move=g("abs_move", "P0"), chain_mean_abs_dev=g("mean_abs_dev", "chain"),
                             sim_mean_abs_dev=g("mean_abs_dev", "P0"), chain_z0=r.chain_z0))
        write(f"life_flows_{drv}", md(pd.DataFrame(rows), 3))
        rows = []
        for _, r in pick(life, "lnM1", drv).iterrows():
            def g(m, col):
                x = life[(life.unit == r.unit) & (life.driver == drv) & (life.paramset == r.paramset) & (life.measure == m)]
                return x[col].iloc[0] if len(x) else np.nan
            rows.append(dict(pool=r.pool, ps=r.paramset, RV8=r.rv8_path, kappa_chain=g("ref_kappa_window", "chain_u"), kappa_sim=g("ref_kappa_window", "P0") / r.rv8_path,
                             c_kappa_chain=g("ref_c_kappa_window", "chain_u"), c_kappa_sim=g("ref_c_kappa_window", "P0_u"),
                             M2_chain_u=g("lnM2", "chain_u"), M2_sim_u=g("lnM2", "P0_u"), M1_chain_u=g("lnM1", "chain_u"), M1_sim_u=g("lnM1", "P0_u")))
        write(f"life_refs_{drv}", md(pd.DataFrame(rows), 3))
    # ---- regime tables
    reg = pd.read_csv(f"{T}/regime_table.csv")
    st = pd.read_csv(f"{T}/regime_start_imbalance.csv")
    s2 = st[(st.window.str.startswith("reg")) & st.pool.str.endswith("v3")][["pool", "window", "start_utc", "z0_wrapper", "z0_btc_usd", "asset_share_of_value", "pool_value"]]
    write("regime_start_imbalance", md(s2, 4))
    for drv in DRIVERS:
        for kind in ["regime", "legacy_cut"]:
            rr = reg[(reg.kind == kind) & (reg.driver == drv)]
            rows = []
            for (pool, win), g in rr.groupby(["pool", "window"], sort=False):
                row = dict(pool=pool, window=win, days=g.days.iloc[0], fee_bp=g.realized_fee_bp.iloc[0], rv8=g.rv8_path.iloc[0], VRhold=g.vr_hold_path.iloc[0], z0=g.chain_z0.iloc[0])
                for m, lab in [("lnM1", "M1"), ("lnM2", "M2"), ("lnM3", "M3"), ("lnM4", "M4"), ("lnM5_best", "M5b")]:
                    x = g[g.measure == m].iloc[0]
                    row[lab + " chain"] = x.chain_u; row[lab + " P0"] = x.P0_u; row[lab + " P1mean"] = x.P1_mean_u
                    row[lab + " P0<P1"] = f"{int(x.P1_n_below_P0)}/{int(x.P1_n)}"
                rows.append(row)
            if rows:
                df = pd.DataFrame(rows); df["o"] = df.pool.map(order); df = df.sort_values(["window", "o"]).drop(columns="o")
                write(f"regime_{kind}_{drv}", md(df, 2))
    # ---- roll (to-end and 30d) compact
    roll = pd.read_csv(f"{T}/roll_table.csv")
    for drv in DRIVERS:
        rr = roll[(roll.driver == drv) & (roll.curve == "A")]
        cpr = roll[(roll.driver == drv) & (roll.curve == "cp") & (roll.measure == "lnM4")].set_index(["pool", "window"])
        rows = []
        for (pool, win), g in rr.groupby(["pool", "window"], sort=False):
            d = {x.measure: x for x in g.itertuples()}
            rows.append(dict(pool=pool, start=win.split("_")[1], horizon=win.split("_")[2], days=d["lnM4"].days, VR_hold=d["lnM4"].vr_hold_path, x_net_pct=100 * d["lnM4"].x_net_path,
                             rv8_pct=100 * d["lnM4"].rv8_path, M4_chain_pct=d["lnM4"].chain_pct, M4_sim_P0_pct=d["lnM4"].P0_pct, M4_sim_P1mean_u=d["lnM4"].P1_mean_u,
                             M4_chain_u=d["lnM4"].chain_u, M4_P0_u=d["lnM4"].P0_u, M4_P0_below=f"{int(d['lnM4'].P1_n_below_P0)}/{int(d['lnM4'].P1_n)}",
                             M5b_chain_u=d["lnM5_best"].chain_u, M5b_P0_u=d["lnM5_best"].P0_u, M5b_P1mean_u=d["lnM5_best"].P1_mean_u, M4_cp_P0_u=cpr.loc[(pool, win)].P0_u, M4_cp_P1mean_u=cpr.loc[(pool, win)].P1_mean_u))
        df = pd.DataFrame(rows); df["o"] = df.pool.map(order); df = df.sort_values(["o", "start", "horizon"]).drop(columns="o")
        df.to_csv(f"{T}/roll_compact_{drv}.csv", index=False)
        write(f"roll_{drv}", md(df, 2))
    # ---- fee grid, compact: life, A curve, M3 and M1 P0 and P1 mean by fee (ps L or R3)
    fg = pd.read_csv(f"{T}/fee_grid_sensitivity.csv")
    f1 = fg[(fg.kind == "life") & (fg.curve == "A") & fg.paramset.isin(["L", "R3"]) & fg.measure.isin(["lnM1", "lnM3", "lnM4"]) & (fg.driver == "wrapper")]
    f1 = f1.assign(fee=f1.fee_kind.where(f1.fee_kind != "real", "real"))
    rows = f1.pivot_table(index=["pool", "measure"], columns="fee_kind", values="P0_u").reset_index()
    write("fee_grid_life_P0_wrapper", md(rows, 2))
    rows = f1.pivot_table(index=["pool", "measure"], columns="fee_kind", values="P1_mean_u").reset_index()
    write("fee_grid_life_P1mean_wrapper", md(rows, 2))
    f1 = fg[(fg.kind == "life") & (fg.curve == "A") & fg.paramset.isin(["L", "R3"]) & fg.measure.isin(["lnM1", "lnM3", "lnM4"]) & (fg.driver == "btc_usd")]
    write("fee_grid_life_P0_btc", md(f1.pivot_table(index=["pool", "measure"], columns="fee_kind", values="P0_u").reset_index(), 2))
    write("fee_grid_life_P1mean_btc", md(f1.pivot_table(index=["pool", "measure"], columns="fee_kind", values="P1_mean_u").reset_index(), 2))
    # ---- block profiles (life, A real, M3/M4)
    bp = pd.read_parquet(f"{T}/sim_block_profiles.parquet")
    b = bp[(bp.kind == "life") & bp.config.str.startswith("A|real") & bp.config.str.endswith("|b0") & bp.measure.isin(["lnM3", "lnM4"]) &
           bp.config.str.contains(r"\|(L|R3)\|")]
    for drv in DRIVERS:
        for m in ["lnM3", "lnM4"]:
            g = b[(b.driver == drv) & (b.measure == m)]
            t = g.pivot_table(index=["pool", "arm"], columns="L_label", values="diff_mean_u").reset_index()
            t = t[["pool", "arm"] + [c for c in ["5m", "1h", "1d", "7d"] if c in t.columns]]
            write(f"blocks_{m}_{drv}", md(t, 2))
            t = g.pivot_table(index=["pool", "arm"], columns="L_label", values="diff_sd_u").reset_index()
            t = t[["pool", "arm"] + [c for c in ["5m", "1h", "1d", "7d"] if c in t.columns]]
            write(f"blocks_sd_{m}_{drv}", md(t, 2))
    # ---- donation arm (life, boost configs): P0 with donations minus P0 without, same paramset
    don = comp[(comp.boost_rate > 0) & (comp.kind == "life") & comp.measure.isin(["lnM1", "lnM3", "lnM4"]) & (comp.curve == "A")]
    base = comp[(comp.boost_rate == 0) & (comp.kind == "life") & (comp.fee_kind == "real") & (comp.curve == "A") & comp.measure.isin(["lnM1", "lnM3", "lnM4"])]
    j = don.merge(base[["unit", "driver", "paramset", "measure", "P0_u", "P1_mean_u"]], on=["unit", "driver", "paramset", "measure"], suffixes=("_don", "_base"))
    t = j[["pool", "paramset", "driver", "measure", "boost_rate", "P0_u_base", "P0_u_don", "P1_mean_u_base", "P1_mean_u_don"]].copy()
    t["P0_excess_u"] = t.P0_u_don - t.P0_u_base
    t["P1mean_excess_u"] = t.P1_mean_u_don - t.P1_mean_u_base
    t["o"] = t.pool.map(order); t = t.sort_values(["o", "paramset", "driver", "measure"]).drop(columns="o")
    write("donation_arm_life", md(t, 3))
    # ---- swap facts life
    sf = pd.read_csv(f"{T}/onchain_swap_facts.csv")
    s = sf[(sf.window == "life") & (sf.fact.isin(["all", "tx_has_other_venue_swap_event", "tx_has_cow_trade", "tx_has_yb_lt_or_levamm_log", "more_than_one_pool_swap_in_tx",
                                                  "buyer_is_tx_from", "buyer_is_tx_to", "zero_fee", "sold_crvusd"])) & (sf.value.isin(["all", "true"]))]
    s = s[["pool", "fact", "n_swaps", "volume_crvusd", "turnover", "fee_income", "share_of_turnover", "share_of_fee_income", "n_price_scale_moves", "sum_abs_log_move"]]
    write("swap_facts_life", md(s, 4))
    # ---- daily diff totals & top days
    dt = pd.read_csv(f"{T}/daily_diff_totals.csv")
    dt = dt[dt.config.str.contains(r"\|(L|R3)\|")]
    write("daily_diff_totals", md(dt, 4))
    tp = pd.read_csv(f"{T}/daily_diff_top_days.csv")
    tp = tp[(tp.measure == "lnM3") & tp.config.str.contains(r"\|(L|R3)\|")]
    out = []
    for (pool, drv), g in tp.groupby(["pool", "driver"], sort=False):
        out.append(g.head(5)[["pool", "driver", "config", "day", "chain_inc", "sim_inc", "diff_inc", "rv_inc", "x_inc"]])
    write("daily_diff_top5_M3", md(pd.concat(out), 4))
    # failures
    fl = pd.read_csv(f"{T}/sim_failures.csv")
    write("failures", f"{len(fl)} failed (task, configuration) entries.\n\n" + (md(fl.head(30)) if len(fl) else ""))
    # A convention
    ac = pd.read_csv(f"{T}/A_convention_summary.csv")
    ac = ac[ac.A_label == "A_chain"][["pool", "A_value", "D_variant", "n", "abs_rel_q000", "abs_rel_q050", "abs_rel_q095", "abs_rel_q099", "abs_rel_q100"]]
    write("A_convention", md(ac, 3))
    alt = pd.read_csv(f"{T}/A_convention_summary.csv")
    alt = alt[alt.D_variant == "D_recomputed"].groupby("A_label").abs_rel_q050.median().reset_index()
    write("A_convention_alternatives", md(alt, 3))
    print("md written:", len(glob.glob(f"{MD}/*.md")))


if __name__ == "__main__":
    main()
