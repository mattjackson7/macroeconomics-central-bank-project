#Extra figures for the report and presentation
#  rate_vs_gaps.png      policy rate against the unemployment and inflation gaps: actual Fed vs our rule
#  qe_debt_since1996.png QE stock and debt/GDP in the since-1996 replay (exogenous shocks only)
#Run from the repo root after models/compare.py, balance_sheet.py and backtest.py. Needs matplotlib.

import json
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ACTUAL, SHO, TAYLOR, HISTORY = "#2a78d6", "#eb6834", "#1baf7a", "#8f8e88"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def style(ax, title):
    """Takes: axes, panel title. Returns: nothing; applies the shared look."""
    ax.set_facecolor(SURFACE)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(INK_2)
    ax.tick_params(colors=INK_2, labelsize=9, length=0)


os.makedirs("report/figures", exist_ok=True)

# 1. Rate vs the two gaps, every quarter: actual Fed and our rule applied to the same quarter
c = pd.read_csv("data/output/comparison.csv", index_col=0, parse_dates=True).dropna(subset=["sho"])
p = json.load(open("data/output/sho_params.json"))["sho"]
rs = p["r_star"]
fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), sharey=True, facecolor=SURFACE)
panels = [("u_gap", "Unemployment gap (unemployment minus natural rate, points)", "Interest rate vs unemployment",
           lambda x: rs + 2 - p["phi_n"] * x, "Our rule with inflation at 2%"),
          ("infl", "Core PCE inflation, year over year (%)", "Interest rate vs inflation",
           lambda x: rs + x + p["phi_pi"] * (x - 2), "Our rule with unemployment at its natural rate")]
for ax, (col, xlabel, title, line, name) in zip(axes, panels):
    style(ax, title)
    ax.scatter(c[col], c["fedfunds"], s=22, color=ACTUAL, edgecolors=SURFACE, linewidths=1,
               label="Actual Fed (each quarter)", zorder=3)
    ax.scatter(c[col], c["sho"], s=22, color=SHO, edgecolors=SURFACE, linewidths=1,
               label="Our rule (each quarter)", zorder=2)
    xs = np.linspace(c[col].min(), c[col].max(), 200)
    ax.plot(xs, np.maximum(0, line(xs)), color=SHO, lw=2, label="Our rule (line)", zorder=4)
    ax.set_xlabel(xlabel, color=INK_2, fontsize=9)
axes[0].set_ylabel("Policy rate (%)", color=INK_2, fontsize=9)
axes[1].legend(loc="upper left", frameon=False, fontsize=9, labelcolor=INK)
fig.text(0.01, 0.01, f"Quarterly, 1961–2026; rates floored at 0. Rule lines hold the other gap at zero and use "
         f"today's r* = {rs:.2f}%. Our rule: φπ = {p['phi_pi']:.2f}, φn = {p['phi_n']:.2f}.",
         fontsize=8, color=INK_2)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig("report/figures/rate_vs_gaps.png", dpi=160, facecolor=SURFACE)

# 2. QE and debt in the since-1996 replay
b = pd.read_csv("data/output/backtest_since1996_events.csv", parse_dates=["date"])
bs = pd.read_csv("data/output/balance_sheet.csv", index_col=0, parse_dates=True)
d = pd.read_csv("data/clean/quarterly.csv", index_col=0, parse_dates=True).loc["1996":]
qe_hist = (bs["fed_assets_gdp"] - bs["base_assets_gdp"]).clip(lower=0).loc["1996":]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), facecolor=SURFACE)
for ax, col, hist, title in [(axes[0], "qe_gdp", qe_hist, "QE stock (% of GDP above the normal balance sheet)"),
                             (axes[1], "debt_gdp", d["debt_gdp"], "Federal debt held by the public (% of GDP)")]:
    style(ax, title)
    ax.plot(hist.index, hist, color=HISTORY, lw=1.4, label="Actual history (all shocks)")
    for pol, color, name in [("taylor", TAYLOR, "Estimated Taylor rule"), ("sho", SHO, "Our rule")]:
        s = b[b["policy"] == pol]
        ax.plot(s["date"], s[col], color=color, lw=2, label=name)
axes[0].legend(loc="upper left", frameon=False, fontsize=9, labelcolor=INK)
fig.suptitle("Replacing the Fed since 1996 (exogenous shocks only): balance sheet and debt", x=0.01, ha="left",
             fontsize=13, color=INK)
fig.text(0.01, 0.01, "QE purchases capped at the Fed's fastest actual pace; runoff at its fastest actual pace. "
         "Debt: same deficits before interest (as % of GDP) as history; rates, inflation and output follow each policy.",
         fontsize=8, color=INK_2)
fig.tight_layout(rect=(0, 0.04, 1, 0.92))
fig.savefig("report/figures/qe_debt_since1996.png", dpi=160, facecolor=SURFACE)
print("wrote report/figures/rate_vs_gaps.png, qe_debt_since1996.png")
