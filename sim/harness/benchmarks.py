"""Benchmarks for the LP value: HODL and a rebalanced 50/50 portfolio that pays a
proportional fee on every rebalance.

Conventions (all stated, none tuned):
 * Portfolio of coin0 (numeraire) and coin1 priced at p (coin0 per coin1), initial value 1.
 * HODL: the initial 50/50 basket, untouched: 0.5 + 0.5 p_t/p_0.
 * Rebalance: restore exact 50/50 by selling N of the heavier asset.  The fee is
   fee * legs * N (legs=1: one market order of notional N; legs=2: fee on both legs).
   With w the risky weight before the trade, N = |2w-1| V / (2 - legs*fee), V' = V - legs*fee*N.
 * No slippage, execution at the grid price of the step that triggers the rebalance.
 * Periodic rule: rebalance at steps H, 2H, ...  Band rule: checked at every step; rebalance
   at the first step where |w - 0.5| >= delta (w = risky weight).  Values are marked to market
   (no liquidation cost at the end).
"""
from __future__ import annotations
import numpy as np

FEE_DEFAULT = 5e-4  # 5 bp


def hodl(p, p0=None):
    p = np.asarray(p, float)
    p0 = p[0] if p0 is None else p0
    return 0.5 + 0.5 * p / p0


def cp_feeless(p, p0=None):
    p = np.asarray(p, float)
    p0 = p[0] if p0 is None else p0
    return np.sqrt(p / p0)


def rebalance_multiplier(rho, fee, legs=1):
    """Factor applied to portfolio value by a rebalance when the price ratio since the last
    rebalance is rho (so the risky weight is w = rho/(1+rho))."""
    rho = np.asarray(rho, float)
    a = np.abs(rho - 1.0) / (rho + 1.0)           # |2w-1|
    return 1.0 - legs * fee * a / (2.0 - legs * fee)


class RebalancedPath:
    """Value of a rebalancing rule along a price path, evaluable at any step index."""

    def __init__(self, label, price, bidx, vafter):
        self.label = label
        self._p = price
        self.bidx = np.asarray(bidx, np.int64)      # rebalance step indices (first is 0)
        self.vafter = np.asarray(vafter, float)     # value just after each rebalance (V0=1)
        self.nreb = len(bidx) - 1

    def value(self, idx):
        idx = np.asarray(idx, np.int64)
        j = np.searchsorted(self.bidx, idx, side="right") - 1
        pb = self._p[self.bidx[j]]
        return self.vafter[j] * (0.5 + 0.5 * self._p[idx] / pb)

    def turnover(self):
        """Traded notional (units of V0) is not stored; kept for API symmetry."""
        return None


def periodic(price, H, fee=FEE_DEFAULT, legs=1, label=None):
    price = np.asarray(price, float)
    n = len(price)
    bidx = np.arange(0, n, H)
    if bidx[-1] == n - 1 and len(bidx) > 1:
        pass  # a rebalance exactly on the last step is a real rebalance (fee paid)
    pb = price[bidx]
    # period k runs from bidx[k] to bidx[k+1] (complete periods only)
    pe = price[bidx[1:]]
    rho = pe / pb[:-1]
    m = 0.5 + 0.5 * rho
    mult = m * rebalance_multiplier(rho, fee, legs)
    vafter = np.concatenate([[1.0], np.cumprod(mult)])
    return RebalancedPath(label or f"per{H}", price, bidx, vafter)


def band(price, delta, fee=FEE_DEFAULT, legs=1, label=None, chunk=2048):
    """Band-triggered rebalancing, delta in weight units (0.01 = one percentage point)."""
    price = np.asarray(price, float)
    n = len(price)
    lp = np.log(price)
    thr = 2.0 * np.arctanh(2.0 * delta)             # |ln(p_i/p_j)| at which |w-0.5| = delta
    bidx = [0]
    vafter = [1.0]
    j = 0
    v = 1.0
    while j < n - 1:
        found = -1
        lo = j + 1
        w = chunk
        while lo < n:
            hi = min(n, lo + w)
            hit = np.nonzero(np.abs(lp[lo:hi] - lp[j]) >= thr)[0]
            if hit.size:
                found = lo + int(hit[0])
                break
            lo = hi
            w = min(w * 2, 1 << 20)
        if found < 0:
            break
        rho = price[found] / price[j]
        v = v * (0.5 + 0.5 * rho) * float(rebalance_multiplier(rho, fee, legs))
        bidx.append(found)
        vafter.append(v)
        j = found
    return RebalancedPath(label or f"band{delta}", price, bidx, vafter)


def default_family(price, step_s=12, fee=FEE_DEFAULT, legs=1):
    """The family of the brief: periodic 1h,4h,1d,1w,30d and band 0.5,1,2,5,10 pp."""
    out = {}
    for lab, secs in [("per1h", 3600), ("per4h", 4 * 3600), ("per1d", 86400),
                      ("per1w", 7 * 86400), ("per30d", 30 * 86400)]:
        out[lab] = periodic(price, int(round(secs / step_s)), fee, legs, lab)
    for lab, d in [("band0.5", 0.005), ("band1", 0.01), ("band2", 0.02), ("band5", 0.05), ("band10", 0.10)]:
        out[lab] = band(price, d, fee, legs, lab)
    return out


def best_rule(family, idx):
    """Rule with the highest value at step index idx (a scalar), and its value."""
    vals = {k: float(v.value(np.array([idx]))[0]) for k, v in family.items()}
    k = max(vals, key=vals.get)
    return k, vals[k], vals
