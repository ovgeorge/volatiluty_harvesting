import os, sys, math
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import benchmarks as B, paths as P, config as C, measures as M, synthetic as S, minisim_io as IO


def rpath(n=5000, seed=1, sig=3e-4):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, sig, n)
    return 50000.0 * np.exp(np.concatenate([[0], np.cumsum(r)]))


# ---------------- paths
def test_p0_is_identity():
    p = rpath()
    assert np.array_equal(P.make_path(p, "P0"), p)


@pytest.mark.parametrize("seed", [0, 1, 7])
def test_p2_preserves_multiset_and_endpoint(seed):
    p = rpath(); r = P.log_returns(p)
    q = P.make_path(p, "P2", 0, seed, 123)
    rq = P.log_returns(q)
    assert np.allclose(np.sort(rq), np.sort(r), atol=1e-12, rtol=0)
    assert q[-1] == pytest.approx(p[-1], rel=1e-12) and q[0] == p[0]
    assert not np.allclose(rq, r)


def test_p1_preserves_abs_in_place_and_changes_signs():
    p = rpath(); r = P.log_returns(p)
    rq = P.log_returns(P.make_path(p, "P1", 0, 3, 5))
    assert np.allclose(np.abs(rq), np.abs(r), atol=1e-12, rtol=0)
    s = np.sign(rq) * np.sign(r)
    assert 0.45 < (s > 0).mean() < 0.55          # about half the signs flipped
    assert abs(np.sum(rq ** 2) - np.sum(r ** 2)) < 1e-15


@pytest.mark.parametrize("L", [1, 5, 300, 1234])
def test_p3_blocks_intact_and_endpoint(L):
    r = np.random.default_rng(0).normal(size=5003)
    rq = P.transform_returns(r, "P3", L, 2, 9)
    assert np.allclose(np.sort(rq), np.sort(r)) and rq.sum() == pytest.approx(r.sum())
    # every block of rq (except possibly where the short block sits) is a contiguous block of r
    starts, ends = P._blocks(len(r), L)
    blocks = {tuple(r[a:b]) for a, b in zip(starts, ends)}
    pos, seen = 0, 0
    lens = sorted(set(ends - starts))
    # reconstruct: walk through rq cutting blocks of length L, last short block somewhere
    # simple check: number of full blocks of r found verbatim in rq
    found = 0
    for k in range(0, len(rq) - L + 1, 1):
        pass
    rset = {tuple(r[a:b]) for a, b in zip(starts, ends) if b - a == L}
    cuts = 0
    i = 0
    while i < len(rq):
        blk = tuple(rq[i:i + L])
        if blk in rset:
            cuts += 1; i += L
        else:
            i += len(r) % L if len(r) % L else L   # short block
    assert cuts == len(rset)
    if L == 1:
        # L = 1 is a plain permutation of the returns (seeds differ from P2 by design: the arm code is part of the seed)
        assert np.array_equal(np.sort(rq), np.sort(r)) and not np.array_equal(rq, r)


def test_p3_L1_equals_p2_same_rng():
    r = np.random.default_rng(0).normal(size=1000)
    a = P.p3_block_permute(r, 1, np.random.default_rng(5)); b = P.p2_permute(r, np.random.default_rng(5))
    assert np.array_equal(a, b)
    a = P.p4_block_sign(r, 1, np.random.default_rng(5)); b = P.p1_sign(r, np.random.default_rng(5))
    assert np.array_equal(a, b)


def test_p4_abs_in_place_and_one_sign_per_block():
    r = np.random.default_rng(0).normal(size=1003)
    L = 100
    rq = P.transform_returns(r, "P4", L, 1, 3)
    assert np.allclose(np.abs(rq), np.abs(r))
    starts, ends = P._blocks(len(r), L)
    for a, b in zip(starts, ends):
        sgn = np.sign(rq[a:b] * r[a:b])
        assert np.all(sgn == sgn[0])
    assert np.sum(rq ** 2) == pytest.approx(np.sum(r ** 2))


def test_p5_reversal():
    p = rpath(); q = P.make_path(p, "P5")
    r, rq = P.log_returns(p), P.log_returns(q)
    assert np.allclose(rq, -r[::-1]) and q[0] == p[0]
    # true time reversal of the price series, up to the constant p0/p_end
    assert np.allclose(q / q[0], (p[::-1] / p[-1]))
    assert np.sum(rq ** 2) == pytest.approx(np.sum(r ** 2))


def test_seeds_deterministic_and_distinct():
    p = rpath()
    a = P.make_path(p, "P2", 0, 3, 1); b = P.make_path(p, "P2", 0, 3, 1); c = P.make_path(p, "P2", 0, 4, 1)
    assert np.array_equal(a, b) and not np.array_equal(a, c)


