#!/usr/bin/env python
"""Stage 4: collect the sweep parts into tables.

 runs/tables/sim_terminal_<kind>.parquet   one row per (unit, source, arm, L, seed, config); all harness columns + window/config meta
 runs/tables/sim_P0_series_<kind>.parquet  P0 rows (hourly in life/regime/legacy_cut windows) for the time-series figures
 runs/tables/sim_failures.csv              tasks/configurations that crashed or did not converge, with traceback head
 runs/tables/tidy_sim_long.parquet         tidy: pool, window, driver, config, arm, L, seed, measure, value (log growth / raw), value_u
 runs/tables/sim_arm_summary.parquet/.csv  per (unit, driver, config, measure): P0, P1 mean/sd/min/deciles/max/count below P0, P2 same, P5, differences
 runs/tables/sim_block_profiles.csv        P3/P4 per block length: mean/sd of (arm - P0), P0
"""
import glob, json, os, sys
import numpy as np, pandas as pd
import pyarrow.parquet as pq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

T = f"{RUNS}/tables"
M5_RULES = ["per1h", "per4h", "per1d", "per1w", "per30d", "band0.5", "band1", "band2", "band5", "band10"]
LOGM = ["lnM1", "lnM2", "lnM3", "lnM4", "lnM5_best"] + [f"lnM5_{r}" for r in M5_RULES]
OTHER = ["turnover", "n_trades", "n_moves", "abs_move", "mean_abs_dev", "donation_log", "fee_income_proxy", "mean_fee",
         "ref_kappa_window", "ref_c_kappa_window"]
MEASURES = LOGM + OTHER


def read_unit_terminal(unit):
    fs = sorted(glob.glob(f"{RUNS}/out/{unit}/parts/*.terminal.parquet"))
    return [pd.read_parquet(f) for f in fs]


