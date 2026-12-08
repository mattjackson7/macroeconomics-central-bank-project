"""Step 3: a shock simulator. Controls on the left, both rules' response on the right."""

import numpy as np
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

SPEC = outputs.sc.SHOCKS
# How far ahead to show: label -> quarters (the simulation always runs the full 10 years)
HORIZONS = {"1 yr": 4, "2 yrs": 8, "5 yrs": 20, "10 yrs": outputs.SIM_QUARTERS}


def apply(name: str | None) -> None:
    """Takes a key of outputs.SCENARIOS (or None). Sets every shock slider and its timing to that scenario."""
    chosen = outputs.SCENARIOS.get(name, {})
    for kind in outputs.SHOCKS:
        size, quarters = chosen.get(kind, (0.0, SPEC[kind]["quarters"]))
        st.session_state[f"size_{kind}"] = float(size)
        st.session_state[f"len_{kind}"] = int(quarters)
        st.session_state[f"start_{kind}"] = 1


def picked() -> None:
    """Applies the scenario just picked."""
    apply(st.session_state.scenario)


def edited() -> None:
    """A slider moved by hand: the shocks no longer match a named scenario."""
    st.session_state.scenario = None


if "size_energy" not in st.session_state:
    st.session_state.scenario = "Oil spike"
    apply("Oil spike")

ui.header(3, "Try a shock",
          "Pick a scenario or build your own on the left. Both rules face exactly the same shocks; press "
          "<b>Play</b> to watch them respond.")

rail, main = st.columns([1, 2.3], gap="medium")
with rail, st.container(key="controls_rail"):
    st.pills("Start with a scenario", list(outputs.SCENARIOS), key="scenario", on_change=picked)
    ui.html('<div class="section">Shocks</div>')
    shocks = []
    for kind, (label, up, down, two_way) in outputs.SHOCKS.items():
        top = float(SPEC[kind]["max"])
        size = st.slider(label, -top if two_way else 0.0, top, step=0.25, key=f"size_{kind}", on_change=edited,
                         format="%+.2f" if two_way else "%.2f",
                         help=f"Right: {up}." + (f" Left: {down}." if two_way else ""))
        if size:
            ui.html(f'<div class="card-note">{up if size > 0 else down}</div>')
    with st.expander("Timing"):
        active = [k for k in outputs.SHOCKS if st.session_state[f"size_{k}"]]
        if not active:
            st.caption("Move a shock slider first.")
        for kind in active:
            a, b = st.columns(2)
            a.slider(f"{outputs.SHOCKS[kind][0]}: lasts (qtrs)", 1, 8, key=f"len_{kind}", on_change=edited)
            b.slider("hits in quarter", 1, 12, key=f"start_{kind}", on_change=edited)
    for kind in outputs.SHOCKS:
        if st.session_state[f"size_{kind}"]:
            shocks.append((kind, st.session_state[f"size_{kind}"], st.session_state[f"len_{kind}"],
                           st.session_state[f"start_{kind}"]))
    ui.html('<div class="section">Options</div>')
    start = st.segmented_control("Start from", ["Calm economy", "Today's economy"], default="Calm economy",
                                 key="start", help="Calm: inflation at 2% and unemployment at its natural rate, so "
                                 "only your shocks move the lines. Today: the latest data.")
    gradual = st.toggle("Realistic pace (≤ 0.5 pts per meeting)", key="gradual",
                        help="Off: each rule moves straight to its rate every quarter, as in our backtests.")

full = outputs.simulate(tuple(shocks), "today" if start == "Today's economy" else "calm", bool(gradual))
horizon = st.session_state.get("sim_horizon") or "10 yrs"
n = HORIZONS[horizon]
runs = {k: f.iloc[:n] for k, f in full.items()}
over = "over 1 year" if n == 4 else f"over {horizon.replace('yrs', 'years')}"
cal = outputs.calibration()
ours, taylor = (runs[k]["loss"].iloc[-1] for k in ("ours", "taylor"))
fmt = lambda v: f"{v:.1f}" if v < 10 else f"{v:.0f}"  # noqa: E731
if taylor > 1e-9:
    better = 1 - ours / taylor
    verdict = f"{better:.0%} smaller" if better > 0.005 else f"{-better:.0%} larger" if better < -0.005 else "Even"
    tone = "good" if better > 0.005 else "bad" if better < -0.005 else ""