# ---------------- benchmarks: hand example
def test_rebalance_hand_example():
    # price 100 -> 110, one rebalance at the end, fee 5 bp on the sold leg.
    # V=1.05, w=0.55/1.05, |2w-1|=0.047619.., N=0.0476190*1.05/(2-0.0005)=0.0250063, cost=0.0005*N
    p = np.array([100.0, 110.0])
    b = B.periodic(p, 1, fee=5e-4)
    V = 1.05
    N = (0.05 / 1.05) * V / (2 - 5e-4)
    expect = V - 5e-4 * N
    assert b.vafter[-1] == pytest.approx(expect, rel=1e-14)
    assert expect == pytest.approx(1.0499874969, abs=1e-10)
    assert b.value(np.array([1]))[0] == pytest.approx(expect, rel=1e-14)
    # after the rebalance the portfolio is 50/50: value at the same index
    assert B.hodl(p)[1] == pytest.approx(1.05)


def test_fee_zero_matches_loop():
    p = rpath(2000, 3, 1e-3)
    b = B.periodic(p, 50, fee=0.0)
    v = 1.0
    for k in range(0, 2000, 50):
        v *= 0.5 + 0.5 * p[k + 50] / p[k]
    assert b.vafter[-1] == pytest.approx(v, rel=1e-12)


def _naive(p, delta, fee, legs=1):
    """explicit holdings simulation"""
    n0 = 0.5; n1 = 0.5 / p[0]; nreb = 0
    for i in range(1, len(p)):
        V = n0 + n1 * p[i]
        w = n1 * p[i] / V
        if abs(w - 0.5) >= delta - 1e-15:
            heavy_is_1 = w > 0.5
            N = abs(2 * w - 1) * V / (2 - legs * fee)
            cost = legs * fee * N
            V2 = V - cost
            n0 = V2 / 2; n1 = V2 / 2 / p[i]; nreb += 1
    return n0 + n1 * p[-1], nreb


@pytest.mark.parametrize("delta", [0.005, 0.02, 0.1])
@pytest.mark.parametrize("legs", [1, 2])
def test_band_matches_naive_holdings(delta, legs):
    p = rpath(20000, 5, 1e-3)
    b = B.band(p, delta, fee=5e-4, legs=legs, chunk=64)
    v, nreb = _naive(p, delta, 5e-4, legs)
    assert b.value(np.array([len(p) - 1]))[0] == pytest.approx(v, rel=1e-9)
    assert b.nreb == nreb


