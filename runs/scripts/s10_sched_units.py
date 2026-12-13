#!/usr/bin/env python
"""Stage 10: units for the parameter-schedule runs (one run per pool carries pool state through the parameter changes).

 runs/units_sched/sched__<pool>.json     one unit per pool: window = `life` of the pool (start/end of units/life__<pool>.json),
                                         sources wrapper + btc_usd, arms P0 and P1 seeds 0..63, configurations below
 runs/tables/sched_unit_configs.csv      one row per (unit, cid): fee_variant, donation_variant, paramset, n schedule entries
 runs/tables/sched_regime_fees.csv       per May26 pool and regime: start, native fee, realized fee, window bounds
 runs/tables/sched_daily_donation_rates.csv   per pool and UTC day: donation log growth, covered seconds, annual rate

Configurations (cid = A|<fee variant>|<parameter set>|<donation variant>; curve = the pool's A: 9 legacy, 5 May26)
 May26 pools: parameter set `S` = the schedule R1..R4 at their on-chain start timestamps (R1 = first liquidity):
    lp_profit_fraction and adjustment_step cap of the regime (regime_table in common.py),
    fee `nat`  R1 std_fee 146/170 bp fee_gamma 0.0542, R2 std_fee 128/328 bp fee_gamma 0.03, R3 flat 130 bp,
               R4 flat = realized volume-weighted fee of the regime (the oracle fee policy is not expressible),
    fee `real` flat realized volume-weighted fee of each regime, in every regime.
 Legacy pools: parameter set `L` (lp_profit_fraction 0.5, step cap 1e9, flat 100 bp = the contract's fee; the
    configuration keeps the name `A|real|L`), no schedule except for the donation variant.
 Donation variants: b0 (none), donflat (one constant annual rate = life donation log growth / years, as the existing `don`
    arm), dondaily (rate changes at every UTC midnight: annual rate of a day = that day's donation log growth / (covered
    seconds / YEAR_S), donation log growth of an interval as common.donation_log_growth; days without donations: 0).
    The first and last day are partial: their rate uses the covered seconds, so that sum(rate dt) = life donation growth.
    Donation rates enter the fee model JSON (boost_rate), so every fee entry of the schedule carries the rate in force.

  ./py ../runs/scripts/s10_sched_units.py          (from sim/)
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import config as cfgmod

UD = f"{RUNS}/units_sched"
os.makedirs(UD, exist_ok=True)
BIG = 10 ** 9
ARMS = [dict(arm="P0"), dict(arm="P1", seeds=64)]
DAY = 86400


def flat_fee(bp, boost):
    return {"type": "flat_fee", "fee": bp / 1e4, "boost_rate": boost}


def std_fee(mid_bp, out_bp, gamma, boost):
    return {"type": "std_fee", "mid_fee": mid_bp / 1e4, "out_fee": out_bp / 1e4, "fee_gamma": gamma, "boost_rate": boost, "boost_mul": 1.0}


def daily_rates(pool, t0, t1):
    """UTC-day pieces of (t0, t1]: list of dict(day_start (entry time), a, b, covered_s, growth, rate_annual)."""
    first_midnight = (t0 // DAY + 1) * DAY
    edges = [t0] + list(range(first_midnight, t1, DAY)) + [t1]
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        g = donation_log_growth(pool, a, b)
        out.append(dict(pool=pool, entry_t=int(a) if a == t0 else int(a), a=int(a), b=int(b), covered_s=int(b - a), n_donations=g["n"],
                        log_growth=g["log_growth"], rate_annual=g["log_growth"] / ((b - a) / YEAR_S)))
    return out


def main():
    W = pd.read_csv(f"{RUNS}/tables/windows.csv")
    mend = market_end_ts()
    allmeta, regfees, dayrows = [], [], []
    for pool in POOLS:
        life = json.load(open(f"{RUNS}/units/life__{pool}.json"))
        t0, t1 = life["start_ts"], life["end_ts"]
        wl = W[(W.unit == f"life__{pool}")].iloc[0]
        assert wl.start_ts == t0 and wl.end_ts == t1
        rate_flat = float(wl.donation_rate_per_year)
        A = A_OF[ver_of(pool)]
        days = daily_rates(pool, t0, t1)
        dayrows += days
        assert abs(sum(d["log_growth"] for d in days) - wl.donation_log_growth) < 1e-12, (pool, sum(d["log_growth"] for d in days), wl.donation_log_growth)
        entry_t = np.array([d["a"] for d in days])
        rates = np.array([d["rate_annual"] for d in days])

        def rate_in_force(t):
            return float(rates[np.searchsorted(entry_t, t, side="right") - 1])

        # base run: the window's realized fee (stored `real` arm) / regime tables
        if ver_of(pool) == "v21":
            # the legacy contract charges a flat 100 bp; the volume-weighted average computed from swaps
            # (wl.realized_fee_bp, 99.9999 to 100.0000) differs from it only by rounding in the swap data
            real_bp = 100.0
            regimes = [dict(k=0, t=t0, real_bp=real_bp, nat=("flat", 100.0), lpf=0.5, step=BIG_STEP)]
        else:
            rt = regime_table(pool)
            st = regime_dates(pool)
            regimes = []
            for k in range(4):
                wr = W[W.unit == f"reg{k+1}__{pool}"].iloc[0]
                rf = realized_fee(pool, int(wr.start_ts), int(wr.end_ts))
                real_bp = rf["fee_rate_vw"] * 1e4
                r = rt[k]
                nat = ("flat", r["mid_bp"]) if r["mid_bp"] == r["out_bp"] else ("std", r["mid_bp"], r["out_bp"], r["fee_gamma"])
                if k == 3:
                    nat = ("flat", real_bp)          # oracle fee policy (R4) is not expressible: realized fee of the regime
                regimes.append(dict(k=k + 1, t=int(st[k]), real_bp=real_bp, nat=nat, lpf=r["lpf"], step=r["step_max"],
                                    window_start=int(wr.start_ts), window_end=int(wr.end_ts), n_swaps=rf["n"], policy=r["policy"]))
                regfees.append(dict(pool=pool, regime=k + 1, onchain_start_ts=int(st[k]), window_start_ts=int(wr.start_ts), window_end_ts=int(wr.end_ts),
                                    n_swaps=rf["n"], realized_fee_bp=real_bp, nat_fee=str(nat), lpf=r["lpf"], step_cap=r["step_max"]))

        def fee_json(fv, reg, boost):
            f = reg["real_bp"] if fv == "real" else None
            if fv == "real":
                return flat_fee(reg["real_bp"], boost)
            n = reg["nat"]
            return flat_fee(n[1], boost) if n[0] == "flat" else std_fee(n[1], n[2], n[3], boost)

        ex, meta = [], []
        for fv in (["nat", "real"] if ver_of(pool) == "v3" else ["real"]):
            for dv in ["b0", "donflat", "dondaily"]:
                ps = "S" if ver_of(pool) == "v3" else "L"
                boost0 = {"b0": 0.0, "donflat": rate_flat, "dondaily": rate_in_force(t0)}[dv]
                base = regimes[0]
                sched = []
                if ver_of(pool) == "v3":
                    for reg in regimes:       # R1 entry repeats the base parameters (tested to be a no-op)
                        b = {"b0": 0.0, "donflat": rate_flat, "dondaily": rate_in_force(reg["t"])}[dv]
                        sched.append({"t": reg["t"], "fee": fee_json(fv, reg, b), "lp_profit_fraction": reg["lpf"], "adjustment_step": reg["step"]})
                if dv == "dondaily":
                    sched += [{"t": int(d["a"]), "boost_rate": float(d["rate_annual"])} for d in days[1:]]
                    # day entries are applied after a regime entry at the same t (stable sort), and both carry the day's rate
                sched.sort(key=lambda e: e["t"])
                cid = f"A|{fv}|{ps}|{dv}"
                e = dict(name=cid, curve={"type": "stableswap", "A": A}, fee=fee_json(fv, base, boost0),
                         lp_profit_fraction=base["lpf"], adjustment_step=base["step"])
                if sched:
                    e["schedule"] = sched
                ex.append(e)
                meta.append(dict(unit=f"sched__{pool}", cid=cid, curve="A", A=A, fee_variant=fv, paramset=ps, donation_variant=dv,
                                 n_schedule_entries=len(sched), lpf_base=base["lpf"], step_base=base["step"],
                                 boost_rate_base=boost0, boost_rate_flat=rate_flat if dv == "donflat" else np.nan))
        spec = {"D": 2e7, "common": {"adjustment_step": 0.006, "ma_half_time": 600, "gas_fee": 0, "n": 2, "log": 0,
                                     "allowed_extra_profit": 1e-10, "ext_fee": float(os.environ.get("VH_EXT_FEE_BP", "0")) / 1e4}, "explicit": ex}
        cfgs = cfgmod.expand(spec)
        unit = f"sched__{pool}"
        out = dict(unit=unit, pool=pool, window="life", kind="sched", start_ts=t0, end_ts=t1, sources=life["sources"], arms=ARMS,
                   stride_p0_s=3600, stride_other_s=BIG, configs=cfgs)
        json.dump(out, open(f"{UD}/{unit}.json", "w"), default=float)
        allmeta.append(pd.DataFrame(meta))
        print(unit, len(cfgs), "configs", [len(c["minisim"].get("schedule", [])) for c in cfgs])
    pd.concat(allmeta, ignore_index=True).to_csv(f"{RUNS}/tables/sched_unit_configs.csv", index=False)
    pd.DataFrame(regfees).to_csv(f"{RUNS}/tables/sched_regime_fees.csv", index=False)
    pd.DataFrame(dayrows).to_csv(f"{RUNS}/tables/sched_daily_donation_rates.csv", index=False)


def regime_dates(pool):
    rt = regime_table(pool)
    return [first_liquidity_ts(pool)] + [r["start_ts"] for r in rt[1:]]


if __name__ == "__main__":
    main()
