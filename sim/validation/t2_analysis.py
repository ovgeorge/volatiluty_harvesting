import pandas as pd, numpy as np
from common import *
T = pd.read_parquet(os.path.join(HERE, "out/t2/terminal.parquet"))
base = T[T.boost == 0].set_index(["source", "cid_nb"] if False else ["source", "curve_name", "fee_bp"])
rows = []
T["key"] = list(zip(T.source, T.curve_name, T.fee_bp))
b0 = T[T.boost == 0].set_index(["source", "curve_name", "fee_bp"])
for (cn, fb, br), g in T[T.boost > 0].groupby(["curve_name", "fee_bp", "boost"]):
    g = g.set_index(["source", "curve_name", "fee_bp"]); r = g.index.map(lambda k: k)
    for m in ("lnM1", "lnM3", "lnM4", "lnM2"):
        ex = g[m] - b0.loc[g.index, m]
        rows.append(dict(curve=cn, fee_bp=fb, boost=br, measure=m, excess_mean=ex.mean(), excess_sd=ex.std(), excess_p05=ex.quantile(.05), excess_p95=ex.quantile(.95),
                         donation_log_mean=g.donation_log.mean(), ratio_to_donation=ex.mean() / g.donation_log.mean(),
                         turnover_change=(g.turnover - b0.loc[g.index, "turnover"]).mean(), ntr_change=(g.n_trades - b0.loc[g.index, "n_trades"]).mean(), n=len(ex)))
R = pd.DataFrame(rows); R.to_csv(os.path.join(RES, "t2_donation_excess.csv"), index=False)
pd.set_option("display.width", 220); print(R[R.measure.isin(["lnM3", "lnM1"])].round(5).to_string())
# slope of excess against donation: through origin, per config
fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
for k, ((cn, fb), g) in enumerate(R[R.measure == "lnM3"].groupby(["curve", "fee_bp"])):
    axs[0].errorbar(g.boost, g.excess_mean, g.excess_sd / np.sqrt(g.n), fmt="o-", color=COL[k], label=f"{cn} {fb:g} bp")
    axs[1].plot(g.boost, g.ratio_to_donation, "o-", color=COL[k], label=f"{cn} {fb:g} bp")
axs[0].plot([0, .1], [0, .1 * 120 / 365], "k:", lw=.8, label="rate x 120/365"); axs[0].set_xlabel("donation rate / yr"); axs[0].set_ylabel("ln M3 excess over no-donation run"); axs[0].legend(fontsize=6)
axs[1].axhline(1, color="k", lw=.8); axs[1].set_xlabel("donation rate / yr"); axs[1].set_ylabel("excess / donation received"); save(fig, "t2_donation")
