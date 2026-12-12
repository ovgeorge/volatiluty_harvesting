import pandas as pd, numpy as np
from common import *
from scipy import stats
T = pd.read_parquet(os.path.join(HERE, "out/t5/terminal.parquet"))
M = ["lnM3_u", "lnM4_u", "lnM1_u", "lnM5_best_u", "lnM2_u"]
rows, zs = [], []
for cid, a in T.groupby("cid"):
    p0 = a[a.arm == "P0"].set_index("source")
    for m in M:
        g1 = a[a.arm == "P1"].groupby("source")[m].agg(["mean", "std"]); g2 = a[a.arm == "P2"].groupby("source")[m].agg(["mean", "std"])
        z = (p0[m] - g1["mean"]) / g1["std"]
        d12 = g2["mean"] - g1["mean"]
        rows.append(dict(cid=cid, measure=m, n_real=len(z), z1_mean=z.mean(), z1_sd=z.std(), z1_ks_p=stats.kstest(z, "norm").pvalue,
                         P0_minus_P1_mean=(p0[m] - g1["mean"]).mean(), P0_minus_P1_se=(p0[m] - g1["mean"]).std() / np.sqrt(len(z)), P1_sd_mean=g1["std"].mean(),
                         P2_minus_P1_mean=d12.mean(), P2_minus_P1_se=d12.std() / np.sqrt(len(d12)), P2_minus_P1_in_P1sd=(d12 / g1["std"]).mean(),
                         P2_sd_over_P1_sd=(g2["std"] / g1["std"]).mean(), P1_mean=g1["mean"].mean(), P2_mean=g2["mean"].mean(), n_real_P2_above_P1=int((d12 > 0).sum())))
        if m == "lnM3_u":
            zs.append(pd.DataFrame({"cid": cid, "z": z.values, "d12": d12.values / g1["std"].values}))
R = pd.DataFrame(rows); R.to_csv(os.path.join(RES, "t5_p1_p2_vs_p0.csv"), index=False)
pd.set_option("display.width", 230)
print(R.round(4).to_string())
Z = pd.concat(zs)
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
for k, (cid, g) in enumerate(Z.groupby("cid")):
    axs[0].plot(np.sort(g.z), (np.arange(len(g)) + .5) / len(g), label=cid, color=COL[k])
x = np.linspace(-3, 3, 100); axs[0].plot(x, stats.norm.cdf(x), "k", lw=.8, label="N(0,1)")
axs[0].set_xlabel("(P0 - mean P1) / sd P1, M3 in RV/8 units"); axs[0].set_ylabel("cdf over 32 realizations"); axs[0].legend(fontsize=6); axs[0].set_title("T5: P1 preserves the law")
for k, (cid, g) in enumerate(Z.groupby("cid")):
    axs[1].plot(np.sort(g.d12), (np.arange(len(g)) + .5) / len(g), color=COL[k], label=cid)
axs[1].axvline(0, color="k", lw=.8); axs[1].set_xlabel("(mean P2 - mean P1) / sd P1"); axs[1].set_title("T5: shift made by a plain shuffle"); save(fig, "t5_sv")
