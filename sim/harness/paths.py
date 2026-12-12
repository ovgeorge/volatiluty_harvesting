"""Path arms: transformations of the log returns r_i of a driving price series.

 P0 actual path (identity; the original price array is used, not a rebuilt one)
 P1 sign randomisation, r_i -> e_i r_i
 P2 full permutation of r_i
 P3 block permutation (blocks of L consecutive returns shuffled as units; a short last block is a unit too)
 P4 block sign randomisation (one random sign per block)
 P5 time reversal: the price series reversed in time.  Its returns are -r[::-1]; to keep every
    arm starting at the same price p0 the path is p0*exp(cumsum(-r[::-1])), i.e. the true reversed
    series multiplied by the constant p0/p_end.  The pool is price-level covariant, so this is the same
    experiment as running the reversed series itself.
Seeds: numpy SeedSequence([base_seed, arm_code, L, seed_index]); all recorded in the outputs.
"""
from __future__ import annotations
import numpy as np

ARM_CODE = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "P4": 4, "P5": 5}


def log_returns(price):
    return np.diff(np.log(np.asarray(price, float)))


def price_from_returns(p0, r):
    out = np.empty(len(r) + 1)
    out[0] = p0
    out[1:] = p0 * np.exp(np.cumsum(r))
    return out


def rng_for(base_seed, arm, L, seed_index):
    return np.random.default_rng(np.random.SeedSequence([int(base_seed), ARM_CODE[arm], int(L), int(seed_index)]))


def p1_sign(r, rng):
    e = rng.integers(0, 2, size=len(r)) * 2 - 1
    return r * e


def p2_permute(r, rng):
    return r[rng.permutation(len(r))]


def _blocks(n, L):
    nb = -(-n // L)
    starts = np.arange(nb) * L
    ends = np.minimum(starts + L, n)
    return starts, ends


def p3_block_permute(r, L, rng):
    n = len(r)
    starts, ends = _blocks(n, L)
    order = rng.permutation(len(starts))
    return np.concatenate([r[starts[k]:ends[k]] for k in order])


def p4_block_sign(r, L, rng):
    n = len(r)
    starts, ends = _blocks(n, L)
    e = rng.integers(0, 2, size=len(starts)) * 2 - 1
    return r * np.repeat(e, ends - starts)


def p5_reverse(r):
    return -r[::-1]


def transform_returns(r, arm, L=0, seed_index=0, base_seed=0):
    """Return the transformed return vector for an arm."""
    if arm == "P0":
        return r.copy()
    if arm == "P5":
        return p5_reverse(r)
    rng = rng_for(base_seed, arm, L, seed_index)
    if arm == "P1":
        return p1_sign(r, rng)
    if arm == "P2":
        return p2_permute(r, rng)
    if arm == "P3":
        return p3_block_permute(r, L, rng)
    if arm == "P4":
        return p4_block_sign(r, L, rng)
    raise ValueError(arm)


def make_path(price, arm, L=0, seed_index=0, base_seed=0):
    """Price series of the arm (same length and t grid as `price`)."""
    price = np.asarray(price, float)
    if arm == "P0":
        return price.copy()
    r = log_returns(price)
    rt = transform_returns(r, arm, L, seed_index, base_seed)
    return price_from_returns(price[0], rt)
