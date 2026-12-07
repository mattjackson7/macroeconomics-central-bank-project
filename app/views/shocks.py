"""Step 3: pick a shock, watch both rules respond to exactly the same thing."""

import numpy as np
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

ui.header(3, "Try a shock",
          "Pick a shock and a size. Both rules face exactly the same shock, starting from a calm economy. "
          "Press Play to watch them respond.")

labels = {label: key for key, (label, _) in outputs.SHOCKS.items()}
left, right = st.columns([3, 1.3])
with left:
    label = st.segmented_control("Shock", list(labels), default="Oil price spike", key="shock_kind")
with right:
    size = st.segmented_control("Size", list(outputs.SIZES), default="Medium", key="shock_size")
label, size = label or "Oil price spike", size or "Medium"
kind = labels[label]
ui.note(outputs.SHOCKS[kind][1])

runs = outputs.simulate(kind, size)
ours, taylor = (runs[k]["loss"].iloc[-1] for k in ("ours", "taylor"))
better = 1 - ours / taylor
fmt = lambda v: f"{v:.1f}" if v < 10 else f"{v:.0f}"  # noqa: E731
ui.stats([
    (fmt(ours), f"{ui.swatch('ours')}Our rule", "Total miss over 10 years", "ours"),
    (fmt(taylor), f"{ui.swatch('taylor')}Taylor rule", "Total miss over 10 years", ""),
    (f"{better:.0%} smaller" if better > 0 else f"{-better:.0%} larger", "Miss with our rule",
     "Lower is better: both targets hit every quarter scores 0", "ours"),
])

years = np.arange(outputs.SIM_QUARTERS) / 4
cal = outputs.calibration()
both = ("ours", "taylor")
fig = charts.chart([
    charts.Panel("Inflation", {k: runs[k]["infl"].to_numpy() for k in both}, ref=(2.0, "2% target"), suffix="%"),
    charts.Panel("Unemployment", {k: runs[k]["unrate"].to_numpy() for k in both},
                 ref=(cal["u_star"], "Natural rate"), suffix="%"),
    charts.Panel("Interest rate", {k: runs[k]["rate"].to_numpy() for k in both},
                 ref=(cal["rstar"] + 2.0, "Neutral"), suffix="%"),
], years, x_title="Years after the shock", height=430, frame_ms=90)
st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"sim_{kind}_{size}")

with st.expander("Side effects: long-term rates, the dollar and government debt"):
    start = {k: runs[k]["dollar"].iloc[0] for k in both}
    side = charts.chart([
        charts.Panel("10-year Treasury yield", {k: runs[k]["ten"].to_numpy() for k in both}, suffix="%"),
        charts.Panel("The dollar (% change)", {k: (100 * (runs[k]["dollar"] / start[k] - 1)).to_numpy() for k in both},
                     ref=(0, "Start"), suffix="%"),
        charts.Panel("Government debt (% of GDP)", {k: runs[k]["debt_gdp"].to_numpy() for k in both}, decimals=0),
    ], years, x_title="Years after the shock", height=380, frame_ms=90)
    st.plotly_chart(side, config=charts.PLOT_CONFIG, key=f"side_{kind}_{size}")
    ui.note("The 10-year yield is the expected path of short rates plus a risk premium. The dollar follows the gap "
            "between U.S. and foreign rates, plus a safe-haven premium in a panic. Debt assumes today's deficit.")

ui.explain(
    ["Each chart shows one rule in orange (ours) and one in green (Taylor). Dashed lines are the targets.",
     "The 'total miss' adds up, every quarter, the squared distance of inflation from 2% and of unemployment "
     "from its natural rate. It is the same score as on the track-record slides.",
     "Oil and tariffs push inflation up while slowing the economy: the hardest case, because the two goals "
     "pull in opposite directions.",
     "If the rule wants rates below zero, it buys bonds instead (quantitative easing)."],
    [("Where do the shock sizes come from?",
      "Medium is a typical shock of that kind. A medium financial panic is two-thirds the size of 2008; "
      "a large one is a third bigger than 2008. Small is half of medium; large is double."),
     ("Why start from a calm economy?",
      "So the only thing moving the lines is the shock you picked. Starting from today would mix in "
      "today's above-target inflation.")],
)
ui.pager(3)
