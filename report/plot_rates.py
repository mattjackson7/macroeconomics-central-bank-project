#Figure: actual fed funds rate vs our rule, 1960 to now
#Reads data/output/comparison.csv (run models/compare.py first) and writes
#report/figures/fedfunds_actual_vs_our_rule.png. Needs matplotlib.

import json
import os
import matplotlib.pyplot as plt
import pandas as pd

ACTUAL = "#2a78d6"    # categorical slot 1
SHO = "#eb6834"       # categorical slot 2
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

c = pd.read_csv("data/output/comparison.csv", index_col=0, parse_dates=True)
p = json.load(open("data/output/sho_params.json"))["sho"]
below = c["sho_shadow"].where(c["sho_shadow"] < 0)

fig, ax = plt.subplots(figsize=(11, 5.2), facecolor=SURFACE)
ax.set_facecolor(SURFACE)

# Quarters the actual Fed was at the zero lower bound
for start, grp in c[c["zlb"]].groupby((~c["zlb"]).cumsum()):
    ax.axvspan(grp.index[0], grp.index[-1] + pd.offsets.QuarterEnd(0), color=GRID, lw=0, zorder=0)

ax.axhline(0, color=INK_2, lw=0.8, zorder=1)
ax.plot(c.index, c["fedfunds"], color=ACTUAL, lw=2, label="Actual fed funds rate", zorder=3)
ax.plot(c.index, c["sho"], color=SHO, lw=2, label="Our rule (floored at 0)", zorder=2)
ax.plot(c.index, below, color=SHO, lw=1.5, ls=(0, (3, 2)),
        label="Our rule's shadow rate (covered by QE)", zorder=2)

# Selective direct labels at the right edge
last = c.index[-1]
for col, color, name in [("fedfunds", ACTUAL, "Actual"), ("sho", SHO, "Our rule")]:
    ax.annotate(f"{name} {c[col].iloc[-1]:.1f}%", (last, c[col].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=9, color=INK)

ax.set_title("Federal funds rate: actual vs our rule", loc="left", fontsize=13, color=INK, pad=24)
ax.text(0, 1.02, "Quarterly, percent. Shaded: actual Fed at the zero lower bound. "
        f"Our rule: λ = {p['lam']:.3f}, φπ = {p['phi_pi']:.2f}, φn = {p['phi_n']:.2f} "
        f"(ω = {p['omega']:g}, r = {p['r']:.2f}; economy estimated on {p['estimation_sample']}).",
        transform=ax.transAxes, fontsize=9, color=INK_2)
ax.set_ylabel("Percent", color=INK_2, fontsize=9)
ax.grid(axis="y", color=GRID, lw=0.8)
ax.set_axisbelow(True)
for side in ["top", "right", "left"]:
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(INK_2)
ax.tick_params(colors=INK_2, labelsize=9, length=0)
ax.set_xlim(c.index[0], last + pd.DateOffset(years=4))
ax.legend(loc="upper left", bbox_to_anchor=(0.45, 1), frameon=False, fontsize=9, labelcolor=INK)
fig.text(0.01, 0.01, "Sources: FRED, NY Fed (HLW r*), CBO; authors' calculations.",
         fontsize=8, color=INK_2)

os.makedirs("report/figures", exist_ok=True)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("report/figures/fedfunds_actual_vs_our_rule.png", dpi=200, facecolor=SURFACE)
print("wrote report/figures/fedfunds_actual_vs_our_rule.png")
