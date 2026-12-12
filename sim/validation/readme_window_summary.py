import pandas as pd, numpy as np
from common import *
W = {"full": "out/readme_full", "q0": "out/readme_q0", "q1": "out/readme_q1", "q2": "out/readme_q2", "q3": "out/readme_q3"}
M = ["lnM1_u", "lnM2_u", "lnM3_u", "lnM4_u", "lnM5_best_u", "lnM5_per1d_u", "lnM5_band2_u", "turnover", "n_trades", "n_moves", "abs_move", "mean_abs_dev", "donation_log", "ref_kappa_window_u", "ref_c_kappa_window_u"]
frames = []
for w, d in W.items():
    f = os.path.join(HERE, d, "terminal.parquet")
    if os.path.exists(f):
        t = pd.read_parquet(f); t.insert(0, "window", w); frames.append(t)
T = pd.concat(frames, ignore_index=True)
T["Llab"] = T.L_label.replace("", "-")
keys = ["window", "cid", "arm", "Llab"]
agg = T.groupby(keys)[M].agg(["mean", "std", lambda s: s.quantile(.05), lambda s: s.quantile(.95)])
agg.columns = [f"{a}__{ {'<lambda_0>':'p05','<lambda_1>':'p95'}.get(b,b)}" for a, b in agg.columns]
agg["n"] = T.groupby(keys).size()
agg = agg.reset_index(); agg.to_parquet(os.path.join(RES, "readme_summary_by_arm.parquet"), index=False); agg.to_csv(os.path.join(RES, "readme_summary_by_arm.csv"), index=False)
# path-level facts
pth = T[T.cid == T.cid.iloc[0]].groupby(["window", "arm", "Llab", "seed"])[["rv_total", "x_net_total", "vr_hold", "best_rule"]].first().reset_index()
p0 = pth[pth.arm == "P0"][["window", "rv_total", "x_net_total", "vr_hold", "best_rule"]]; p0["rv8"] = p0.rv_total / 8; p0["sigma_ann"] = np.sqrt(p0.rv_total / 1) 
p0.to_csv(os.path.join(RES, "readme_window_path_facts.csv"), index=False); print(p0.to_string())
bestrule = pth.groupby(["window", "arm", "Llab"]).best_rule.agg(lambda s: s.value_counts().to_dict()); bestrule.to_csv(os.path.join(RES, "readme_best_rule_counts.csv"))
# headline table: full window, selected configs, P0 vs arms (M3_u, M4_u, M5best)
sel = ["cp|f60|lpf0.45|b0", "cp|f60|lpf0.45|b0.0055", "A5|f60|lpf0.45|b0", "A5|f60|lpf0.45|b0.0055", "A20|f10|lpf0.45|b0"]
h = agg[(agg.window == "full") & agg.cid.isin(sel)][["cid", "arm", "Llab", "lnM3_u__mean", "lnM3_u__std", "lnM4_u__mean", "lnM5_best_u__mean", "lnM1_u__mean", "n"]]
print(h.round(3).to_string())
# figure: terminal M3 (RV/8 units) P0 vs arms distributions, full window
fig, axs = plt.subplots(1, 3, figsize=(13, 3.8), sharey=False)
for ax, cid in zip(axs, ["cp|f60|lpf0.45|b0", "A5|f60|lpf0.45|b0", "A20|f10|lpf0.45|b0"]):
    s = T[(T.window == "full") & (T.cid == cid)]
    order = [("P1", "-"), ("P2", "-")] + [("P3", l) for l in ["1m", "5m", "1h", "4h", "1d", "7d", "30d"]] + [("P4", l) for l in ["1m", "5m", "1h", "4h", "1d", "7d", "30d"]]
    data = [s[(s.arm == a) & (s.Llab == l)].lnM3_u.values for a, l in order]
    ax.boxplot(data, showfliers=False, vert=True); ax.set_xticklabels([f"{a}{'' if l=='-' else ' '+l}" for a, l in order], rotation=90, fontsize=6)
    p0v = s[s.arm == "P0"].lnM3_u.iloc[0]; p5v = s[s.arm == "P5"].lnM3_u.iloc[0]
    ax.axhline(p0v, color=COL[1], label="P0 actual"); ax.axhline(p5v, color=COL[2], ls="--", label="P5 reversed"); ax.set_title(cid, fontsize=8); ax.set_ylabel("ln M3 / (RV/8)")
axs[0].legend(fontsize=7); save(fig, "readme_window_m3_by_arm")
