"""Figures of the top-level README, drawn from tables under runs/tables (all stored in the repository or rebuilt by reproduce.sh).
   ./sim/py docs/make_figures.py"""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as mdates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = f"{ROOT}/runs/tables"; OUT = f"{ROOT}/docs"
BLUE, ORANGE, AQUA, YELLOW, GREY, INK, MUTED = "#257de0", "#f47230", "#00b894", "#f2a600", "#9c9c9c", "#222222", "#555555"
POOLS = [("wbtc_v21", "WBTC legacy"), ("cbbtc_v21", "cbBTC legacy"), ("tbtc_v21", "tBTC legacy"),
         ("wbtc_v3", "WBTC May 2026"), ("cbbtc_v3", "cbBTC May 2026"), ("tbtc_v3", "tBTC May 2026")]
SIM = {p: ("A|real|L|dondaily" if p.endswith("v21") else "A|nat|S|dondaily") for p, _ in POOLS}
SIM0 = {p: ("A|real|L|b0" if p.endswith("v21") else "A|nat|S|b0") for p, _ in POOLS}
plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.titlelocation": "left", "axes.edgecolor": "#b0b0b0",
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.labelcolor": MUTED, "legend.frameon": False})


def style(a, dates=True):
    a.grid(color="#e6e6e6", lw=0.6); a.set_axisbelow(True)
    for s in ["top", "right"]:
        a.spines[s].set_visible(False)
    if dates:
        a.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=6)); a.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))


ser = pd.read_parquet(f"{T}/terms_daily_series.parquet")
ser = ser[(ser.kind == "sched") & (ser.driver == "wrapper")].copy()
ser["date"] = pd.to_datetime(ser.t, unit="s")


def S(pool, src):
    return ser[(ser.pool == pool) & (ser.src == src)].sort_values("t")


# 1. anatomy of the LP result on chain (hero)
def anatomy(pool, title, fn):
    g = S(pool, "chain"); x = g.date
    fig, (a0, a1) = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True, gridspec_kw=dict(height_ratios=[1, 2.6], hspace=0.08))
    a0.plot(x, 100 * (np.exp(g.x) - 1), color=INK, lw=1.6); a0.set_ylabel("WBTC price in crvUSD,\n% change since pool launch"); style(a0)
    a0.set_title(title, fontsize=12)
    F, D, R, O, H = [100 * g[k].values for k in ["F", "D", "R", "Open", "H"]]
    a1.fill_between(x, 0, F, color=BLUE, lw=0, label="fees earned")
    a1.fill_between(x, F, F + D, color=AQUA, lw=0, label="donations")
    a1.fill_between(x, 0, -R, color=ORANGE, lw=0, label="re-peg loss")
    a1.fill_between(x, -R, -R - O, color=YELLOW, lw=0, label="open loss")
    a1.fill_between(x, -R - O, -R - O - H, color="#c9c9c9", lw=0, label="cost of the net price move against the 50/50 hold")
    a1.plot(x, 100 * g.M4, color=INK, lw=2.2, label="LP against 50/50 hold = gains above zero minus losses below")
    a1.plot(x, 100 * g.M1, color="white", lw=2.6); a1.plot(x, 100 * g.M1, color=INK, lw=1.2, ls=(0, (4, 2)), label="net virtual price = fees + donations − re-peg loss")
    a1.axhline(0, color="#808080", lw=0.8); a1.set_ylabel("points (100 × log growth per LP share)"); style(a1)
    a1.legend(loc="lower left", ncol=2, fontsize=8.5)
    fig.savefig(f"{OUT}/{fn}", dpi=140, bbox_inches="tight"); plt.close(fig)


anatomy("wbtc_v21", "Where the LP's result came from: legacy WBTC/crvUSD pool on chain, 24 Sep 2025 to 5 Dec 2026", "anatomy_legacy_wbtc_chain.png")
anatomy("wbtc_v3", "Where the LP's result came from: May 2026 WBTC pool on chain", "anatomy_may26_wbtc_chain.png")

