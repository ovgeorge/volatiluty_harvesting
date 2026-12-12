#!/usr/bin/env python
"""Stage 12: collect runs/out_sched into tables.

 runs/tables/sim_sched_terminal.parquet   one row per (unit, source, cid, arm, seed): all harness terminal columns (as sim_terminal_life)
                                          + pool, window, kind, driver, fee_variant, paramset, donation_variant, curve, lpf_cfg, step,
                                          boost_rate (base config), fee_income_proxy; fee_now, lpf_now, step_now, boost_annual_now =
                                          parameters in force at the terminal row
 runs/tables/sim_sched_series.parquet     hourly P0 rows of every configuration: the columns of sim_P0_series_life + price_scale, fee_now,
                                          lpf_now, step_now, boost_annual_now (parameters in force at the row), pool, driver, fee_variant,
                                          paramset, donation_variant
 runs/tables/sim_sched_failures.csv       failed tasks/configurations
 runs/tables/sched_checks_donation.csv    final donation_log of every P0 run vs the life donation log growth (windows.csv)
 runs/tables/sched_checks_params.csv      parameters in force (series) at the first hourly row at/after each regime start vs the schedule

  ./py ../runs/scripts/s12_sched_collect.py           (from sim/)
"""
import glob, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

T = f"{RUNS}/tables"
OUT = f"{RUNS}/out_sched"
SER_COLS = ["unit", "source", "cid", "i", "t", "lnM1", "lnM2", "lnM3", "lnM4", "z", "rv_cum", "x_net", "mean_abs_dev", "turnover", "n_trades", "n_moves",
            "abs_move", "donation_log", "rv8_total", "lnM5_per30d", "lnM5_per1w", "lnM5_per1d", "price_scale", "fee_now", "lpf_now", "step_now", "boost_annual_now"]


def fill_params(df):
    """Configurations without a `schedule` key (legacy b0 / donflat) do not write the parameter columns: fill them from the
    configuration (flat fee, constant parameters)."""
    for u in df.unit.unique():
        spec = {c["cid"]: c["minisim"] for c in json.load(open(f"{RUNS}/units_sched/{u}.json"))["configs"]}
        for cid, m in spec.items():
            if "schedule" in m:
                continue
            assert m["fee"]["type"] == "flat_fee"
            k = (df.unit == u) & (df.cid == cid)
            assert df.loc[k, "fee_now"].isna().all()
            df.loc[k, "fee_now"] = m["fee"]["fee"]
            df.loc[k, "lpf_now"] = m["lp_profit_fraction"]
            df.loc[k, "step_now"] = m["adjustment_step"]
            df.loc[k, "boost_annual_now"] = m["fee"]["boost_rate"]
    return df


def main():
    CM = pd.read_csv(f"{T}/sched_unit_configs.csv")
    W = pd.read_csv(f"{T}/windows.csv").set_index("unit")
    units = sorted(os.path.basename(d) for d in glob.glob(f"{OUT}/sched__*"))
    terms, sers, fails = [], [], []
    for u in units:
        pool = u.replace("sched__", "")
        for f in sorted(glob.glob(f"{OUT}/{u}/parts/*.terminal.parquet")):
            terms.append(pd.read_parquet(f))
        for f in sorted(glob.glob(f"{OUT}/{u}/parts/*.failed.json")):
            for cid, tb in json.load(open(f)).items():
                fails.append(dict(unit=u, task=os.path.basename(f).replace(".failed.json", ""), cid=cid, traceback_tail=tb[-600:]))
        for f in sorted(glob.glob(f"{OUT}/{u}/parts/*__P0_s0.series.parquet")):
            if os.path.exists(f.replace(".series.parquet", ".terminal.parquet")):
                sers.append(pd.read_parquet(f, columns=SER_COLS))
    pd.DataFrame(fails, columns=["unit", "task", "cid", "traceback_tail"]).to_csv(f"{T}/sim_sched_failures.csv", index=False)
    term = pd.concat(terms, ignore_index=True)
    print("terminal rows", len(term), "ALL_FAILED rows", int((term.cid == "ALL_FAILED").sum()), "failures", len(fails))
    term = term[term.cid != "ALL_FAILED"].copy()
    term["pool"] = term.unit.str.replace("sched__", "", regex=False)
    term["window"] = "life"
    term["kind"] = "sched"
    term["driver"] = np.where(term.source == BTC, "btc_usd", "wrapper")
    cm = CM.rename(columns={"lpf_base": "lpf_cfg", "step_base": "step", "boost_rate_base": "boost_rate"})[
        ["unit", "cid", "curve", "fee_variant", "paramset", "donation_variant", "n_schedule_entries", "lpf_cfg", "step", "boost_rate"]]
    term = term.merge(cm, on=["unit", "cid"], how="left", validate="many_to_one")
    assert term.fee_variant.notna().all()
    term = fill_params(term)
    term["fee_income_proxy"] = term["turnover"] * term["mean_fee"]
    num = term.select_dtypes("number")
    print("non-finite numeric cells:", int((~np.isfinite(num.to_numpy())).sum()), "(NaN expected only in c_local-type columns for A=9)")
    term.to_parquet(f"{T}/sim_sched_terminal.parquet", index=False)
    ser = pd.concat(sers, ignore_index=True)
    ser["pool"] = ser.unit.str.replace("sched__", "", regex=False)
    ser["driver"] = np.where(ser.source == BTC, "btc_usd", "wrapper")
    ser = fill_params(ser)
    ser = ser.merge(cm[["unit", "cid", "fee_variant", "paramset", "donation_variant"]], on=["unit", "cid"], how="left")
    ser.to_parquet(f"{T}/sim_sched_series.parquet", index=False)
    print("series", ser.shape)
    # donation check: final donation_log of P0 vs life donation log growth
    p0 = term[term.arm == "P0"].copy()
    p0["life_donation_log_growth"] = p0.unit.map(lambda u: W.loc[f"life__{u.replace('sched__', '')}", "donation_log_growth"])
    p0["diff"] = p0.donation_log - p0.life_donation_log_growth
    p0[["unit", "source", "cid", "donation_variant", "donation_log", "life_donation_log_growth", "diff"]].to_csv(f"{T}/sched_checks_donation.csv", index=False)
    # parameters in force at the first hourly row at/after each regime start
    rf = pd.read_csv(f"{T}/sched_regime_fees.csv")
    rows = []
    for r in rf.to_dict("records"):
        s = ser[(ser.pool == r["pool"]) & (ser.paramset == "S") & (ser.t >= r["onchain_start_ts"])]
        s = s.sort_values("t").groupby(["source", "cid"]).head(1)
        for x in s.to_dict("records"):
            rows.append(dict(pool=r["pool"], regime=r["regime"], source=x["source"], cid=x["cid"], t=x["t"], onchain_start_ts=r["onchain_start_ts"],
                             fee_now=x["fee_now"], expected_real_fee=r["realized_fee_bp"] / 1e4, expected_nat=r["nat_fee"], lpf_now=x["lpf_now"],
                             expected_lpf=r["lpf"], step_now=x["step_now"], expected_step=r["step_cap"], boost_annual_now=x["boost_annual_now"]))
    pd.DataFrame(rows).to_csv(f"{T}/sched_checks_params.csv", index=False)
    print("checks written")


if __name__ == "__main__":
    main()
