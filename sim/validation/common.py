import os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figs"); RES = os.path.join(HERE, "results")
os.makedirs(FIG, exist_ok=True); os.makedirs(RES, exist_ok=True)
# validated-style categorical order (blue, orange, teal, magenta, grey-brown)
COL = ["#2a6fb0", "#d9822b", "#2a9d8f", "#b5479b", "#7a6a53", "#555555"]
plt.rcParams.update({"axes.grid": True, "grid.alpha": 0.25, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.prop_cycle": matplotlib.cycler(color=COL), "figure.dpi": 110, "font.size": 9})
def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(FIG, f"{name}.{ext}"), bbox_inches="tight")
    plt.close(fig)
def md(df, floatfmt=".3f"):
    return df.to_markdown(floatfmt=floatfmt) if hasattr(df, "to_markdown") else df.to_string()