# 2. four terms, chain against simulator
TERMS = [("F", "Fees earned"), ("R", "Re-peg loss"), ("M1", "Net virtual price"), ("Open", "Open loss")]
for pool, fn in [("wbtc_v21", "terms_legacy_wbtc.png"), ("wbtc_v3", "terms_may26_wbtc.png")]:
    fig, ax = plt.subplots(1, 4, figsize=(13, 3.4), sharex=True)
    for a, (k, title) in zip(ax, TERMS):
        for src, c, lab, lw in [(SIM0[pool], AQUA, "simulator, no donations", 1.6), (SIM[pool], ORANGE, "simulator, with donations", 1.6), ("chain", BLUE, "on chain", 2)]:
            g = S(pool, src); a.plot(g.date, 100 * g[k], color=c, lw=lw, label=lab)
        a.set_title(title); style(a)
    for a in ax:
        a.set_ylabel("points")
    h, l = ax[0].get_legend_handles_labels(); fig.legend(h[::-1], l[::-1], loc="lower center", ncol=3)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(f"{OUT}/{fn}", dpi=140); plt.close(fig)

# 3. which measures are stable across paths with the same volatility
te = pd.read_parquet(f"{T}/sim_sched_terminal.parquet"); te = te[te.source != "btc_usd_12s"].copy()   # each pool on its own wrapper/crvUSD series
te["pool"] = te.unit.str.replace("sched__", ""); te["Open"] = te.lnM1 - te.lnM3
ch = pd.read_csv(f"{T}/terms_terminal.csv"); ch = ch[(ch.kind == "sched") & (ch.driver == "wrapper") & (ch.src == "chain")].set_index("pool")
MEAS = [("lnM2", "F", "Fees earned"), ("lnM1", "M1", "Net virtual price"), ("Open", "Open", "Open loss"), ("lnM3", "M3", "Marked gain")]
fig, ax = plt.subplots(1, 4, figsize=(13, 3.8), sharey=True)
rng = np.random.default_rng(0)
for a, (k, kc, title) in zip(ax, MEAS):
    for i, (pool, name) in enumerate(POOLS):
        g = te[(te.pool == pool) & (te.cid == SIM[pool])]
        v = 100 * g[g.arm == "P1"][k].values
        a.scatter(v, i + rng.uniform(-0.22, 0.22, len(v)), s=9, color=GREY, alpha=0.6, lw=0, label="simulator, 64 paths with the same |returns|, random signs" if i == 0 else None)
        a.scatter(100 * g[g.arm == "P0"][k].values, [i], s=70, color=ORANGE, edgecolor="white", lw=1.5, zorder=3, label="simulator, actual path" if i == 0 else None)
        a.scatter([100 * ch.loc[pool, kc]], [i], s=70, marker="D", color=BLUE, edgecolor="white", lw=1.5, zorder=4, label="on chain" if i == 0 else None)
    a.set_title(title); style(a, dates=False); a.set_xlabel("points")
ax[0].set_yticks(range(6)); ax[0].set_yticklabels([n for _, n in POOLS]); ax[0].invert_yaxis(); ax[0].tick_params(axis="y", colors=INK)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=3)
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(f"{OUT}/measure_stability_across_paths.png", dpi=140); plt.close(fig)

# 4. the shuffle test: two nulls, opposite answers
nu = pd.read_csv(f"{T}/null_arms_life_by_seed.csv"); nu = nu[(nu.unit == "life__wbtc_v21") & (nu.source == "wbtc_crvusd_12s")]
fig, ax = plt.subplots(1, 2, figsize=(11, 3.6))
for a, cid, title in [(ax[0], "cp|real|L|b0", "Constant product, no donations: the test behaves"), (ax[1], "A|real|L|b0", "Legacy WBTC parameters (A = 9), no donations: the two tests disagree")]:
    g = nu[nu.cid == cid]; p1 = 100 * g[g.arm == "P1"].lnM3; p2 = 100 * g[g.arm == "P2"].lnM3; p0 = 100 * g[g.arm == "P0"].lnM3.iloc[0]
    lo, hi = min(p1.min(), p2.min(), p0), max(p1.max(), p2.max(), p0); bins = np.linspace(lo - 0.02 * (hi - lo), hi + 0.02 * (hi - lo), 36)
    a.hist(p1, bins=bins, color=AQUA, alpha=0.75, label=f"random signs (mean {p1.mean():+.2f})"); a.hist(p2, bins=bins, color=YELLOW, alpha=0.75, label=f"plain shuffle (mean {p2.mean():+.2f})")
    a.axvline(p0, color=INK, lw=2, label=f"actual path ({p0:+.2f})"); a.set_title(title); a.set_xlabel("marked gain, points"); style(a, dates=False); a.legend(fontsize=8.5)
