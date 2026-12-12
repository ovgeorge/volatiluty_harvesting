"""Tests of the parameter-schedule patch (sim/sched-minisim, patch sim/patches/0002-parameter-schedule.patch).

Run:  cd sim && ./py -m pytest harness/tests/test_schedule.py
The binary under test can be replaced with the environment variable MINISIM_SCHED_BIN (used to confirm that every
test fails on a deliberately broken binary).  Every comparison is exact unless a bound is derived in the comment next to it.
"""
import copy, json, os, sys, subprocess
import numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import minisim_io as IO

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.abspath(os.path.join(HERE, "..", ".."))
SCHED = os.environ.get("MINISIM_SCHED_BIN", os.path.join(SIM, "sched-minisim", "minisim"))
PATCHED = os.path.join(SIM, "patched-minisim", "minisim")
LD_EPS = float(np.finfo(np.longdouble).eps)          # 1.08e-19
PRINT = 5e-19                                        # the JSON writer prints %.19Lg: relative rounding error of a printed value <= 5e-19


def eq19(a, want):
    """a (parsed from a %.19Lg print) equals the long-double value `want` to the printing precision."""
    a = np.asarray(a, dtype=np.longdouble)
    return bool(np.all(np.abs(a - want) <= PRINT * np.abs(want)))
DT = 12
YEAR = 86400 * 365

BASE_COLS = ["t", "token0", "token1", "price_oracle", "price_scale", "profit", "xcp", "boost_rate", "i", "p", "x0", "x1", "s",
             "xcp_real", "xcp_profit", "n_trades", "notional", "max_trade_notional", "n_moves", "abs_move", "int_dev", "int_fee", "ln_boost"]
EXTRA_COLS = ["fee_now", "lpf_now", "step_now", "boost_annual_now"]


def make_path(n=8000, seed=3, sig=1.5e-3, t0=1_760_000_000):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, sig, n)
    p = 1e5 * np.exp(np.concatenate([[0], np.cumsum(r)]))
    t = t0 + DT * np.arange(n + 1, dtype=np.int64)
    return t, p


T_GRID, P_GRID = make_path()


def cfg(curve="A", fee=None, lpf=0.3, step=0.006, schedule=None):
    c = {"curve": {"type": "stableswap", "A": 5.0} if curve == "A" else {"type": "constant_product"},
         "fee": fee or {"type": "flat_fee", "fee": 0.003, "boost_rate": 0.0}, "D": 2e7, "adjustment_step": step,
         "ma_half_time": 600, "gas_fee": 0, "n": 2, "log": 0, "allowed_extra_profit": 1e-10, "ext_fee": 0.0,
         "lp_profit_fraction": lpf}
    if schedule is not None:
        c["schedule"] = schedule
    return c


def flat(f, b=0.0):
    return {"type": "flat_fee", "fee": f, "boost_rate": b}


def std(mid, out, gam, b=0.0, mul=1.0):
    return {"type": "std_fee", "mid_fee": mid, "out_fee": out, "fee_gamma": gam, "boost_rate": b, "boost_mul": mul}


def run_files(tmp_path, binary, c, tag, skip=1, t=None, p=None):
    t = T_GRID if t is None else t
    p = P_GRID if p is None else p
    d = tmp_path / tag
    d.mkdir(parents=True, exist_ok=True)
    data = str(d / "series.json")
    IO.write_series(data, t, p)
    job = str(d / "job.json")
    IO.write_job(job, [c], data)
    IO.run_minisim(job, str(d / "out_"), skip, binary=binary)
    return str(d / "out_0.json")


def load(path):
    """Rows as dict of long-double arrays (full %.19Lg precision kept; ints stay int)."""
    with open(path) as f:
        rows = json.load(f, parse_float=np.longdouble)
    cols = {}
    for k in rows[0]:
        v = [r[k] for r in rows]
        # "%.19Lg" prints 0 as "0" (parsed as int): only these columns are integers, all others long double
        cols[k] = np.array(v, dtype=np.int64) if k in ("t", "i", "n_trades", "n_moves") else np.array(v, dtype=np.longdouble)
    return cols


