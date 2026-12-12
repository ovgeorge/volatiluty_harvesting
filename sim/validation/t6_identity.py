import pandas as pd, numpy as np
from common import *
cols = ["source","cid","curve_name","fee_bp","boost","lpf","i","lnM1","lnM2","lnM3","lnM4","z_cp","x_net","rv_cum"]
rows = []
for name, fn in [("T1 random walks (64x3 paths, daily rows)", "out/t1/series_P0.parquet")]:
    s = pd.read_parquet(os.path.join(HERE, fn), columns=cols); s = s[(s.curve_name == "cp") & (s.i > 0)]; s["set"] = name; rows.append(s)
# README window hourly rows, P0, CP
rd = os.path.join(HERE, "out/readme_full/series_P0.parquet")
if os.path.exists(rd):
    s = pd.read_parquet(rd, columns=cols); s = s[(s.curve_name == "cp") & (s.i > 0)]; s["set"] = "README window, actual path (hourly rows)"; rows.append(s)
s = pd.concat(rows, ignore_index=True)
# exact: lnM4 = lnM1 + ln cosh(z/2) - ln cosh(x/2);  fees = lnM1 (net of donation, = lnM2 without donation)
lcosh = lambda a: np.abs(a) + np.log1p(np.exp(-2 * np.abs(a))) - np.log(2)
s["exact"] = s.lnM1 + lcosh(s.z_cp / 2) - lcosh(s.x_net / 2)
s["res_exact"] = s.lnM4 - s.exact
s["approx"] = s.lnM2 - s.x_net ** 2 / 8                                  # fees - x^2/8 (gross counter)
s["res_approx"] = s.lnM4 - s.approx
s["misprice_term"] = lcosh(s.z_cp / 2)
s["quartic_term"] = -(lcosh(s.x_net / 2) - s.x_net ** 2 / 8)
s["don"] = s.lnM1 - s.lnM2
def qs(x): return pd.Series({"n": len(x), "mean": x.mean(), "p01": x.quantile(.01), "p50": x.median(), "p99": x.quantile(.99), "min": x.min(), "max": x.max(), "max_abs": x.abs().max()})
out = []
for (st, b), g in s.groupby(["set", "boost"]):
    for c in ("res_exact", "res_approx", "misprice_term", "quartic_term"):
        out.append(pd.concat([pd.Series({"set": st, "boost": b, "quantity": c}), qs(g[c])]))
o = pd.DataFrame(out); o.to_csv(os.path.join(RES, "t6_identity_residuals.csv"), index=False)
print(o.to_string(float_format=lambda v: f"{v:.3e}"))
# terminal split by fee
tt = s.groupby(["set", "boost", "fee_bp"]).res_exact.agg(lambda x: x.abs().max()); print(tt.to_string())
# worst rows named
w = s.reindex(s.res_exact.abs().sort_values(ascending=False).index).head(8)[["set","source","cid","i","res_exact","lnM4","z_cp","x_net"]]; print(w.to_string())
fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
a = s[s.boost == 0]
axs[0].hist(a.res_exact.clip(-1e-6, 1e-6), bins=80, label="exact formula residual"); axs[0].set_title("T6 exact residual, ln M4 - [ln M1 + ln cosh(z/2) - ln cosh(x/2)]"); axs[0].set_xlabel("residual (clipped at 1e-6)")
axs[1].scatter(a.x_net, a.res_approx, s=1, alpha=.1); axs[1].set_xlabel("net log move x"); axs[1].set_title("residual of (fees - x^2/8)"); axs[1].set_ylabel("ln M4 - (ln M2 - x^2/8)")
save(fig, "t6_identity")
