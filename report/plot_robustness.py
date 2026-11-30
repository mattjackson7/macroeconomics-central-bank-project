#Figure: the since-1996 replay under twelve scenarios where our model or the policy setup is wrong
#Reads data/output/robustness.csv (run models/robustness.py first) and writes
#report/figures/robustness.png. Needs matplotlib.

import os
import matplotlib.pyplot as plt
import pandas as pd

SHO, TAYLOR = "#eb6834", "#1baf7a"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

r = pd.read_csv("data/output/robustness.csv").iloc[::-1].reset_index(drop=True)
fig, ax = plt.subplots(figsize=(11, 6.4), facecolor=SURFACE)
ax.set_facecolor(SURFACE)
y = range(len(r))
ax.hlines(y, r["sho_loss_w1.0"], r["taylor_loss_w1.0"], color=GRID, lw=3, zorder=1)
ax.scatter(r["taylor_loss_w1.0"], y, s=70, color=TAYLOR, edgecolors=SURFACE, linewidths=2, zorder=3,
           label="Estimated Taylor rule")
ax.scatter(r["sho_loss_w1.0"], y, s=70, color=SHO, edgecolors=SURFACE, linewidths=2, zorder=3, label="SHO plan")
for i, row in r.iterrows():
    ax.annotate(f"{row['taylor_loss_w1.0']:.1f}", (row["taylor_loss_w1.0"], i), xytext=(8, 0),
                textcoords="offset points", va="center", fontsize=8, color=INK_2)
    ax.annotate(f"{row['sho_loss_w1.0']:.1f}", (row["sho_loss_w1.0"], i), xytext=(-8, 0),
                textcoords="offset points", va="center", ha="right", fontsize=8, color=INK_2)
ax.set_yticks(list(y), [f"{g}: {s}" if g != "Baseline" else s for g, s in zip(r["group"], r["scenario"])],
              fontsize=9, color=INK)
ax.set_xscale("log")
ax.set_xlim(1, r["taylor_loss_w1.0"].max() * 2.5)
ax.set_xlabel("Dual-mandate loss, since 1996 with exogenous shocks only (log scale; lower is better)",
              color=INK_2, fontsize=9)
ax.grid(axis="x", color=GRID, lw=0.8)
ax.set_axisbelow(True)
for side in ["top", "right", "left"]:
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(INK_2)
ax.tick_params(colors=INK_2, labelsize=8.5, length=0)
ax.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=INK)
fig.suptitle("If our model of the economy is wrong, the SHO plan still wins, and barely changes",
             x=0.01, ha="left", fontsize=13, color=INK)
fig.text(0.01, 0.01, "Each row reruns the 1996–2026 replay in a different 'true' economy or policy setup; "
         "the SHO rule keeps the coefficients designed on our estimates.", fontsize=8, color=INK_2)
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
os.makedirs("report/figures", exist_ok=True)
fig.savefig("report/figures/robustness.png", dpi=160, facecolor=SURFACE)
print("wrote report/figures/robustness.png")