def run(tmp_path, c, tag, binary=None, **kw):
    return load(run_files(tmp_path, binary or SCHED, c, tag, **kw))


def same_base(a, b, upto=None):
    n = len(a["t"]) if upto is None else upto
    for k in BASE_COLS:
        assert np.array_equal(a[k][:n], b[k][:n]), k


# ------------------------------------------------------------------ 1. no schedule key: byte-identical to patched-minisim
CASES = {
    "std_fee": cfg("A", std(0.0015, 0.005, 0.04)),
    "std_fee_boost": cfg("A", std(0.0015, 0.005, 0.04, 0.05, 2.0)),
    "flat": cfg("A", flat(0.003)),
    "flat_boost": cfg("A", flat(0.003, 0.08), lpf=0.45),
    "cp": cfg("cp", flat(0.003)),
    "cp_boost": cfg("cp", flat(0.001, 0.1), lpf=0.5, step=1e9),
    "A9_flat_cap": cfg("A", flat(0.01), lpf=0.5, step=1e9),
}


@pytest.mark.parametrize("name", sorted(CASES))
@pytest.mark.parametrize("skip", [1, 7])
def test_1_no_schedule_byte_identical(tmp_path, name, skip):
    a = run_files(tmp_path, PATCHED, CASES[name], "patched", skip)
    b = run_files(tmp_path, SCHED, CASES[name], "sched", skip)
    ba, bb = open(a, "rb").read(), open(b, "rb").read()
    assert len(ba) > 1000
    assert ba == bb


# ------------------------------------------------------------------ 2. schedule repeating the base parameters = no schedule
def repeat_entries(c, times, kinds):
    ents = []
    for tt in times:
        e = {"t": int(tt)}
        if "fee" in kinds:
            e["fee"] = copy.deepcopy(c["fee"])
        if "lpf" in kinds:
            e["lp_profit_fraction"] = c["lp_profit_fraction"]
        if "step" in kinds:
            e["adjustment_step"] = c["adjustment_step"]
        if "boost" in kinds:
            e["boost_rate"] = c["fee"]["boost_rate"]
        ents.append(e)
    return ents


@pytest.mark.parametrize("name", ["std_fee", "std_fee_boost", "flat_boost", "cp_boost", "A9_flat_cap"])
@pytest.mark.parametrize("kinds", [("fee", "lpf", "step", "boost"), ("boost",), ("lpf",), ("fee",)])
def test_2_repeated_parameters_identical(tmp_path, name, kinds):
    c = CASES[name]
    times = T_GRID[[0, 1, 700, 701, 2500, 4000, 7777, 8000]]          # includes the first row and the last row; neighbours
    cs = copy.deepcopy(c)
    cs["schedule"] = repeat_entries(c, times, kinds)
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "rep")
    same_base(a, b)
    assert a["n_moves"][-1] > 0 and a["n_trades"][-1] > 0          # the run does something


def test_2_entry_before_first_row_and_unsorted_input_rejected(tmp_path):
    c = cfg("A", flat(0.003, 0.05))
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": int(T_GRID[0]) - 1000, "fee": flat(0.003, 0.05), "lp_profit_fraction": 0.3}]
    same_base(run(tmp_path, c, "a"), run(tmp_path, cs, "b"))
    bad = copy.deepcopy(c)
    bad["schedule"] = [{"t": int(T_GRID[10])}, {"t": int(T_GRID[5])}]
    with pytest.raises(RuntimeError):
        run(tmp_path, bad, "bad")


# ------------------------------------------------------------------ 3. prefix property
SW = 4003                                   # switch index; T is a grid time
T_SW = int(T_GRID[SW])


