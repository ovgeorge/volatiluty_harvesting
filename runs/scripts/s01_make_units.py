#!/usr/bin/env python
"""Stage 1: windows, parameter sets, simulator configurations -> runs/units/<unit>.json, runs/tables/windows.csv,
runs/tables/unit_configs.csv.

Windows
  life         every pool, first liquidity .. end of market series
  reg1..reg4   May26 pools: fee/parameter regimes (start = first liquidity, then each policy_address change in the
               stored state series); legacy pools cut at the same four dates as the May26 pool of the same wrapper
  roll_YYYY-MM_{30d,90d,end}   first of each calendar month inside the pool's life, horizons 30 d, 90 d, to end

Per window: curves {pool A, constant_product}; fees {realized flat, native, grid 30/60/100/130/200 bp};
parameter sets (lp_profit_fraction, adjustment_step cap) per regime.  One boost (donation) configuration per
realized-fee configuration, rate = realized donation log growth of the window, annualised (separate arm cid '...|don').

  ./py runs/scripts/s01_make_units.py        (from sim/)
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import config as cfgmod

UNITS = f"{RUNS}/units"
os.makedirs(UNITS, exist_ok=True)
os.makedirs(f"{RUNS}/tables", exist_ok=True)

ARMS_FULL = [dict(arm="P0"), dict(arm="P1", seeds=64), dict(arm="P2", seeds=64),
             dict(arm="P3", seeds=16, L=["5m", "1h", "1d", "7d"]), dict(arm="P4", seeds=16, L=["5m", "1h", "1d", "7d"]),
             dict(arm="P5")]
ARMS_ROLL = [dict(arm="P0"), dict(arm="P1", seeds=32)]
BIG = 10 ** 9


def paramsets_for(pool):
    if ver_of(pool) == "v21":
        return {"L": dict(lpf=0.5, step=BIG_STEP, nat=("flat", 100.0))}
    out = {}
    for r in regime_table(pool):
        nat = ("flat", r["mid_bp"]) if r["mid_bp"] == r["out_bp"] else ("std", r["mid_bp"], r["out_bp"], r["fee_gamma"])
        out[f"R{r['k']}"] = dict(lpf=r["lpf"], step=r["step_max"], nat=nat, start_ts=r["start_ts"], policy=r["policy"])
    return out


def regime_dates(wrapper):
    """Start timestamps of the 4 regimes of the May26 pool of this wrapper; R1 starts at its first liquidity."""
    pool = f"{wrapper}_v3"
    rt = regime_table(pool)
    st = [first_liquidity_ts(pool)] + [r["start_ts"] for r in rt[1:]]
    return st


def curve_spec(curve, A):
    return {"type": "constant_product"} if curve == "cp" else {"type": "stableswap", "A": A}


def build_configs(pool, psets, real_bp, don_rate, extra_lpf05=False):
    A = A_OF[ver_of(pool)]
    ex, meta = [], []

    def add(curve, feekey, ps, boost, fee, lpf, step, native_alias=""):
        cid = f"{curve}|{feekey}|{ps}|{'don' if boost > 0 else 'b0'}"
        if fee[0] == "flat":
            fm = {"type": "flat_fee", "fee": fee[1] / 1e4, "boost_rate": boost}
            bp, mid, out, gam = fee[1], np.nan, np.nan, np.nan
        else:
            fm = {"type": "std_fee", "mid_fee": fee[1] / 1e4, "out_fee": fee[2] / 1e4, "fee_gamma": fee[3], "boost_rate": boost, "boost_mul": 1.0}
            bp, mid, out, gam = np.nan, fee[1], fee[2], fee[3]
        ex.append(dict(name=cid, curve=curve_spec(curve, A), fee=fm, lp_profit_fraction=lpf, adjustment_step=step))
        meta.append(dict(cid=cid, curve=curve, A=(A if curve == "A" else np.nan), fee_kind=feekey, fee_bp=bp, mid_bp=mid, out_bp=out,
                         fee_gamma=gam, paramset=ps, lpf=lpf, step=step, boost_rate=boost, native_alias=native_alias))

    for ps, p in psets.items():
        for curve in ["A", "cp"]:
            add(curve, "real", ps, 0.0, ("flat", real_bp), p["lpf"], p["step"])
            alias = ""
            if p["nat"][0] == "flat" and p["nat"][1] in GRID_BP:
                alias = f"g{int(p['nat'][1])}"
            else:
                add(curve, "nat", ps, 0.0, p["nat"], p["lpf"], p["step"])
            for g in GRID_BP:
                add(curve, f"g{g}", ps, 0.0, ("flat", float(g)), p["lpf"], p["step"], native_alias=("native" if alias == f"g{g}" else ""))
            if don_rate is not None:
                add(curve, "real", ps, don_rate, ("flat", real_bp), p["lpf"], p["step"])
    if extra_lpf05:
        p = psets["R1"]
        for curve in ["A", "cp"]:
            add(curve, "nat", "R1x", 0.0, p["nat"], 0.5, p["step"])
    spec = {"D": 2e7, "common": {"adjustment_step": 0.006, "ma_half_time": 600, "gas_fee": 0, "n": 2, "log": 0,
                                "allowed_extra_profit": 1e-10, "ext_fee": 0.0}, "explicit": ex}
    cfgs = cfgmod.expand(spec)
    return cfgs, pd.DataFrame(meta)


def window_facts(pool, key, kind, req_start, req_end, pset_names):
    t, _ = market(BTC)
    i0 = first_slot_at_or_after(t, req_start)
    i1 = int(np.searchsorted(t, req_end, side="right") - 1)
    t0, t1 = int(t[i0]), int(t[i1])
    rf = realized_fee(pool, t0, t1)
    dg = donation_log_growth(pool, t0, t1)
    yrs = (t1 - t0) / YEAR_S
    return dict(pool=pool, window=key, kind=kind, start_ts=t0, end_ts=t1, start_utc=pd.Timestamp(t0, unit="s", tz="UTC").isoformat(),
                end_utc=pd.Timestamp(t1, unit="s", tz="UTC").isoformat(), days=(t1 - t0) / 86400.0, n_slots=i1 - i0 + 1,
                n_swaps=rf["n"], realized_fee_bp=rf["fee_rate_vw"] * 1e4, fee_income_over_volume_bp=rf["fee_income_over_volume"] * 1e4,
                volume_crvusd=rf["volume"], n_donations=dg["n"], donation_value=dg["value"], donation_log_growth=dg["log_growth"],
                donation_rate_per_year=dg["log_growth"] / yrs, paramsets=",".join(pset_names)), rf, dg


def month_starts(first_ts, end_ts):
    d = pd.Timestamp(first_ts, unit="s", tz="UTC").normalize()
    m = (d + pd.offsets.MonthBegin(1)) if d.day != 1 else d
    out = []
    while int(m.timestamp()) < end_ts - 86400:
        out.append(m)
        m = m + pd.offsets.MonthBegin(1)
    return out


def main():
    mend = market_end_ts()
    windows, allmeta = [], []

    def emit(pool, key, kind, req_start, req_end, psets_use, arms, stride_p0, extra=False):
        psets_all = paramsets_for(pool)
        psets = {k: psets_all[k] for k in psets_use}
        wf, rf, dg = window_facts(pool, key, kind, req_start, req_end, list(psets))
        if wf["n_slots"] < 100:
            return
        cfgs, meta = build_configs(pool, psets, rf["fee_rate_vw"] * 1e4, wf["donation_rate_per_year"] if dg["n"] > 0 else None, extra)
        unit = f"{key}__{pool}"
        spec = dict(unit=unit, pool=pool, window=key, kind=kind, start_ts=wf["start_ts"], end_ts=wf["end_ts"],
                    sources=[source_name(pool, "wrapper"), BTC], arms=arms, stride_p0_s=stride_p0, stride_other_s=BIG,
                    configs=cfgs)
        json.dump(spec, open(f"{UNITS}/{unit}.json", "w"), default=float)
        wf["unit"] = unit
        wf["n_configs"] = len(cfgs)
        windows.append(wf)
        meta.insert(0, "unit", unit)
        allmeta.append(meta)

    for pool in POOLS:
        ps_all = paramsets_for(pool)
        # life
        emit(pool, "life", "life", first_liquidity_ts(pool), mend, list(ps_all), ARMS_FULL, 3600)
        # regimes (legacy cut at the dates of the same wrapper's May26 pool)
        st = regime_dates(wrap_of(pool))
        for k in range(4):
            a = st[k]
            b = st[k + 1] if k < 3 else mend
            if ver_of(pool) == "v3":
                emit(pool, f"reg{k+1}", "regime", a, b, [f"R{k+1}"], ARMS_FULL, 3600, extra=(k == 0))
            else:
                emit(pool, f"reg{k+1}", "legacy_cut", a, b, ["L"], ARMS_FULL, 3600)
        # rolling windows
        for m in month_starts(first_liquidity_ts(pool), mend):
            ts = int(m.timestamp())
            label = m.strftime("%Y-%m")
            for hname, h in [("30d", 30), ("90d", 90), ("end", None)]:
                end = mend if h is None else ts + h * 86400
                if end > mend:
                    continue
                if ver_of(pool) == "v3":
                    # regime parameter set in force at window start (limitation: windows crossing regimes keep it)
                    stt = [first_liquidity_ts(pool)] + [r["start_ts"] for r in regime_table(pool)[1:]]
                    k = max(i for i, s in enumerate(stt) if s <= ts)
                    use = [f"R{k+1}"]
                else:
                    use = ["L"]
                emit(pool, f"roll_{label}_{hname}", "roll", ts, end, use, ARMS_ROLL, BIG)
    W = pd.DataFrame(windows)
    W.to_csv(f"{RUNS}/tables/windows.csv", index=False)
    pd.concat(allmeta, ignore_index=True).to_csv(f"{RUNS}/tables/unit_configs.csv", index=False)
    print(W.groupby("kind").agg(n=("unit", "size"), configs=("n_configs", "sum")))
    print(W[W.kind != "roll"][["unit", "start_utc", "end_utc", "days", "n_swaps", "realized_fee_bp", "fee_income_over_volume_bp",
                              "donation_rate_per_year", "n_configs"]].to_string())


if __name__ == "__main__":
    main()
