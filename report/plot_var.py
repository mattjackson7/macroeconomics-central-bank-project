#Figure: the VAR check. How the economy responds to a rate rise in the VAR vs our model, and the
#1965-85 oil-shock replay with the VAR as the economy.
#Reads data/output/var_irf.csv and var_replay_1970s.csv (run models/var_model.py first) and writes
#report/figures/var_check.png. Needs matplotlib.

import os
import matplotlib.pyplot as plt
import pandas as pd

VAR_C, MODEL_C, SHO, TAYLOR = "#2a78d6", "#8f8e88", "#eb6834", "#1baf7a"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def style(ax, title):
    """Takes: axes, panel title. Returns: nothing; applies the shared look."""
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_2)
    ax.tick_params(colors=INK_2, labelsize=8.5, length=0)


irf = pd.read_csv("data/output/var_irf.csv", index_col=0)
rep = pd.read_csv("data/output/var_replay_1970s.csv", parse_dates=["date"])
rep["miss_cum"] = rep.assign(m=rep["x"] ** 2 + rep["n"] ** 2).groupby("policy")["m"].cumsum()

fig, axes = plt.subplots(1, 4, figsize=(18, 4.8), facecolor=SURFACE)
for ax, var, title in [(axes[0], "x", "Inflation after a 1-point rate rise (points)"),
                       (axes[1], "n", "Unemployment after a 1-point rate rise (points)")]:
    style(ax, title)
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.plot(irf.index, irf[f"{var}_var"], color=VAR_C, lw=2, label="VAR (statistical model)")
    ax.plot(irf.index, irf[f"{var}_model"], color=MODEL_C, lw=2, ls=(0, (4, 2)), label="Our model of the economy")
    ax.set_xlabel("Quarters after the rate rise", color=INK_2, fontsize=8.5)
axes[0].legend(loc="lower left", frameon=False, fontsize=8.5, labelcolor=INK)
for ax, col, title in [(axes[2], "infl", "VAR economy, 1965–85, oil shocks only:\ncore PCE inflation (%)"),
                       (axes[3], "miss_cum", "Running total of the dual-mandate miss\n(lower is better)")]:
    style(ax, title)
    for start, end in [("1973-10-01", "1974-10-01"), ("1979-04-01", "1980-04-01")]:
        ax.axvspan(pd.Timestamp(start), pd.Timestamp(end) + pd.offsets.QuarterEnd(0), color=GRID, lw=0, zorder=0)
    for p, color, name in [("taylor", TAYLOR, "Estimated Taylor rule"), ("sho", SHO, "Our rule")]:
        d = rep[rep["policy"] == p]
        ax.plot(d["date"], d[col], color=color, lw=2, label=name)
        if col == "miss_cum":
            ax.annotate(f"{d[col].iloc[-1]:.0f}", (d["date"].iloc[-1], d[col].iloc[-1]), xytext=(4, 0),
                        textcoords="offset points", va="center", fontsize=8.5, color=INK)
axes[2].axhline(2, color=INK_2, lw=0.8, ls=(0, (2, 2)))
axes[2].legend(loc="upper left", frameon=False, fontsize=8.5, labelcolor=INK)
fig.suptitle("Second opinion: in a statistical model of the economy (a VAR), our rule still wins",
             x=0.01, ha="left", fontsize=13, color=INK)
fig.text(0.01, 0.01, "VAR of commodity inflation, inflation gap, unemployment gap and real rate gap, estimated "
         "on 1961–77 with policy ordered last (Christiano, Eichenbaum and Evans 1999). Shaded: oil shocks.",
         fontsize=8, color=INK_2)
fig.tight_layout(rect=(0, 0.04, 1, 0.92))
os.makedirs("report/figures", exist_ok=True)
fig.savefig("report/figures/var_check.png", dpi=160, facecolor=SURFACE)
print("wrote report/figures/var_check.png")