@pytest.mark.parametrize("what", ["fee", "lpf", "step", "boost", "all"])
def test_3_prefix_equals_unscheduled(tmp_path, what):
    c = cfg("A", flat(0.002, 0.04), lpf=0.3)
    e = {"t": T_SW}
    if what in ("fee", "all"):
        e["fee"] = flat(0.02, 0.04)
    if what in ("lpf", "all"):
        e["lp_profit_fraction"] = 0.9
    if what in ("step", "all"):
        e["adjustment_step"] = 0.0005
    if what in ("boost", "all"):
        e["boost_rate"] = 0.9
    cs = copy.deepcopy(c)
    cs["schedule"] = [e]
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "sw")
    last_before = int(np.searchsorted(a["t"], T_SW, side="left"))    # rows 0..last_before-1 have t < T
    assert last_before == SW
    same_base(a, b, upto=last_before)
    # the row at T and later is not the unscheduled one (the switch has an effect on the state)
    assert not np.array_equal(a["xcp_profit"][SW:], b["xcp_profit"][SW:]) or not np.array_equal(a["x0"][SW:], b["x0"][SW:])


def test_3_prefix_with_switch_between_grid_times(tmp_path):
    """T not on the 12 s grid: applied at the first row with t >= T."""
    c = cfg("A", flat(0.002))
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW - 5, "fee": flat(0.02)}]
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "sw")
    same_base(a, b, upto=SW)                                        # rows with t < T-5 are rows 0..SW-1 (t_{SW-1} = T-12)
    assert eq19(b["fee_now"][:SW], np.longdouble(0.002))
    # the new fee is in force already at the row of T_SW (t >= T-5 first holds there)
    assert eq19(b["fee_now"][SW], np.longdouble(0.02))


# ------------------------------------------------------------------ 4. new parameters are the ones acting
def trade_fees_cp(a, mid_std=None):
    """Per-row fee actually charged, constant-product pool, boost 0: from consecutive rows (state before = previous row).
    Rows are selected where n_trades increased by one.  The balances are not changed by a re-peg, so re-pegs in the same step do not matter.
    On curve the AMM sells dy_gross = y - k/x' of the coin it gives; it sells (1-f) dy_gross.  Returns (row index, f, tol)."""
    out = []
    n = len(a["t"])
    for i in range(1, n):
        if a["n_trades"][i] - a["n_trades"][i - 1] != 1:
            continue
        x0p, x1p, x0, x1 = a["x0"][i - 1], a["x1"][i - 1], a["x0"][i], a["x1"][i]
        k = x0p * x1p
        if x0 > x0p:       # AMM bought coin 0, sold coin 1
            gross = x1p - k / x0
            net = x1p - x1
            scale = x1p
        else:
            gross = x0p - k / x1
            net = x0p - x0
            scale = x0p
        if gross <= 0:
            continue
        f = 1 - net / gross
        # f = 1 - net/gross; net and gross are differences of printed balances (each carries 5e-19 relative error, 8 such values
        # enter, k = x0 x1 included): absolute error of net, gross <= 8 * 5e-19 * scale, so |df| <= 4e-18 (scale/gross + 1)
        tol = 4e-18 * (scale / gross + 1)
        out.append((i, f, float(tol)))
    return out


def test_4a_fee_replaced_flat_to_flat(tmp_path):
    c = cfg("cp", flat(0.003), lpf=0.3)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW, "fee": flat(0.0125)}]
    b = run(tmp_path, cs, "sw")
    tr = trade_fees_cp(b)
    before = [(i, f, tol) for i, f, tol in tr if i < SW]
    after = [(i, f, tol) for i, f, tol in tr if i >= SW]
    assert len(before) > 100 and len(after) > 100
    assert after[0][0] == SW + int(np.argmax(np.diff(b["n_trades"])[SW - 1:] > 0))   # the first row >= SW with a trade is the first checked one
    for i, f, tol in before:
        assert abs(f - np.longdouble(0.003)) <= tol, (i, f)
    for i, f, tol in after:
        assert abs(f - np.longdouble(0.0125)) <= tol, (i, f)


