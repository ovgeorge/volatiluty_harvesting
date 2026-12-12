#!/usr/bin/env python
"""Stage 0: does minisim's `A` equal the on-chain stableswap A?

Port of newton_D_2 / newton_y / Stableswap::computeD / computeY from sim/upstream-minisim/simulation.cpp
to Python Decimal (60 digits), same iteration and same stopping rules (|dD| <= 1e-6, |dy| <= 1e-12, 255 iterations).
For real swaps: state before the swap = end state of the previous event row (only swaps that are the single
state-changing operation of their block, so the pre-state is a stored state, not a replay value), real input amount,
output before fee = tokens_bought + fee (emitted).  Compared with the minisim output before fee.
Variants: D recomputed from balances (as minisim does) and D as stored on chain.
Several candidate A values are tried (on-chain A, A/2, 2A, A*N, A/N) so the answer is not assumed.

  ./py runs/scripts/s00_check_A_convention.py      (from sim/)  -> runs/tables/A_convention_*.csv
"""
import sys, os, json
from decimal import Decimal as Dm, getcontext
import numpy as np, pandas as pd

getcontext().prec = 60
ROOT = os.environ.get("VH_ROOT") or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = f"{ROOT}/runs/tables"
os.makedirs(OUT, exist_ok=True)
POOLS = ["wbtc_v21", "cbbtc_v21", "tbtc_v21", "wbtc_v3", "cbbtc_v3", "tbtc_v3"]
N = 2


def newton_D_2(A, x, D0):
    S = x[0] + x[1]
    D = D0
    A = A * N
    for _ in range(255):
        D_P = D
        for xi in x:
            D_P = D_P * D / (N * xi)
        Dprev = D
        D = (A * S + D_P * N) * D / ((A - 1) * D + (N + 1) * D_P)
        if abs(D - Dprev) <= Dm("1e-6"):
            return D
    return D


def newton_y(A, x, D, i):
    A = A * N
    other = 1 - i
    c = D * D / (x[other] * N)
    c = c * D / (A * N)
    b = x[other] + D / A - D
    y = D
    for _ in range(255):
        y_prev = y
        y = (y * y + c) / (2 * y + b)
        if abs(y - y_prev) <= Dm("1e-12"):
            return y
    return y


def compute_D(A, xp):
    D0 = 2 * (xp[0] * xp[1]).sqrt()
    return newton_D_2(A, xp, D0)


def out_before_fee(A, x0, x1, s, i_sell, dx, D_given=None):
    """minisim: xp = x*price; xp[i] = (x_i + dx)*price_i; y = newton_y(A, xp, D, j); out = x_j - y/price_j."""
    price = [Dm(1), s]
    xs = [x0, x1]
    xp = [xs[0] * price[0], xs[1] * price[1]]
    D = compute_D(A, xp) if D_given is None else D_given
    j = 1 - i_sell
    xp2 = list(xp)
    xp2[i_sell] = (xs[i_sell] + dx) * price[i_sell]
    yp = newton_y(A, xp2, D, j)
    y = yp / price[j]
    return xs[j] - y, D