ax[0].set_ylabel("paths (of 64)")
fig.tight_layout(); fig.savefig(f"{OUT}/shuffle_test_two_nulls.png", dpi=140); plt.close(fig)

# 5. open loss is a function of distance from the scale
fig, a = plt.subplots(figsize=(6.4, 4))
for ver, c, lab in [("v21", BLUE, "legacy pools, A = 9"), ("v3", ORANGE, "May 2026 pools, A = 5")]:
    g = ser[ser.pool.str.endswith(ver)]
    a.scatter(100 * g.z, 100 * g.Open, s=5, color=c, alpha=0.5, lw=0, label=lab)
a.set_xlabel("distance of market price from price scale, points (ln P/scale × 100)"); a.set_ylabel("open loss, points"); style(a, dates=False)
a.set_title("Open loss against distance from the scale\n(one dot per pool, day and run: chain and every simulator variant)"); a.legend(markerscale=3)
fig.tight_layout(); fig.savefig(f"{OUT}/open_loss_vs_distance.png", dpi=140); plt.close(fig)

# 6. the November fall
fig, ax = plt.subplots(2, 4, figsize=(13, 5), sharex=True, sharey="row")
sel = [("wbtc_v21", "WBTC legacy"), ("tbtc_v21", "tBTC legacy"), ("wbtc_v3", "WBTC May 2026"), ("cbbtc_v3", "cbBTC May 2026")]
for j, (pool, name) in enumerate(sel):
    for src, c, lab in [(SIM[pool], ORANGE, "simulator"), ("chain", BLUE, "on chain")]:
        g = S(pool, src); g = g[g.date >= "2026-10-15"]
        ax[0, j].plot(g.date, 100 * g.z, color=c, lw=1.8, label=lab); ax[1, j].plot(g.date, 100 * g.Open, color=c, lw=1.8)
    ax[0, j].axhline(0, color="#808080", lw=0.8); ax[0, j].set_title(name)
    for a in ax[:, j]:
        style(a); a.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[1, 15])); a.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax[0, 0].set_ylabel("market price minus scale, points"); ax[1, 0].set_ylabel("open loss, points"); ax[0, 0].legend()
fig.tight_layout(); fig.savefig(f"{OUT}/november_fall_distance_and_open_loss.png", dpi=140); plt.close(fig)

# 7. LP against HODL and against rebalancing rules (on chain)
om = pd.read_csv(f"{T}/onchain_measures.csv"); om = om[(om.window == "life") & (om.driver == "wrapper")].set_index("pool")
rows = [("lnM4", "50/50 hold, never rebalanced"), ("lnM5_per30d", "rebalance monthly"), ("lnM5_per1w", "weekly"), ("lnM5_per1d", "daily"), ("lnM5_per4h", "every 4 h"), ("lnM5_per1h", "hourly"),
        ("lnM5_band10", "when 10 points off"), ("lnM5_band5", "5 points off"), ("lnM5_band2", "2 points off"), ("lnM5_band1", "1 point off"), ("lnM5_band0.5", "0.5 points off")]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for a, ver, title in [(ax[0], "v21", "Legacy pools (14 months, BTC −60%)"), (ax[1], "v3", "May 2026 pools (6 months)")]:
    for (pool, name), c, m in zip([p for p in POOLS if p[0].endswith(ver)], [BLUE, ORANGE, AQUA], ["o", "s", "D"]):
        a.scatter([100 * om.loc[pool, k] for k, _ in rows], range(len(rows)), s=46, color=c, marker=m, edgecolor="white", lw=1, label=name.split()[0], zorder=3)
    a.axvline(0, color="#808080", lw=0.8); a.set_title(title); a.set_xlabel("LP on chain minus benchmark, points (5 bp per rebalance)"); style(a, dates=False); a.legend(loc="lower left")
ax[0].set_yticks(range(len(rows))); ax[0].set_yticklabels([l for _, l in rows]); ax[0].invert_yaxis(); ax[0].tick_params(axis="y", colors=INK)
fig.tight_layout(); fig.savefig(f"{OUT}/lp_against_benchmarks_chain.png", dpi=140); plt.close(fig)
print("figures written to", OUT)