def std_fee_value(mid, out, gam, x0, x1, s):
    xp0, xp1 = x0, x1 * s
    S = xp0 + xp1
    K = (2 * xp0 / S) * (2 * xp1 / S)
    if gam > 0:
        K = gam * K / (gam * K + 1 - K)
    return mid * K + out * (1 - K)


@pytest.mark.parametrize("direction", ["flat_to_std", "std_to_flat"])
def test_4a_fee_replaced_std_flat(tmp_path, direction):
    S = (0.001, 0.02, 0.5)
    c = cfg("cp", flat(0.004) if direction == "flat_to_std" else std(*S), lpf=0.3)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW, "fee": std(*S) if direction == "flat_to_std" else flat(0.004)}]
    b = run(tmp_path, cs, "sw")
    n = len(b["t"])
    tr = trade_fees_cp(b)
    n_std = 0
    ld = np.longdouble
    for i, f, tol in tr:
        # the fee is evaluated at the post-trade balances before the fee shaves the output: reconstruct them from the row
        # (gross output on curve = k/x0'-form); for std fee compare with the formula at the gross post-trade state.
        use_std = (i >= SW) == (direction == "flat_to_std")
        if not use_std:
            assert abs(f - ld(0.004)) <= tol, (i, f)
        else:
            x0p, x1p, x0, x1 = b["x0"][i - 1], b["x1"][i - 1], b["x0"][i], b["x1"][i]
            k = x0p * x1p
            if x0 > x0p:
                x0g, x1g = x0, k / x0
            else:
                x1g, x0g = x1, k / x1
            want = std_fee_value(ld(S[0]), ld(S[1]), ld(S[2]), x0g, x1g, b["s"][i - 1])   # s before this step's re-peg
            # the formula inputs (balances, s) carry the same printing errors; the std fee has |dfee/dK| <= out-mid = 0.019 and
            # K has relative sensitivity <= 4 to a relative balance error, so 0.019 * 4 * 5e-19 * 4 on top of the trade tolerance
            assert abs(f - want) <= tol + 2e-18, (i, f, want)
            n_std += 1
            assert abs(want - ld(0.004)) > 1e-6, i                         # the std fee is not accidentally the flat one
    assert n_std > 100


def kept_move_margin(a, i, lpf):
    """xcp_real - (xcp_profit*lpf + 1 - lpf) at row i, long double.  A kept re-peg must leave it > 0."""
    return a["xcp_real"][i] - (a["xcp_profit"][i] * np.longdouble(lpf) + (1 - np.longdouble(lpf)))


def moved_rows(a):
    return [i for i in range(1, len(a["t"])) if a["n_moves"][i] > a["n_moves"][i - 1]]


def carried_margin(a, i, first, second):
    """Margin above the contract's floor after a switch at row SW: the floor rises by the fraction in force at each profit
    increment, so floor(i) = 1 + first*(xcp_profit[SW-1] - 1) + second*(xcp_profit[i] - xcp_profit[SW-1]) for i >= SW."""
    f, g = np.longdouble(first), np.longdouble(second)
    return a["xcp_real"][i] - (1 + f * (a["xcp_profit"][SW - 1] - 1) + g * (a["xcp_profit"][i] - a["xcp_profit"][SW - 1]))