def main():
    rng = np.random.default_rng(20261210)
    rows = []
    for pool in POOLS:
        ev = pd.read_parquet(f"{ROOT}/onchain/{pool}_events.parquet").reset_index(drop=True)
        sw = pd.read_parquet(f"{ROOT}/onchain/{pool}_swaps.parquet")
        A_chain = float(ev["A_stored"].iloc[-1]) / 1e4
        assert (ev["A_stored"] == ev["A_stored"].iloc[0]).all() and (ev["A_ramp_future"] == ev["A_stored"].iloc[0]).all()
        # swaps that are the only state-changing operation of their block
        single = ev[(ev.n_swaps == 1) & (ev.n_add_liquidity == 0) & (ev.n_remove_liquidity == 0) &
                    (ev.n_donation_events == 0) & (ev.n_param_events == 0)]
        prev = ev.shift(1).loc[single.index]
        m = sw.merge(single[["block"]].assign(row=single.index), on="block")
        m = m[m.row > 0].copy()
        m["prev_row"] = m.row - 1
        # require stored pre-state to agree with replayed price_scale_before and positive supply
        pv = ev.loc[m.prev_row.values]
        m["bal0"] = pv.bal_crvusd.values; m["bal1"] = pv.bal_asset.values
        m["bal0_raw"] = pv.bal_crvusd_raw.values; m["bal1_raw"] = pv.bal_asset_raw.values
        m["s_prev"] = pv.price_scale.values; m["D_stored"] = pv.D.values; m["D_raw"] = pv.D_raw.values
        m["supply"] = pv.lp_supply.values
        m = m[(m.supply > 0) & (np.abs(m.s_prev / m.price_scale_before - 1) < 1e-12)]
        # sample: 10 volume deciles x up to 30 swaps, ordered in time inside each (random)
        m["vdec"] = pd.qcut(m.volume_crvusd.rank(method="first"), 10, labels=False)
        parts = []
        for dcl in range(10):
            g = m[m.vdec == dcl]
            parts.append(g.sample(min(len(g), 30), random_state=int(rng.integers(1 << 30))))
        samp = pd.concat(parts)
        print(pool, "eligible", len(m), "sampled", len(samp), "A_chain", A_chain, flush=True)
        dec_asset = 8 if pool.startswith(("wbtc", "cbbtc")) else 18
        for _, r in samp.iterrows():
            x0 = Dm(int(r.bal0_raw)) / Dm(10 ** 18)
            x1 = Dm(int(r.bal1_raw)) / Dm(10 ** dec_asset)
            s = Dm(int(ev.loc[int(r.prev_row), 'price_scale_raw'])) / Dm(10 ** 18)
            sold_raw = int(r.tokens_sold_raw); bought_raw = int(r.tokens_bought_raw); fee_raw = int(r.fee_raw)
            i_sell = int(r.sold_id)
            dec = [18, dec_asset]
            dx = Dm(sold_raw) / Dm(10 ** dec[i_sell])
            j = 1 - i_sell
            real_out = Dm(bought_raw + fee_raw) / Dm(10 ** dec[j])
            D_stored = Dm(int(r.D_raw)) / Dm(10 ** 18)
            for lab, Atest in [("A_chain", A_chain), ("A_chain/2", A_chain / 2), ("A_chain*2", A_chain * 2),
                               ("A_chain*N", A_chain * 2), ("A_chain-1", A_chain - 1), ("A_chain+1", A_chain + 1)]:
                if lab == "A_chain*N":
                    continue
                for dlab, Dg in [("D_recomputed", None), ("D_stored", D_stored)]:
                    out, D_used = out_before_fee(Dm(repr(Atest)), x0, x1, s, i_sell, dx,
                                                 None if Dg is None else Dg)
                    rel = float((out - real_out) / real_out) if real_out > 0 else float("nan")
                    rows.append(dict(pool=pool, block=int(r.block), log_index=int(r.log_index), vol_decile=int(r.vdec),
                                     volume_crvusd=float(r.volume_crvusd), sold=r.sold_coin, A_label=lab, A_value=float(Atest),
                                     D_variant=dlab, real_out_raw=str(bought_raw + fee_raw), sim_out=float(out), real_out=float(real_out),
                                     rel_diff=rel, abs_diff_in_wei=float((out - real_out) * Dm(10 ** dec[j]))))
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/A_convention_samples.csv", index=False)
    df.to_parquet(f"{OUT}/A_convention_samples.parquet", index=False)
    qs = [0, .01, .05, .25, .5, .75, .95, .99, 1]
    out = []
    for (pool, lab, dl), g in df.groupby(["pool", "A_label", "D_variant"]):
        a = g.rel_diff.abs()
        row = dict(pool=pool, A_label=lab, A_value=g.A_value.iloc[0], D_variant=dl, n=len(g))
        for q in qs:
            row[f"abs_rel_q{int(q*100):03d}"] = a.quantile(q)
        row["signed_mean"] = g.rel_diff.mean()
        out.append(row)
    summ = pd.DataFrame(out)
    summ.to_csv(f"{OUT}/A_convention_summary.csv", index=False)
    # by size decile for the chain A
    c = df[df.A_label == "A_chain"].copy()
    c["abs_rel"] = c.rel_diff.abs(); c["abs_wei"] = c.abs_diff_in_wei.abs()
    d2 = c.groupby(["pool", "D_variant", "vol_decile"]).agg(
        n=("abs_rel", "size"), volume_median=("volume_crvusd", "median"), median_abs_rel=("abs_rel", "median"),
        max_abs_rel=("abs_rel", "max"), median_abs_wei=("abs_wei", "median"), max_abs_wei=("abs_wei", "max"),
        n_real_out_zero=("real_out", lambda x: int((x == 0).sum()))).reset_index()
    d2.to_csv(f"{OUT}/A_convention_by_size_decile.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print(summ[summ.A_label.isin(["A_chain"])].to_string())
    print(summ.groupby(["A_label", "D_variant"]).abs_rel_q050.median())


if __name__ == "__main__":
    main()