else:
    verdict, tone = "No miss", ""

with main:
    ui.stats([
        (fmt(ours), f"{ui.swatch('ours')}Our rule", f"Total miss {over}", "ours"),
        (fmt(taylor), f"{ui.swatch('taylor')}Taylor rule", f"Total miss {over}", ""),
        (verdict, "Our miss vs Taylor", "Lower is better; perfect is 0", tone),
    ], compact=True)
    with st.container(key="chart"):
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            view = st.segmented_control("Show", ["The economy", "Markets and debt"], default="The economy",
                                        key="sim_view", label_visibility="collapsed")
            st.segmented_control("Time frame", list(HORIZONS), default="10 yrs", key="sim_horizon",
                                 label_visibility="collapsed", help="How far ahead to show and score")
        both = ("ours", "taylor")
        if view == "Markets and debt":
            base = {k: runs[k]["dollar"].iloc[0] for k in both}
            panels = [
                charts.Panel("10-year Treasury yield", {k: runs[k]["ten"].to_numpy() for k in both}, suffix="%"),
                charts.Panel("The dollar (% change)", {k: (100 * (runs[k]["dollar"] / base[k] - 1)).to_numpy()
                                                       for k in both}, ref=(0, "Start"), suffix="%"),
                charts.Panel("Government debt (% of GDP)", {k: runs[k]["debt_gdp"].to_numpy() for k in both}, decimals=0),
            ]
        else:
            panels = [
                charts.Panel("Inflation", {k: runs[k]["infl"].to_numpy() for k in both}, ref=(2.0, "2% target"), suffix="%"),
                charts.Panel("Unemployment", {k: runs[k]["unrate"].to_numpy() for k in both},
                             ref=(cal["u_star"], "Natural rate"), suffix="%"),
                charts.Panel("Interest rate", {k: runs[k]["rate"].to_numpy() for k in both},
                             ref=(cal["rstar"] + 2.0, "Neutral"), suffix="%"),
            ]
        today_start = start == "Today's economy"
        labels = [f"{d:%Y} Q{d.quarter}" if today_start else f"Year {q / 4:.2f}".rstrip("0").rstrip(".")
                  for q, d in enumerate(runs["ours"]["date"])]
        fig = charts.chart(panels, np.arange(n) / 4, x_title="Years from now", row_height=128,
                           frame_ms=min(600, 3600 // n), labels=labels)
        st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"sim_{hash((tuple(shocks), start, gradual, view, n))}")
    ui.html(f'<div class="section">Rate decisions, {"first year" if n == 4 else "first two years"}</div>')
    dates = runs["ours"]["date"].iloc[:8]
    ui.log([f"{d:%Y} Q{d.quarter}" if today_start else ("Now" if q == 0 else f"Q{q}") for q, d in enumerate(dates)],
           outputs.decision_log(runs))
    ui.html('<div class="section">Head to head: why one rule did better</div>')
    ui.versus(outputs.head_to_head(runs, cal["u_star"]))

ui.explain(
    ["Orange is our rule, green the Taylor rule; both are on the same axes. Dashed lines are the targets.",
     "Total miss: every quarter, add (inflation − 2%)² + (unemployment − natural rate)². Same score as step 4. "
     "The time frame (top right of the chart) sets how many years are shown and scored.",
     "The head-to-head table shows where the difference comes from. Usually: our rule moves rates further in "
     "the first year, so the economy is back on target years sooner.",
     "Oil and tariffs are the hard case: inflation rises while the economy slows, so the two goals pull apart "
     "and the Taylor rule can have the smaller unemployment miss. Our rule still wins overall."],
    [("Where do the shock sizes come from?",
      "Each scenario uses a typical shock of that kind; the crises use sizes matched to 2008, 2020 and 2022. "
      "For the financial panic, 2008 is a 3."),
     ("What happens below zero?",
      "If a rule wants rates below zero, it buys bonds instead (QE). Switch to 'Markets and debt' to see the "
      "effect on long-term rates and debt.")],
)
ui.pager(3)