@pytest.mark.parametrize("lo,hi", [(0.1, 0.4), (0.4, 0.1)])
def test_4b_lpf_rule_after_switch(tmp_path, lo, hi):
    first, second = (lo, hi)
    c = cfg("A", flat(0.003), lpf=first)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW, "lp_profit_fraction": second}]
    b = run(tmp_path, cs, "sw")
    mv = moved_rows(b)
    pre = [i for i in mv if i < SW]
    post = [i for i in mv if i >= SW]
    assert len(pre) > 20 and len(post) > 20
    # before the switch every kept re-peg satisfies the rule with the first fraction (strict, as `<=` reverts)
    for i in pre:
        assert kept_move_margin(b, i, first) > 0, i
    # after it, the floor is carried: profit earned before the switch stays reserved at the first fraction
    for i in post:
        assert carried_margin(b, i, first, second) > -1e-15, i
    # and the data discriminate against applying one fraction to the whole profit history
    if second > first:
        assert any(kept_move_margin(b, i, second) <= 0 for i in post)      # current fraction on all profit: would have reverted
    else:
        assert any(kept_move_margin(b, i, first) <= 0 for i in post)       # old fraction on all profit: would have reverted
        assert min(carried_margin(b, i, first, second) for i in post) < min(kept_move_margin(b, i, second) for i in post)
    assert eq19(b["lpf_now"][:SW], np.longdouble(first)) and eq19(b["lpf_now"][SW:], np.longdouble(second))


def test_4b_lpf_one_spends_only_headroom_held_at_switch(tmp_path):
    """lp_profit_fraction = 1 after the switch: all later profit is reserved, so re-pegs can spend only the headroom the pool
    held at the switch, plus whatever a re-peg itself adds to value at the scale (no donation here).  The margin above the
    carried floor never goes below zero, and the scale travels less than half as far as in the unscheduled run."""
    c = cfg("A", flat(0.003), lpf=0.3)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW, "lp_profit_fraction": 1.0}]
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "sw")
    m = np.array([carried_margin(b, i, 0.3, 1.0) for i in range(SW - 1, len(b["t"]))])
    assert m[0] > 0 and np.all(m > -1e-15)
    assert b["n_moves"][-1] - b["n_moves"][SW - 1] > 50      # headroom held at the switch is still spendable: re-pegs go on
    assert np.sum(np.abs(np.diff(np.log(b["s"][SW - 1:])))) < 0.5 * np.sum(np.abs(np.diff(np.log(a["s"][SW - 1:]))))


def test_4b_step_cap_after_switch(tmp_path):
    """adjustment_step cap.  tweak_price_2 sets s_new = s + step' (p_oracle - s)/norm with norm = |p_oracle/s - 1| (the coin-0 term of the
    norm is 0) and step' = min(step, norm/5), so |s_new/s - 1| = step' <= step and |ln(s_new/s)| <= -ln(1 - step) (the larger of the down move
    ln(1-step) and the up move ln(1+step)).  With the cap lowered to 1e-4 at T every move after T obeys it, while before T the old cap 6e-3 was used."""
    c = cfg("A", flat(0.003), lpf=0.1, step=0.006)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW, "adjustment_step": 1e-4}]
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "sw")
    def max_move(x, lo, hi):
        mv = [i for i in moved_rows(x) if lo <= i < hi]
        d = [abs(float(np.log(x["s"][i] / x["s"][i - 1]))) for i in mv if x["n_moves"][i] - x["n_moves"][i - 1] == 1]
        return max(d), len(d)
    m_before, nb = max_move(b, 0, SW)
    m_after, na = max_move(b, SW, len(b["t"]))
    assert na > 10 and nb > 10
    assert m_after <= -np.log1p(-np.longdouble(1e-4)) + 3e-18   # cap in force after the switch (3e-18: two printed values of s, 5e-19 relative each)
    assert m_before > 2e-3                                    # the old cap (6e-3) was allowed to act before
    assert eq19(b["step_now"][SW:], np.longdouble(1e-4)) and eq19(b["step_now"][:SW], np.longdouble(0.006))


def idle_steps(a):
    """Rows (>=1) with no trade and no re-peg: the balances change only by the donation growth."""
    return np.array([i for i in range(1, len(a["t"])) if a["n_trades"][i] == a["n_trades"][i - 1]])


