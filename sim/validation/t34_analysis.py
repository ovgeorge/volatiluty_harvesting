import pandas as pd, numpy as np, glob, re
from common import *
from scipy import stats
SET = {"ou_1h": (1/24, "OU half-life 1 h"), "ou_1d": (1, "OU half-life 1 d"), "ou_7d": (7, "OU half-life 7 d"), "ou_30d": (30, "OU half-life 30 d"),
       "tr_q0.3": (6.6/24, "trend q=0.3 (drift AR(1) half-life 6.6 h)"), "tr_q0.6": (6.6/24, "trend q=0.6"), "tr_q1.0": (6.6/24, "trend q=1.0")}
LS = {"1m": 60, "5m": 300, "1h": 3600, "4h": 14400, "1d": 86400, "7d": 604800, "30d": 2592000}
M = ["lnM3_u", "lnM4_u", "lnM1_u", "lnM5_best_u"]
rows_truth, rows_p1, rows_prof, rows_arm = [], [], [], []
for s, (hl, label) in SET.items():
    fa, ft = f"out/t34_arms_{s}/terminal.parquet", f"out/t34_truth_{s}/terminal.parquet"
    if not (os.path.exists(os.path.join(HERE, fa)) and os.path.exists(os.path.join(HERE, ft))): continue
    A = pd.read_parquet(os.path.join(HERE, fa)); T = pd.read_parquet(os.path.join(HERE, ft))
    A["setting"] = s; T["setting"] = s
    on = pd.concat([A[A.arm == "P0"], T[~T.source.str.contains("off")]]); off = T[T.source.str.contains("off")]
    for cid in sorted(on.cid.unique()):
        o, f = on[on.cid == cid], off[off.cid == cid]
        for m in M + ["vr_hold"]:
            d = o[m].mean() - f[m].mean(); se = np.sqrt(o[m].var() / len(o) + f[m].var() / len(f))
            rows_truth.append(dict(setting=s, cid=cid, measure=m, on_mean=o[m].mean(), off_mean=f[m].mean(), planted=d, se=se, n_on=len(o), n_off=len(f)))
        # arms on 8 realizations
        a = A[A.cid == cid]
        p0 = a[a.arm == "P0"].set_index("source")
        for m in M:
            p1 = a[a.arm == "P1"].groupby("source")[m].mean()
            diff = (p0[m] - p1).dropna()
            rows_p1.append(dict(setting=s, cid=cid, measure=m, P0_minus_P1=diff.mean(), se=diff.std() / np.sqrt(len(diff)), n_real=len(diff),
                                n_pos=int((diff > 0).sum()), P0_mean=p0[m].mean(), P1_mean=p1.mean(), vr_hold_P0=p0.vr_hold.mean()))
            for arm in ("P2", "P3", "P4"):
                g = a[a.arm == arm]
                for L, gg in (g.groupby("L_label") if arm != "P2" else [("", g)]):
                    mm = gg.groupby("source")[m].mean(); d = (mm - p0[m]).dropna()
                    rows_prof.append(dict(setting=s, cid=cid, measure=m, arm=arm, L=L, L_s=LS.get(L, 12), diff_vs_P0=d.mean(), se=d.std() / np.sqrt(len(d))))
            for arm in ("P5",):
                g = a[a.arm == arm].set_index("source")[m]; d = (g - p0[m]).dropna()
                rows_prof.append(dict(setting=s, cid=cid, measure=m, arm="P5", L="", L_s=np.nan, diff_vs_P0=d.mean(), se=d.std() / np.sqrt(len(d))))
Tt, P1, Pr = pd.DataFrame(rows_truth), pd.DataFrame(rows_p1), pd.DataFrame(rows_prof)
Tt.to_csv(os.path.join(RES, "t34_planted_truth.csv"), index=False); P1.to_csv(os.path.join(RES, "t34_p0_minus_p1.csv"), index=False); Pr.to_csv(os.path.join(RES, "t34_block_profiles.csv"), index=False)
pd.set_option("display.width", 220)
j = Tt[Tt.measure == "lnM3_u"].merge(P1[P1.measure == "lnM3_u"], on=["setting", "cid"], suffixes=("_t", "_p"))
print(j[["setting", "cid", "on_mean", "off_mean", "planted", "se_t", "P0_minus_P1", "se_p", "n_pos", "vr_hold_P0"]].round(4).to_string())
print(Tt[(Tt.measure == "vr_hold")][["setting","cid","on_mean","off_mean"]].drop_duplicates("setting").round(3).to_string())
# profiles figure
for cid in sorted(Pr.cid.unique())[:0]: pass
sett = [s for s in SET if s in Pr.setting.unique()]
cids = sorted(Pr.cid.unique())
fig, axs = plt.subplots(len(cids), len(sett), figsize=(2.6 * len(sett), 2.5 * len(cids)), squeeze=False, sharex=True)
for r, cid in enumerate(cids):
    for c, s in enumerate(sett):
        ax = axs[r, c]
        for arm, mk in (("P3", "o-"), ("P4", "s--")):
            g = Pr[(Pr.setting == s) & (Pr.cid == cid) & (Pr.measure == "lnM3_u") & (Pr.arm == arm)].sort_values("L_s")
            ax.errorbar(g.L_s, g.diff_vs_P0, g.se, fmt=mk, ms=3, label=arm)
        ax.axvline(SET[s][0] * 86400, color="k", lw=.8, ls=":"); ax.axhline(0, color="k", lw=.5); ax.set_xscale("log")
        if r == 0: ax.set_title(SET[s][1].split("(")[0], fontsize=7)
        if c == 0: ax.set_ylabel(cid.split("|")[0] + " " + cid.split("|")[1] + "\nM3_arm - M3_P0 (RV/8)", fontsize=7)
axs[0, 0].legend(fontsize=6); fig.supxlabel("block length L, s (dotted: planted half-life)"); save(fig, "t34_block_profiles")
