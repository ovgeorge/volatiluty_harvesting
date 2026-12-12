import pandas as pd, numpy as np
from common import *
t = pd.read_parquet(os.path.join(HERE, "out/t1/terminal.parquet"))
t["vol"] = t.source.str.extract(r"rw_v(\d+)_")[0].astype(int)
t["curve"] = t.curve_name
t["cc"] = t.curve_name
t.to_csv  # noqa
t[["source","vol","cid","curve_name","A","fee_bp","lpf","boost","lnM1_u","lnM2_u","lnM3_u","lnM4_u","ref_kappa_window_u","ref_kappa_daily_u","ref_c_kappa_window_u","c_bar","mean_abs_dev","turnover","n_trades","n_moves","abs_move","vr_hold","rv8_total","x_net_total","max_trade_notional","donation_log"]].to_parquet(os.path.join(RES, "t1_terminal_all_seeds.parquet"), index=False)
q = lambda s: s.quantile([.05, .5, .95])
# (a) CP: M3 vs kappa RV/8
cp = t[(t.curve_name == "cp") & (t.boost == 0) & (t.lpf == 0.45)]
g = cp.groupby(["vol", "fee_bp"]).agg(M3_mean=("lnM3_u", "mean"), M3_se=("lnM3_u", lambda s: s.std() / np.sqrt(len(s))),
    M3_p05=("lnM3_u", lambda s: s.quantile(.05)), M3_p95=("lnM3_u", lambda s: s.quantile(.95)), M3_max=("lnM3_u", "max"),
    kappa_window=("ref_kappa_window_u", "mean"), kappa_daily=("ref_kappa_daily_u", "mean"), M1_mean=("lnM1_u", "mean"))
g["M3_minus_kappa_win"] = g.M3_mean - g.kappa_window; g["M3_minus_kappa_daily"] = g.M3_mean - g.kappa_daily
g["M3_over_kappa_win"] = g.M3_mean / g.kappa_window
g.to_csv(os.path.join(RES, "t1_cp_m3_vs_kappa.csv")); print(g.round(4).to_string())
# (b) ceiling distribution for every configuration (no donations)
nd = t[t.boost == 0]
def stats(s):
    return pd.Series({"mean": s.mean(), "se": s.std() / np.sqrt(len(s)), "p05": s.quantile(.05), "p50": s.median(), "p95": s.quantile(.95), "max": s.max(), "frac_gt1": (s > 1).mean()})
rows = []
for (v, cn, f, lpf), gg in nd.groupby(["vol", "curve_name", "fee_bp", "lpf"]):
    for m in ("lnM3_u", "lnM1_u"):
        rows.append(pd.concat([pd.Series({"vol": v, "curve": cn, "fee_bp": f, "lpf": lpf, "measure": m[2:4]}), stats(gg[m])]))
ceil = pd.DataFrame(rows); ceil.to_csv(os.path.join(RES, "t1_ceiling_by_config.csv"), index=False)
print(ceil[(ceil.measure == "M3") & (ceil.lpf == 0.45)].pivot_table(index=["vol", "fee_bp"], columns="curve", values="mean").round(3).to_string())
print("M3 by configuration, sorted by mean (units of RV/8; no cutoff applied):"); m3 = ceil[ceil.measure == "M3"]; print(m3.sort_values("mean", ascending=False)[["vol","curve","fee_bp","lpf","mean","se","max","frac_gt1"]].round(3).to_string())
print("M1 by configuration, sorted by mean:"); m1 = ceil[ceil.measure == "M1"]; print(m1.sort_values("mean", ascending=False)[["vol","curve","fee_bp","lpf","mean","se","max","frac_gt1"]].round(3).to_string())
# stableswap: M1 minus M3 gap (locked-in vs unlocked)
gap = nd[nd.lpf == 0.45].assign(gap=lambda x: x.lnM1_u - x.lnM3_u).groupby(["vol", "curve_name", "fee_bp"]).agg(M1=("lnM1_u", "mean"), M3=("lnM3_u", "mean"), gap=("gap", "mean"), mean_dev=("mean_abs_dev", "mean"), c_bar=("c_bar", "mean"), ref_ck=("ref_c_kappa_window_u", "mean")).round(3)
gap.to_csv(os.path.join(RES, "t1_m1_vs_m3_gap.csv"))
# plots
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True)
for ax, v in zip(axs, (30, 50, 80)):
    s = cp[cp.vol == v]
    gm = s.groupby("fee_bp")
    ax.plot(gm.lnM3_u.mean().index, gm.lnM3_u.mean(), "o-", label="M3 mean (64 paths)")
    ax.fill_between(gm.lnM3_u.mean().index, gm.lnM3_u.quantile(.05), gm.lnM3_u.quantile(.95), alpha=.2, label="5-95% of paths")
    ax.plot(gm.ref_kappa_window_u.mean().index, gm.ref_kappa_window_u.mean(), "s--", label="kappa(window sigma)")
    ax.plot(gm.ref_kappa_daily_u.mean().index, gm.ref_kappa_daily_u.mean(), "^:", label="kappa(daily sigma)")
    ax.axhline(1, color="k", lw=.8); ax.set_xscale("log"); ax.set_title(f"constant product, vol {v}%"); ax.set_xlabel("fee, bp")
axs[0].set_ylabel("ln M / (RV/8)"); axs[0].legend(fontsize=7); save(fig, "t1_cp_m3_vs_kappa")
fig, axs = plt.subplots(2, 5, figsize=(14, 5), sharey="row")
for j, cn in enumerate(["cp", "A2", "A5", "A10", "A20"]):
    for r, m in enumerate(["lnM3_u", "lnM1_u"]):
        ax = axs[r, j]
        for k, v in enumerate((30, 50, 80)):
            s = nd[(nd.curve_name == cn) & (nd.vol == v) & (nd.lpf == 0.45)]
            fb = sorted(s.fee_bp.unique())
            ax.boxplot([s[s.fee_bp == f][m] for f in fb], positions=np.arange(len(fb)) + (k - 1) * 0.25, widths=0.2, showfliers=False,
                       boxprops=dict(color=COL[k]), medianprops=dict(color=COL[k]), whiskerprops=dict(color=COL[k]), capprops=dict(color=COL[k]))
        ax.axhline(1, color="k", lw=.8); ax.set_xticks(range(len(fb))); ax.set_xticklabels([f"{f:g}" for f in fb]); ax.set_title(f"{cn} {m[2:4]}"); ax.set_ylim(-4, 4)
fig.supxlabel("fee, bp   (blue 30%, orange 50%, teal 80% vol; whiskers 1.5 IQR, y clipped at +-4)"); fig.supylabel("ln M / (RV/8)")
save(fig, "t1_ceiling_distributions")