def test_4c_boost_rate_switch_exact_growth(tmp_path):
    r1, r2, r3 = 0.02, 0.75, 0.0
    c = cfg("A", flat(0.003, 0.4), lpf=0.3)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": int(T_GRID[2000]), "boost_rate": r1}, {"t": int(T_GRID[4000]), "boost_rate": r2},
                      {"t": int(T_GRID[6000]), "boost_rate": r3}]
    b = run(tmp_path, cs, "sw")
    ld = np.longdouble
    idle = idle_steps(b)
    seg = [(1, 2000, 0.4), (2000, 4000, r1), (4000, 6000, r2), (6000, len(b["t"]), r3)]
    for lo, hi, ann in seg:
        rate = ld(float(ann) / YEAR)                                        # double division, as the C++ does
        sel = idle[(idle >= lo) & (idle < hi)]
        assert len(sel) > 200
        g0 = b["x0"][sel] / b["x0"][sel - 1]
        g1 = b["x1"][sel] / b["x1"][sel - 1]
        want = 1 + ld(DT) * rate
        # two printed balances (5e-19 each), one long-double multiplication and the division (1.1e-19 each)
        tol = 2 * PRINT + 2 * LD_EPS
        assert np.max(np.abs(g0 - want)) <= tol, (lo, ann)
        assert np.max(np.abs(g1 - want)) <= tol, (lo, ann)
        if ann == 0:
            assert np.all(g0 == 1)
    # the std fee model: boost_mul scales the rate by 1 + (fee - mid)/(out - mid)(mul - 1), checked with the reported fee
    S = (0.001, 0.02, 0.5, 0.3, 3.0)
    cs2 = cfg("A", std(S[0], S[1], S[2], 0.1, S[4]), lpf=0.3, schedule=[{"t": T_SW, "boost_rate": 0.6}])
    b2 = run(tmp_path, cs2, "sw2")
    idle = idle_steps(b2)
    sel = idle[idle >= SW]
    rate = ld(0.6 / YEAR)
    local = rate * (1 + (b2["fee_now"][sel] - ld(S[0])) / (ld(S[1]) - ld(S[0])) * (ld(S[4]) - 1))
    want = 1 + ld(DT) * local
    g0 = b2["x0"][sel] / b2["x0"][sel - 1]
    # same state-based fee for the rate and the report (balances scale together so the std-fee reduction factor is unchanged);
    # the two evaluations differ only by the rounding of the balances: bound 1e-15 relative on the fee and so on the growth
    assert np.max(np.abs(g0 - want)) <= 2 * PRINT + 2 * LD_EPS + 4 * PRINT * float(np.max(np.abs(want - 1)))
    assert np.max(np.abs(b2["boost_annual_now"][sel] - local * YEAR)) <= 1e-14        # fee_now enters twice: same rounding as above


def test_4c_boost_alone_keeps_fee_model(tmp_path):
    c = cfg("A", std(0.001, 0.02, 0.5, 0.2), lpf=0.3)
    cs = copy.deepcopy(c)
    cs["schedule"] = [{"t": T_SW, "boost_rate": 0.7}]
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "sw")
    # fee_now equals the fee model of the base config at the same balances: reconstruct from b's balances with the same formula
    ld = np.longdouble
    i = np.arange(SW + 10, len(b["t"]), 37)
    want = np.array([std_fee_value(ld(0.001), ld(0.02), ld(0.5), b["x0"][j], b["x1"][j], b["s"][j]) for j in i])
    assert np.max(np.abs(b["fee_now"][i] - want)) <= 1e-17
    assert b["boost_annual_now"][SW] > ld(0.7) * (1 - 1e-12)


