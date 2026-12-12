import pandas as pd, numpy as np
from common import *
d = pd.read_csv(os.path.join(HERE, "..", "harness", "data", "depth_table.csv"))
d.to_csv(os.path.join(RES, "t0_depth_table.csv"), index=False)
fig, ax = plt.subplots(figsize=(6, 3.8))
for (cv, A), g in d.groupby(["curve", "A"]):
    ax.plot(g.z, g.c, label="constant product" if cv == "cp" else f"stableswap A={A:g}")
ax.set_yscale("log"); ax.set_xlabel("z = ln(p / price_scale)"); ax.set_ylabel("depth c vs xy=k of equal value")
ax.set_title("T0: local depth along the curve"); ax.legend(); save(fig, "t0_depth")
zs = [0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5]
t = d[d.z.round(2).isin(zs)].assign(z=lambda x: x.z.round(2)).pivot_table(index="z", columns=["curve", "A"], values="c")
t.columns = ["cp" if a == "cp" else f"A={b:g}" for a, b in t.columns]
t.to_csv(os.path.join(RES, "t0_depth_summary.csv")); print(t.round(4).to_string())
# crossing of c=1
for A, g in d[d.curve == "stableswap"].groupby("A"):
    g = g[g.z >= 0]; k = np.argmax(g.c.values < 1)
    print("A", A, "c(0)=", g.c.iloc[0], "first z with c<1:", g.z.iloc[k] if g.c.values[k] < 1 else None, "min c:", g.c.min(), "at z", g.z.iloc[g.c.values.argmin()])
