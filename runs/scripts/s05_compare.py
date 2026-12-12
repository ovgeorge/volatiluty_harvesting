#!/usr/bin/env python
"""Stage 5: comparison tables, on chain against simulator (rows 1 to 6 of the brief), regime and roll tables, fee grid,
daily on-chain-minus-simulator contributions.  Everything is numbers; no thresholds or verdicts.

Outputs (runs/tables/): comparison_long.parquet/.csv.gz, comparison_main_<kind>.csv, regime_table.csv, roll_table.csv,
fee_grid_sensitivity.csv, constant_product_reference.csv, daily_diff_top_days_<M>.csv, daily_diff_totals.csv, onchain_vs_sim_swap_facts.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

T = f"{RUNS}/tables"
M5_RULES = ["per1h", "per4h", "per1d", "per1w", "per30d", "band0.5", "band1", "band2", "band5", "band10"]
# measure -> (chain column, sim measure)
MAP = {
    "lnM1": "lnM1", "lnM2": "lnM2", "lnM3": "lnM3", "lnM4": "lnM4", "lnM5_best": "lnM5_best",
    **{f"lnM5_{r}": f"lnM5_{r}" for r in M5_RULES},
    "turnover": "turnover", "n_trades": "n_swaps", "n_moves": "n_moves_swaps", "abs_move": "abs_move_swaps",
    "mean_abs_dev": "mean_abs_dev", "donation_log": "donations", "fee_income_proxy": "fee_income", "mean_fee": "fee_rate_vw",
    "ref_kappa_window": "ref_kappa_window", "ref_c_kappa_window": "ref_c_kappa_window",
}
LOGMS = [m for m in MAP if m.startswith("lnM")]


def sim_cbar(series, W):
    """Mean depth over recorded P0 rows for A configs (the harness definition, with the A=5/A=9 table)."""
    d = pd.read_csv(f"{T}/depth_table_A5_A9.csv")
    out = {}
    for A in (5.0, 9.0):
        g = d[(d.curve == "stableswap") & (d.A == A) & (d.z >= 0)].sort_values("z")
        out[A] = (g.z.values, g.c.values)
    res = []
    for (unit, src, cid), g in series.groupby(["unit", "source", "cid"]):
        A = 9.0 if unit.endswith("v21") else 5.0
        if cid.startswith("cp"):
            cb = 1.0
        else:
            zz, cc = out[A]
            cb = float(np.interp(np.abs(g.z.values), zz, cc).mean())
        res.append(dict(unit=unit, source=src, config=cid, c_bar=cb))
    r = pd.DataFrame(res)
    r["driver"] = np.where(r.source == BTC, "btc_usd", "wrapper")
    return r.drop(columns="source")


def main():
    W = pd.read_csv(f"{T}/windows.csv")
    CM = pd.read_csv(f"{T}/unit_configs.csv")
    ON = pd.read_parquet(f"{T}/onchain_measures.parquet")
    S = pd.read_parquet(f"{T}/sim_arm_summary.parquet")
    # c-weighted reference for the simulator (P0, A=9 not in the harness table)
    cb = []
    for kind in ["life", "regime", "legacy_cut"]:
        f = f"{T}/sim_P0_series_{kind}.parquet"
        if os.path.exists(f):
            cb.append(sim_cbar(pd.read_parquet(f), W))
    cb = pd.concat(cb) if cb else pd.DataFrame(columns=["unit", "config", "driver", "c_bar"])
    # replace ref_c_kappa_window of the simulator by c_bar(P0, own table) * kappa
    kap = S[S.measure == "ref_kappa_window"][["unit", "driver", "config", "P0"]].rename(columns={"P0": "kappa_ref"})
    rc = kap.merge(cb, on=["unit", "driver", "config"], how="inner")
    rc["P0"] = rc.kappa_ref * rc.c_bar
    rows = S[S.measure != "ref_c_kappa_window"]
    rcrow = S[S.measure == "ref_kappa_window"].drop(columns=["P0"]).merge(rc[["unit", "driver", "config", "P0"]], on=["unit", "driver", "config"], how="inner")
    rcrow["measure"] = "ref_c_kappa_window"
    rcrow[[c for c in rcrow.columns if c.startswith(("P1_", "P2_", "P5", "P0_minus", "P2mean", "P5_"))]] = np.nan
    rcrow["P0_u"] = rcrow["P0"] / rcrow["rv8"]
    S = pd.concat([rows, rcrow], ignore_index=True)

    # chain long
    rows = []
    for r in ON.to_dict("records"):
        for m, col in MAP.items():
            v = r.get(col, np.nan)
            if m == "ref_c_kappa_window":
                v = r.get("ref_c_kappa_window", np.nan)
            vu = r.get(col + "_u", np.nan) if m.startswith(("lnM", "ref_")) else np.nan
            rows.append(dict(unit=r["unit"], driver=r["driver"], measure=m, chain=v, chain_u=vu))
    C = pd.DataFrame(rows)
    comp = S.merge(C, on=["unit", "driver", "measure"], how="left")
    comp["chain_minus_P0"] = comp.chain - comp.P0
    isl = comp.measure.str.startswith(("lnM", "ref_"))
    comp["chain_minus_P0_u"] = np.where(isl, comp.chain_minus_P0 / comp.rv8, np.nan)
    comp["chain_u"] = np.where(isl, comp.chain / comp.rv8, np.nan)
    comp = comp.merge(CM[["unit", "cid", "curve", "fee_kind", "paramset", "lpf", "step", "boost_rate", "fee_bp", "native_alias"]].rename(columns={"cid": "config"}),
                      on=["unit", "config"], how="left")
    # donations, fee income and turnover beside (chain) per row
    side = ON[["unit", "driver", "donations", "fee_income", "turnover", "n_swaps", "rv", "rv8", "x_net", "vr_hold", "z0"]].rename(
        columns={"donations": "chain_donations", "fee_income": "chain_fee_income", "turnover": "chain_turnover", "n_swaps": "chain_n_swaps",
                 "rv": "rv_path", "rv8": "rv8_path", "x_net": "x_net_path", "vr_hold": "vr_hold_path", "z0": "chain_z0"})
    comp = comp.merge(side, on=["unit", "driver"], how="left")
    sim_turn = comp[comp.measure == "turnover"][["unit", "driver", "config", "P0"]].rename(columns={"P0": "sim_turnover"})
    sim_fee = comp[comp.measure == "fee_income_proxy"][["unit", "driver", "config", "P0"]].rename(columns={"P0": "sim_fee_income_proxy"})
    comp = comp.merge(sim_turn, on=["unit", "driver", "config"], how="left").merge(sim_fee, on=["unit", "driver", "config"], how="left")
    comp["turnover_chain_minus_sim"] = comp.chain_turnover - comp.sim_turnover
    comp["fee_income_chain_minus_sim_proxy"] = comp.chain_fee_income - comp.sim_fee_income_proxy
    comp.to_parquet(f"{T}/comparison_long.parquet", index=False)
    comp.to_csv(f"{T}/comparison_long.csv.gz", index=False)
    print("comparison", comp.shape)

    # ---------- main tables per kind: A curve, realized fee, no donations
    head = comp[(comp.curve == "A") & (comp.fee_kind == "real") & (comp.boost_rate == 0)]
    for kind in ["life", "regime", "legacy_cut"]:
        h = head[head.kind == kind]
        h.to_csv(f"{T}/comparison_main_{kind}.csv", index=False)
    cpref = comp[(comp.curve == "cp") & (comp.fee_kind == "real") & (comp.boost_rate == 0)]
    cpref.to_csv(f"{T}/constant_product_reference.csv", index=False)
    don = comp[(comp.boost_rate > 0)]
    don.to_csv(f"{T}/donation_arm_rows.csv", index=False)
    # fee grid sensitivity (rows 2-4): P0, P1 mean, P0 - P1 mean per fee, life and regime windows
    fg = comp[(comp.fee_kind.isin(["real", "nat", "g30", "g60", "g100", "g130", "g200"])) & (comp.boost_rate == 0) &
              (comp.measure.isin(["lnM1", "lnM2", "lnM3", "lnM4", "lnM5_best", "turnover", "mean_abs_dev"]))]
    fg = fg[["pool", "window", "kind", "driver", "config", "curve", "fee_kind", "fee_bp", "paramset", "measure", "P0", "P0_u", "P1_mean", "P1_mean_u", "P1_sd_u", "P1_min_u",
             "P1_p10_u", "P1_p90_u", "P1_max_u", "P1_n_below_P0", "P1_n", "P0_minus_P1mean_u", "P2_mean_u", "P0_minus_P2mean_u", "chain", "chain_u", "chain_minus_P0_u"]]
    fg.to_csv(f"{T}/fee_grid_sensitivity.csv", index=False)
    print("fee grid rows", len(fg))


if __name__ == "__main__":
    main()