# ------------------------------------------------------------------ 5. donation schedule
def test_5_daily_donation_schedule_sum(tmp_path):
    n = 24000                                                                   # 80 h: spans several 'days'
    t, p = make_path(n, seed=11)
    day = 8 * 3600                                                              # a short 'day' to get 10 entries
    rng = np.random.default_rng(5)
    t_start = int(t[0])
    n_days = (int(t[-1]) - t_start) // day + 1
    rates = np.round(rng.uniform(0.0, 0.9, n_days), 6)
    rates[3] = 0.0                                                              # a day without donations
    sched = [{"t": t_start + k * day, "boost_rate": float(rates[k])} for k in range(n_days)]
    c = cfg("A", flat(0.003, 0.0), lpf=0.3, schedule=sched)
    b = run(tmp_path, c, "daily", t=t, p=p)
    ld = np.longdouble
    # expected, computed independently: step i >= 1 uses the rate of the entry in force at t_i and dt = t_i - t_{i-1}
    k = np.minimum((t - t_start) // day, n_days - 1)
    per_step = np.array([ld(float(rates[kk]) / YEAR) for kk in k[1:]], dtype=np.longdouble)
    dts = np.diff(t).astype(np.longdouble)
    prod_form = np.sum(np.log(1 + dts * per_step))      # the same operations as the C++: _boost = 1 + dt*rate (rounded), logl
    lin_form = np.sum(dts * per_step)                    # sum of rate * dt
    exact_form = np.sum(np.log1p(dts * per_step))        # exact ln(1 + dt*rate)
    got = b["ln_boost"][-1]
    N = n
    # error of the running sum: <= N roundings of ulp/2 of the running value; plus the log1p roundings (<= N terms of 1 ulp each)
    bound = 2 * N * LD_EPS * float(prod_form) + PRINT * float(prod_form)
    assert abs(got - prod_form) <= bound
    # relative to the exact ln(1+x): 1 + x is rounded to the long-double grid at each step (half ulp 2^-64 each, N steps)
    assert abs(got - exact_form) <= N * 2.0 ** -64 + bound
    # the linear form rate*dt differs from it by the second-order term sum (dt r)^2/2 (+ O(r^3)) and the same rounding
    second = np.sum((dts * per_step) ** 2) / 2
    assert abs((lin_form - got) - second) <= bound + N * 2.0 ** -64 + float(np.sum((dts * per_step) ** 3))
    assert float(second) > 20 * (bound + N * 2.0 ** -64)                        # the forms are distinguishable at this precision
    # per day: ln_boost increments per day equal the rate times the day's steps, row by row
    for kk in range(n_days):
        sel = np.where(k == kk)[0]
        sel = sel[sel >= 1]
        if len(sel) == 0:
            continue
        inc = b["ln_boost"][sel[-1]] - b["ln_boost"][sel[0] - 1]
        want = np.sum(np.log(1 + dts[sel - 1] * ld(float(rates[kk]) / YEAR)))
        # the running sum (magnitude cum) is rounded at every addition (<= half ulp = LD_EPS/2 * cum each); two printed values
        cum = float(b["ln_boost"][sel[-1]])
        assert abs(inc - want) <= len(sel) * LD_EPS * cum + 2 * PRINT * cum
        if rates[kk] == 0:
            assert inc == 0


# ------------------------------------------------------------------ 2b. state carries across a switch (not_adjusted flag, oracle, balances)
@pytest.mark.parametrize("extra", [1e-5, 3e-5])
def test_2_dense_repeat_entries_carry_not_adjusted_flag(tmp_path, extra):
    """An entry at every 4th row repeating the base parameters must not change anything.  With allowed_extra_profit = `extra`
    the `not_adjusted` flag decides whether a re-peg is allowed (the flag stays set between attempts while profit is below the
    allowed_extra_profit margin), so a switch that cleared it would change the path."""
    c = cfg("A", flat(0.003, 0.05), lpf=0.3)
    c["allowed_extra_profit"] = extra
    cs = copy.deepcopy(c)
    cs["schedule"] = repeat_entries(c, T_GRID[1::4], ("fee", "lpf", "step", "boost"))
    a = run(tmp_path, c, "none")
    b = run(tmp_path, cs, "dense")
    same_base(a, b)
    assert a["n_moves"][-1] > 100
