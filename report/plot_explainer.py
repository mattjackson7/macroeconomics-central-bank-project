#Explainer figures for the presentation: why our rule works
#  explainer_damping.png   one shock, no others: our rule vs estimated Taylor rule (the "spring" picture)
#  explainer_tradeoff.png  outcome loss and ZLB risk across lambda, with the chosen rule marked
#  explainer_scorecard.png since-1996 replay with exogenous shocks only, Taylor vs our rule
#Reads data/output/sho_params.json and backtest_scores.csv; run models/compare.py and
#models/backtest.py first. Run from the repo root. Needs matplotlib.

import json
import os
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, "models")
import taylor                                       # noqa: E402
from sho_rule import gains, lam_max, loss, rate_stats   # noqa: E402

SHO, TAYLOR = "#eb6834", "#1baf7a"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
QUARTERS = 60

p = json.load(open("data/output/sho_params.json"))
sho, unc = p["sho"], p["sho_unconstrained"]
h, g, rho, theta, a = sho["h"], sho["g"], sho["rho"], sho["theta"], sho["design_alpha"]
Sigma = np.array(sho["Sigma"])
tay = taylor.estimate_taylor_rule(taylor.load_taylor_data())["coefficients"]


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


def respond(rule, x0, n0):
    """Path after one shock with no others, in the design economy (alpha as the rule assumes).

    Takes: "sho", "sho_unconstrained" or "taylor"; starting inflation and unemployment gaps.
    Returns: DataFrame with x, n and i (policy rate minus its neutral level), by quarter.
    """
    x, n, i_prev, rows = x0, n0, 0.0, []
    for _ in range(QUARTERS + 1):
        if rule == "taylor":
            i = tay["rho"] * i_prev + tay["gamma_pi"] * x - tay["gamma_y"] * theta * n
        else:
            c = sho if rule == "sho" else unc
            i = x + c["phi_pi"] * x - c["phi_n"] * n
        rows.append({"x": x, "n": n, "i": i})
        z = i - x                                   # real rate above neutral
        x, n, i_prev = a * x - h * n, rho * n + g * z, i
    return pd.DataFrame(rows)


os.makedirs("report/figures", exist_ok=True)

# 1. The spring picture
lines = [("taylor", TAYLOR, "-", "Estimated Taylor rule (the Fed's past behaviour)"),
         ("sho", SHO, "-", f"Our rule (λ = {sho['lam']:.2f})")]
fig, axes = plt.subplots(2, 3, figsize=(14, 7.4), facecolor=SURFACE)
for row, (x0, n0, shock) in enumerate([(1.0, 0.0, "Inflation 1 point above target"),
                                       (0.0, 1.0, "Unemployment 1 point above its natural rate")]):
    paths = {r: respond(r, x0, n0) for r, *_ in lines}
    for col, (var, label) in enumerate([("x", "Inflation gap (points)"), ("n", "Unemployment gap (points)"),
                                        ("i", "Policy rate vs neutral (points)")]):
        ax = axes[row, col]
        style(ax, f"{label}" if row else label)
        ax.axhline(0, color=INK_2, lw=0.8)
        for r, color, ls, name in lines:
            ax.plot(paths[r].index, paths[r][var], color=color, lw=2, ls=ls, label=name)
        if col == 0:
            ax.text(0, 1.16, shock, transform=ax.transAxes, fontsize=11, color=INK, fontweight="bold")
        ax.set_xlabel("Quarters after the shock", color=INK_2, fontsize=8.5)
fig.suptitle("One shock, nothing else: our rule returns without overshooting", x=0.01, ha="left",
             fontsize=13, color=INK)
fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper right", ncol=2, frameon=False,
           fontsize=9, labelcolor=INK)
fig.text(0.01, 0.01, "Model economy estimated on 1960–77 data, with no help from anchored expectations. "
         "No zero lower bound: these are small shocks.", fontsize=8, color=INK_2)
fig.tight_layout(rect=(0, 0.03, 1, 0.94), h_pad=3)
fig.savefig("report/figures/explainer_damping.png", dpi=160, facecolor=SURFACE)

# 2. The trade-off behind lambda
lams = np.linspace(0.55, min(0.95, lam_max(rho, a) - 0.002), 120)
outcome = [loss(l, h, g, sho["omega"], 0.0, sho["beta_d"], rho=rho, Sigma=Sigma, alpha=a) for l in lams]
zlb = [100 * rate_stats(l, h, g, Sigma, sho["r_star"], rho=rho, alpha=a)["p_zlb"] for l in lams]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), facecolor=SURFACE)
for ax, vals, title in [(axes[0], outcome, "Inflation and unemployment loss (lower is better)"),
                        (axes[1], zlb, "Share of quarters the rule wants a rate below zero (%)")]:
    style(ax, title)
    ax.plot(lams, vals, color=INK_2, lw=2)
    for c, name in [(unc, "Best for outcomes alone"), (sho, "Our rule: least ZLB risk")]:
        y = np.interp(c["lam"], lams, vals)
        ax.plot(c["lam"], y, "o", ms=9, color=SHO if c is sho else INK, mec=SURFACE, mew=2, zorder=3)
        ax.annotate(f"{name}\nλ = {c['lam']:.2f}: {y:.1f}", (c["lam"], y), xytext=(-10, 14),
                    textcoords="offset points", ha="right", va="bottom", fontsize=8.5, color=INK)
    ax.set_ylim(0, max(vals) * 1.1)
    ax.set_xlabel("λ: share of a gap left after each quarter (higher = gentler)", color=INK_2, fontsize=8.5)
fig.suptitle("Choosing λ: a gentler rule gives up some performance on paper to almost halve "
             "zero-lower-bound risk", x=0.01,
             ha="left", fontsize=13, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.92))
fig.savefig("report/figures/explainer_tradeoff.png", dpi=160, facecolor=SURFACE)

# 3. Scorecard: replacing the Fed since 1996, exogenous shocks only
sc = pd.read_csv("data/output/backtest_scores.csv")
sc = sc[(sc["event"] == "since1996") & (sc["shocks"] == "events")].set_index("policy")
metrics = [("infl_rms", "Typical inflation miss\n(points)"), ("ugap_rms", "Typical unemployment miss\n(points)"),
           ("quarters_at_zlb", "Quarters stuck at\nzero rates"), ("peak_qe_gdp", "Peak QE\n(% of GDP)"),
           ("end_debt_gdp", "Debt in 2026\n(% of GDP)")]
fig, axes = plt.subplots(1, len(metrics), figsize=(14, 3.6), facecolor=SURFACE)
for ax, (m, label) in zip(axes, metrics):
    style(ax, label)
    vals = [sc.at["taylor", m], sc.at["sho", m]]
    bars = ax.bar([0, 1], vals, width=0.6, color=[TAYLOR, SHO], edgecolor=SURFACE, linewidth=2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.1f}" if m.endswith("rms") else f"{v:.0f}", ha="center",
                va="bottom", fontsize=9, color=INK)
    ax.set_xticks([0, 1], ["Taylor", "Our rule"])
    ax.set_yticks([])
fig.suptitle("Replacing the Fed since 1996 (exogenous shocks only): lower is better on every measure",
             x=0.01, ha="left", fontsize=13, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.88))
fig.savefig("report/figures/explainer_scorecard.png", dpi=160, facecolor=SURFACE)
print("wrote report/figures/explainer_damping.png, explainer_tradeoff.png, explainer_scorecard.png")
