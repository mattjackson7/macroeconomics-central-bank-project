#Figures: each historical event replayed under the actual policy, the estimated Taylor rule and the SHO rule
#Reads data/output/backtest_<event>.csv and backtest_since1996_*.csv (run models/backtest.py first)
#and writes report/figures/event_<event>.png and since1996_<shocks>.png. Needs matplotlib.
#The last panel is the running total of the dual-mandate miss, inflation gap^2 + unemployment gap^2:
#whichever line ends lowest did best on both mandates combined.

import os
import matplotlib.pyplot as plt
import pandas as pd

COLORS = {"actual": "#2a78d6", "sho": "#eb6834", "taylor": "#1baf7a"}   # categorical slots 1-3
NAMES = {"actual": "Actual Fed", "taylor": "Estimated Taylor rule", "sho": "SHO plan"}
HISTORY = "#8f8e88"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
EVENTS = {
    "great_inflation": "The Great Inflation, 1965–85",
    "gfc": "The financial crisis, 2007–15",
    "covid_inflation": "COVID and the inflation surge, 2019–26",
}
EVENT_WINDOWS = [("2008-07-01", "2009-04-01", "Financial\ncrisis"), ("2020-01-01", "2020-10-01", "Pandemic"),
                 ("2021-01-01", "2022-10-01", "Supply &\nenergy")]
PANELS = [("infl", "Core PCE inflation (%)", 2.0), ("unrate", "Unemployment rate (%)", None),
          ("rate", "Policy rate (%)", 0.0),
          ("miss_cum", "Running total of the dual-mandate miss\n(inflation gap² + unemployment gap²; lower is better)", None)]


def with_miss(frame, by=None):
    """Takes: frame with x and n (gaps), optional grouping column. Returns: frame with miss_cum added."""
    frame = frame.assign(miss=frame["x"] ** 2 + frame["n"] ** 2)
    frame["miss_cum"] = frame.groupby(by)["miss"].cumsum() if by else frame["miss"].cumsum()
    return frame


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


def draw(b, policies, title, note, path, hist=None, windows=()):
    """One figure: inflation, unemployment, policy rate and running miss for each policy.

    Takes: long frame from backtest (policy, date, x, n, infl, unrate, rate), policies to draw,
           title, footnote, output path, optional history frame to draw in grey, shaded windows.
    Returns: nothing; writes the figure.
    """
    b = with_miss(b, by="policy")
    fig, axes = plt.subplots(1, 4, figsize=(18, 4.8), facecolor=SURFACE)
    for ax, (col, label, ref) in zip(axes, PANELS):
        style(ax, label)
        for start, end, _ in windows:
            ax.axvspan(pd.Timestamp(start), pd.Timestamp(end) + pd.offsets.QuarterEnd(0), color=GRID, lw=0, zorder=0)
        if ref is not None:
            ax.axhline(ref, color=INK_2, lw=0.8, ls=(0, (2, 2)) if ref else "-", zorder=1)
        if hist is not None:
            ax.plot(hist.index, hist[col], color=HISTORY, lw=1.2, label="Actual history (all shocks)", zorder=1)
        for policy in policies:
            p = b[b["policy"] == policy]
            ax.plot(p["date"], p[col], color=COLORS[policy], lw=2, label=NAMES[policy],
                    zorder=3 if policy == "sho" else 2)
    end = axes[3]
    for line in end.get_lines():
        if len(line.get_xdata()) > 1:
            end.annotate(f"{line.get_ydata()[-1]:.0f}", (line.get_xdata()[-1], line.get_ydata()[-1]),
                         xytext=(4, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK)
    if windows:
        lo, top = axes[1].get_ylim()
        for i, (start, _, name) in enumerate(windows):
            axes[1].text(pd.Timestamp(start), top - (i % 2) * 0.12 * (top - lo), name, fontsize=7,
                         color=INK_2, va="top", ha="right")
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=INK)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper right", ncol=3, frameon=False,
               fontsize=9, labelcolor=INK)
    fig.text(0.01, 0.01, note, fontsize=8, color=INK_2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    print(f"wrote {path}")


os.makedirs("report/figures", exist_ok=True)
for event, title in EVENTS.items():
    b = pd.read_csv(f"data/output/backtest_{event}.csv", parse_dates=["date"])
    draw(b, ["actual", "taylor", "sho"], title,
         "Model replay: each policy faces the same historical shocks, backed out from the data. "
         "Actual Fed line is history. Rules use QE at the zero lower bound. Dashed line: 2% target.",
         f"report/figures/event_{event}.png")

hist = pd.read_csv("data/output/backtest_since1996_history.csv", index_col=0, parse_dates=True)
hist = with_miss(hist.rename(columns={"fedfunds": "rate"}).assign(x=lambda d: d["infl"] - 2,
                                                                  n=lambda d: d["unrate"] - d["u_star"]))
for which, title, note in [
        ("events", "Replacing the Fed since 1996: exogenous shocks only",
         "Both rules start from the actual economy in 1996 and face only the shaded exogenous shocks; "
         "grey line is history (all shocks). Dashed line: 2% target."),
        ("none", "Replacing the Fed since 1996: no shocks",
         "Both rules start from the actual economy in 1996 with no shocks; grey line is history.")]:
    b = pd.read_csv(f"data/output/backtest_since1996_{which}.csv", parse_dates=["date"])
    draw(b, ["taylor", "sho"], title, note, f"report/figures/since1996_{which}.png", hist=hist,
         windows=EVENT_WINDOWS if which == "events" else ())

# The Great Inflation, same method: the rules replace the Fed from 1965, hit only by the oil shocks
oil_hist = pd.read_csv("data/output/backtest_1970s_history.csv", index_col=0, parse_dates=True)
oil_hist = with_miss(oil_hist.rename(columns={"fedfunds": "rate"}).assign(x=lambda d: d["infl"] - 2,
                                                                          n=lambda d: d["unrate"] - d["u_star"]))
draw(pd.read_csv("data/output/backtest_1970s_oil.csv", parse_dates=["date"]), ["taylor", "sho"],
     "Replacing the Fed in 1965: oil shocks only",
     "Both rules start from the actual economy in 1965 and face only the shaded oil shocks (1973–74 embargo, "
     "1979–80 Iran); grey line is history (all shocks). Dashed line: 2% target.",
     "report/figures/since1965_oil.png", hist=oil_hist,
     windows=[("1973-10-01", "1974-10-01", "OPEC\nembargo"), ("1979-04-01", "1980-04-01", "Iran")])