def test_value_at_arbitrary_index():
    p = rpath(3000, 8, 1e-3)
    b = B.band(p, 0.01, 5e-4)
    # compare with naive evaluation at an intermediate index
    for end in (777, 1500, 2999):
        v, _ = _naive(p[:end + 1], 0.01, 5e-4)
        assert b.value(np.array([end]))[0] == pytest.approx(v, rel=1e-9)
    c = B.periodic(p, 100, 5e-4)
    k = 1234
    j = (k // 100) * 100
    assert c.value(np.array([k]))[0] == pytest.approx(c.value(np.array([j]))[0] * (0.5 + 0.5 * p[k] / p[j]) / (0.5 + 0.5), rel=1e-12)


def test_cp_feeless_and_hodl():
    p = np.array([100.0, 121.0])
    assert B.cp_feeless(p)[1] == pytest.approx(1.1) and B.hodl(p)[1] == pytest.approx(1.105)


# ---------------- config
def test_default_config_count_and_unique():
    cfgs = C.expand(os.path.join(os.path.dirname(__file__), "..", "configs", "default.json"))
    assert len(cfgs) == 5 * 6 * 2 * 2
    assert cfgs[0]["minisim"]["fee"]["fee"] == pytest.approx(5e-4)


# ---------------- measures
def test_measures_from_handmade_rows():
    price = np.array([100.0, 102.0, 99.0, 104.0])
    rows = pd.DataFrame({"i": [0, 3], "t": [0, 36], "p": price[[0, 3]], "x0": [10.0, 9.0], "x1": [0.1, 0.12],
                         "s": [100.0, 101.0], "xcp_real": [1.0, 1.01], "xcp_profit": [1.0, 1.02], "notional": [0.0, 5.0],
                         "int_dev": [0.0, 0.36], "int_fee": [0.0, 0.0108], "n_trades": [0, 2], "n_moves": [0, 1],
                         "abs_move": [0.0, 0.01], "max_trade_notional": [0.0, 3.0], "ln_boost": [0.0, 0.001]})
    bench = {"x": np.array([1.0, 1.02])}
    m = M.compute(rows, price, bench, step_s=12)
    V0 = 10 + 0.1 * 100; V1 = 9 + 0.12 * 104
    assert m.lnM3[1] == pytest.approx(math.log(V1 / (V0 * math.sqrt(1.04))))
    assert m.lnM4[1] == pytest.approx(math.log(V1 / (0.5 * V0 + 0.5 * V0 * 1.04)))
    assert m["lnM5_x"][1] == pytest.approx(math.log(V1 / V0 / 1.02))
    assert m.lnM1[1] == pytest.approx(math.log(1.01)) and m.lnM2[1] == pytest.approx(math.log(1.02))
    rv = sum(np.diff(np.log(price)) ** 2)
    assert m.rv8_total[0] == pytest.approx(rv / 8)
    assert m.lnM3_u[1] == pytest.approx(m.lnM3[1] / (rv / 8))
    assert m.mean_abs_dev[1] == pytest.approx(0.36 / 36)


def test_kappa():
    assert M.kappa_of(0.0, 1e-3) == 0.0
    assert M.kappa_of(1e-3, 1e-3) == pytest.approx(np.sqrt(2) / (1 + np.sqrt(2)))


# ---------------- synthetic
def test_random_walk_rv():
    r = S.random_walk_returns(200000, 0.5, np.random.default_rng(0))
    sig = 0.5 * math.sqrt(12 / (365 * 86400))
    assert np.sqrt(np.mean(r ** 2)) == pytest.approx(sig, rel=0.01)


def test_ou_rv_matched_and_half_life():
    sig = 3e-4
    r = S.ou_returns(400000, 3600 // 12, sig, np.random.default_rng(1))
    assert np.sqrt(np.mean(r ** 2)) == pytest.approx(sig, rel=0.02)
    x = np.cumsum(r)
    # lag-1 hour autocorrelation of level ~ 0.5 (half-life 1h)
    h = 300
    ac = np.corrcoef(x[:-h], x[h:])[0, 1]
    assert ac == pytest.approx(0.5, abs=0.12)


def test_trend_has_positive_autocorrelation():
    r = S.trend_returns(300000, 3e-4, q=0.5, rho=0.9, rng=np.random.default_rng(2))
    assert np.sqrt(np.mean(r ** 2)) == pytest.approx(3e-4 * math.sqrt(1 + 0.25 / 300), rel=0.01)  # per-step variance sigma^2 (1 + q^2/block_steps)
    h = 300
    agg = r[: len(r) // h * h].reshape(-1, h).sum(1)
    assert np.corrcoef(agg[:-1], agg[1:])[0, 1] > 0.1


def test_sv_zero_autocorr_and_clustering():
    r = S.sv_returns(400000, 0.5, 1.0, 2 * 7200, np.random.default_rng(3))
    assert abs(np.corrcoef(r[:-1], r[1:])[0, 1]) < 0.01
    a = np.abs(r)
    assert np.corrcoef(a[:-1], a[1:])[0, 1] > 0.1


# ---------------- end to end smoke (runs the patched binary)
@pytest.mark.skipif(not os.path.exists(IO.PATCHED), reason="patched minisim not built")
def test_end_to_end_small(tmp_path):
    import run
    p = rpath(3000, 11, 3e-4)
    t = 1_700_000_000 + 12 * np.arange(len(p))
    np.savez(tmp_path / "src.npz", t=t, price=p)
    cfg = tmp_path / "c.json"
    cfg.write_text('{"D":2e7,"curves":[{"name":"cp","curve":{"type":"constant_product"}}],"fees_bp":[30],"lp_profit_fraction":[0.45],"boost_rate":[0]}')
    out = tmp_path / "out"
    run.main(["--prices", str(tmp_path / "src.npz"), "--config", str(cfg), "--arms", "P0,P2,P3,P4", "--seeds", "2",
              "--block-lengths", "1m,1h", "--outdir", str(out), "--workers", "2", "--threads-per-job", "1",
              "--stride-p0", "600", "--stride-other", "1200", "--workdir", str(tmp_path / "w")])
    t_ = pd.read_parquet(out / "terminal.parquet")
    assert set(t_.arm) == {"P0", "P2", "P3", "P4"} and len(t_) == 1 + 2 + 4 + 4
    # every arm run here (P0, P2, P3, P4) keeps the multiset of squared returns, so RV is the same in all rows
    assert np.allclose(t_.rv_total, t_.rv_total.iloc[0], rtol=1e-12, atol=0)
    p2 = t_[t_.arm.isin(["P0", "P2", "P3"])]
    assert np.allclose(p2.x_net_total, p2.x_net_total.iloc[0], atol=1e-12)
    # CP identity: M3 = M1 cosh(z/2) at every recorded row
    s = pd.read_parquet(out / "series_P0.parquet")
    assert np.allclose(s.lnM3, s.lnM1 + np.log(np.cosh(s.z_cp / 2)), atol=2e-7)