def main():
    W = pd.read_csv(f"{T}/windows.csv")
    CM = pd.read_csv(f"{T}/unit_configs.csv")
    depth = {}
    d = pd.read_csv(f"{T}/depth_table_A5_A9.csv")
    for A in (5.0, 9.0):
        g = d[(d.curve == "stableswap") & (d.A == A) & (d.z >= 0)].sort_values("z")
        depth[A] = (g.z.values, g.c.values)
    fails = []
    by_kind = {}
    expected = {}
    for w in W.to_dict("records"):
        parts = read_unit_terminal(w["unit"])
        if not parts:
            continue
        df = pd.concat(parts, ignore_index=True)
        bad = df[df.cid == "ALL_FAILED"]
        df = df[df.cid != "ALL_FAILED"].copy()
        for f in glob.glob(f"{RUNS}/out/{w['unit']}/parts/*.failed.json"):
            j = json.load(open(f))
            tid = os.path.basename(f).replace(".failed.json", "")
            for cid, tb in j.items():
                fails.append(dict(unit=w["unit"], task=tid, cid=cid, traceback_tail=tb[-600:]))
        df["pool"] = w["pool"]; df["window"] = w["window"]; df["kind"] = w["kind"]
        df["driver"] = np.where(df.source == BTC, "btc_usd", "wrapper")
        by_kind.setdefault(w["kind"], []).append(df)
        n_expected = None
    meta_cols = ["unit", "cid", "curve", "fee_kind", "fee_bp", "mid_bp", "out_bp", "fee_gamma", "paramset", "lpf", "step", "boost_rate", "native_alias"]
    cmeta = CM[meta_cols].rename(columns={"fee_bp": "fee_bp_cfg", "lpf": "lpf_cfg"})
    allt = []
    for kind, lst in by_kind.items():
        df = pd.concat(lst, ignore_index=True)
        df = df.merge(cmeta.drop(columns=[]), on=["unit", "cid"], how="left", suffixes=("", "_cfg"))
        # derived: fee income proxy (sim: turnover x time-average fee) and depth reference with the A=9/A=5 table
        df["fee_income_proxy"] = df["turnover"] * df["mean_fee"]
        df.to_parquet(f"{T}/sim_terminal_{kind}.parquet", index=False)
        allt.append(df)
        print(kind, df.shape, flush=True)
    if fails:
        pd.DataFrame(fails).to_csv(f"{T}/sim_failures.csv", index=False)
    else:
        pd.DataFrame(columns=["unit", "task", "cid", "traceback_tail"]).to_csv(f"{T}/sim_failures.csv", index=False)
    print("failures:", len(fails))
    # P0 series
    for kind in ["life", "regime", "legacy_cut"]:
        ss = []
        for w in W[W.kind == kind].to_dict("records"):
            for f in sorted(glob.glob(f"{RUNS}/out/{w['unit']}/parts/*__P0_s0.series.parquet")):
                if not os.path.exists(f.replace(".series.parquet", ".terminal.parquet")):
                    continue
                s = pd.read_parquet(f, columns=["unit", "source", "cid", "i", "t", "lnM1", "lnM2", "lnM3", "lnM4", "z", "rv_cum", "x_net", "mean_abs_dev", "turnover",
                                                "n_trades", "n_moves", "abs_move", "donation_log", "rv8_total", "lnM5_per30d", "lnM5_per1w", "lnM5_per1d"])
                ss.append(s)
        if ss:
            s = pd.concat(ss, ignore_index=True)
            s.to_parquet(f"{T}/sim_P0_series_{kind}.parquet", index=False)
            print("series", kind, s.shape)
    big = pd.concat(allt, ignore_index=True)
    # tidy long (log-growth measures and raw others)
    keep = ["pool", "window", "kind", "driver", "unit", "cid", "curve", "fee_kind", "paramset", "arm", "L_label", "seed", "rv8_total"]
    meas = [m for m in MEASURES if m in big.columns]
    long = big[keep + meas].melt(id_vars=keep, value_vars=meas, var_name="measure", value_name="value")
    long["value_u"] = np.where(long.measure.str.startswith("lnM"), long.value / long.rv8_total, np.nan)
    long = long.drop(columns=["rv8_total"]).rename(columns={"cid": "config"})
    long["value"] = long["value"].astype("float64")
    long.to_parquet(f"{T}/tidy_sim_long.parquet", index=False)
    long.to_csv(f"{T}/tidy_sim_long.csv.gz", index=False)
    print("tidy", long.shape)
    # ---- arm summaries
    deciles = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    grp_keys = ["pool", "window", "kind", "driver", "unit", "config", "measure"]
    P0 = long[long.arm == "P0"].set_index(grp_keys).value.rename("P0")
    rv8 = big[big.arm == "P0"].groupby(["unit", "driver"]).rv8_total.first().rename("rv8")
    out = P0.to_frame()
    for arm in ["P1", "P2"]:
        g = long[long.arm == arm].groupby(grp_keys).value
        st = g.agg(n="size", mean="mean", sd="std", min="min", max="max")
        q = g.quantile(deciles).unstack()
        q.columns = [f"p{int(c*100):02d}" for c in q.columns]
        st = st.join(q)
        st.columns = [f"{arm}_{c}" for c in st.columns]
        out = out.join(st)
    # count of seeds below P0
    for arm in ["P1", "P2"]:
        lj = long[long.arm == arm].merge(P0.reset_index(), on=grp_keys, how="left")
        lj["below"] = (lj.value < lj.P0).astype(int)
        lj["equal"] = (lj.value == lj.P0).astype(int)
        cnt = lj.groupby(grp_keys)[["below", "equal"]].sum().rename(columns={"below": f"{arm}_n_below_P0", "equal": f"{arm}_n_equal_P0"})
        out = out.join(cnt)
    p5 = long[long.arm == "P5"].set_index(grp_keys).value.rename("P5")
    out = out.join(p5)
    out["P0_minus_P1mean"] = out.P0 - out.P1_mean
    out["P0_minus_P2mean"] = out.P0 - out.P2_mean
    out["P2mean_minus_P1mean"] = out.P2_mean - out.P1_mean
    out["P5_minus_P0"] = out.P5 - out.P0
    out = out.reset_index().merge(rv8.reset_index(), on=["unit", "driver"], how="left")
    isl = out.measure.str.startswith("lnM")
    for c in [c for c in out.columns if c not in grp_keys + ["rv8", "P1_n", "P2_n", "P1_n_below_P0", "P2_n_below_P0", "P1_n_equal_P0", "P2_n_equal_P0"]
              and not c.endswith("_u")]:
        out[c + "_u"] = np.where(isl, out[c] / out["rv8"], np.nan)
    out.to_parquet(f"{T}/sim_arm_summary.parquet", index=False)
    out.to_csv(f"{T}/sim_arm_summary.csv.gz", index=False)
    print("summary", out.shape)
    # ---- block profiles P3/P4
    p0 = long[long.arm == "P0"][grp_keys + ["value"]].rename(columns={"value": "P0"})
    b = long[long.arm.isin(["P3", "P4"])].merge(p0, on=grp_keys, how="left")
    b["diff"] = b.value - b.P0
    prof = b.groupby(grp_keys + ["arm", "L_label"]).agg(n=("diff", "size"), P0=("P0", "first"), arm_mean=("value", "mean"), arm_sd=("value", "std"),
                                                         diff_mean=("diff", "mean"), diff_sd=("diff", "std")).reset_index()
    prof = prof.merge(rv8.reset_index(), on=["unit", "driver"], how="left")
    isl = prof.measure.str.startswith("lnM")
    for c in ["P0", "arm_mean", "arm_sd", "diff_mean", "diff_sd"]:
        prof[c + "_u"] = np.where(isl, prof[c] / prof.rv8, np.nan)
    prof.to_parquet(f"{T}/sim_block_profiles.parquet", index=False)
    prof.to_csv(f"{T}/sim_block_profiles.csv.gz", index=False)
    print("profiles", prof.shape)


if __name__ == "__main__":
    main()
