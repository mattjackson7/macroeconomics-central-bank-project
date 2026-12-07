"""Step 3: build any mix of shocks, or replay a crisis, and watch both rules respond to the same thing."""

import numpy as np
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

SPEC = outputs.sc.SHOCKS
LABELS = {key: label for key, (label, _, _) in outputs.SHOCKS.items()}
KEYS = {label: key for key, label in LABELS.items()}
st.session_state.setdefault("shock_pick", [LABELS["energy"]])


def defaults(kind: str) -> dict:
    """Takes a shock key. Returns its slider defaults: size, length (quarters) and start quarter."""
    return {f"size_{kind}": float(SPEC[kind]["size"]), f"len_{kind}": int(SPEC[kind]["quarters"]), f"start_{kind}": 1}


def replay(name: str) -> None:
    """Takes a key of outputs.CRISES. Loads that crisis's shocks into the controls."""
    shocks = outputs.crisis(name)
    st.session_state.shock_pick = [LABELS[k] for k, *_ in shocks]
    for kind, size, quarters, start in shocks:
        st.session_state.update({f"size_{kind}": float(size), f"len_{kind}": int(quarters), f"start_{kind}": start})


def clear() -> None:
    """Back to one medium oil shock."""
    st.session_state.shock_pick = [LABELS["energy"]]
    st.session_state.update(defaults("energy"))


ui.header(3, "Try a shock",
          "Build a shock, or several at once, and press Play. Both rules face exactly the same shocks; "
          "the only difference is how they set interest rates.")

with st.container(key="controls"):
    top = st.columns([3.2, 2.2, 2.6], vertical_alignment="bottom")
    with top[0]:
        st.caption("Replay a crisis")
        btns = st.columns(len(outputs.CRISES) + 1)
        for col, name in zip(btns, outputs.CRISES):
            col.button(name, on_click=replay, args=(name,), use_container_width=True)
        btns[-1].button("Reset", on_click=clear, use_container_width=True)
    with top[1]:
        start = st.segmented_control("Start from", ["Calm economy", "Today's economy"], default="Calm economy",
                                     key="start", help="Calm: inflation at 2% and unemployment at its natural "
                                     "rate, so only your shocks move the lines.")
    with top[2]:
        gradual = st.toggle("Realistic pace: at most 0.5 pts per meeting", key="gradual",
                            help="Off: each rule moves straight to its rate every quarter, as in our backtests.")

    picked = st.pills("Shocks (pick one or more)", list(KEYS), selection_mode="multi", key="shock_pick")
    shocks = []
    if picked:
        cards = st.columns(max(len(picked), 3))
        for col, label in zip(cards, picked):
            kind = KEYS[label]
            for key, value in defaults(kind).items():
                st.session_state.setdefault(key, value)
            with col, st.container(key=f"card_{kind}"):
                ui.html(f'<div class="card-title">{label}</div><div class="card-note">{outputs.SHOCKS[kind][1]}</div>')
                size = st.slider(outputs.SHOCKS[kind][2], 0.0, float(SPEC[kind]["max"]), step=0.25, key=f"size_{kind}")
                length = st.slider("Lasts (quarters)", 1, 8, key=f"len_{kind}")
                begin = st.slider("Hits in quarter", 1, 12, key=f"start_{kind}")
                shocks.append((kind, size, length, begin))

runs = outputs.simulate(tuple(shocks), "today" if start == "Today's economy" else "calm", bool(gradual))
ours, taylor = (runs[k]["loss"].iloc[-1] for k in ("ours", "taylor"))
fmt = lambda v: f"{v:.1f}" if v < 10 else f"{v:.0f}"  # noqa: E731
if taylor > 1e-9:
    better = 1 - ours / taylor
    verdict = (f"{better:.0%} smaller" if better > 0.005 else
               f"{-better:.0%} larger" if better < -0.005 else "About the same")
else:
    verdict = "No miss"
ui.stats([
    (fmt(ours), f"{ui.swatch('ours')}Our rule", "Total miss over 10 years", "ours"),
    (fmt(taylor), f"{ui.swatch('taylor')}Taylor rule", "Total miss over 10 years", ""),
    (verdict, "Miss with our rule", "Lower is better: hitting both targets every quarter scores 0", "ours"),
])

years = np.arange(outputs.SIM_QUARTERS) / 4
labels = [f"{runs['ours']['date'].iloc[q]:%Y} Q{runs['ours']['date'].iloc[q].quarter}" if start == "Today's economy"
          else f"Quarter {q}" for q in range(outputs.SIM_QUARTERS)]
cal = outputs.calibration()
both = ("ours", "taylor")
with st.container(key="chart"):
    view = st.segmented_control("Show", ["The economy", "Markets and debt"], default="The economy", key="sim_view",
                                label_visibility="collapsed")
    if view == "Markets and debt":
        base = {k: runs[k]["dollar"].iloc[0] for k in both}
        panels = [
            charts.Panel("10-year Treasury yield", {k: runs[k]["ten"].to_numpy() for k in both}, suffix="%"),
            charts.Panel("The dollar (% change)", {k: (100 * (runs[k]["dollar"] / base[k] - 1)).to_numpy() for k in both},
                         ref=(0, "Start"), suffix="%"),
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
    fig = charts.chart(panels, years, x_title="Years from now", height=500, frame_ms=90, labels=labels)
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"sim_{hash((tuple(shocks), start, gradual, view))}")
    if view == "Markets and debt":
        ui.note("The 10-year yield is the expected path of short rates plus a risk premium. The dollar follows the gap "
                "between U.S. and foreign rates, plus a safe-haven premium in a panic. Debt assumes today's deficit.")

ui.explain(
    ["Orange is our rule, green the Taylor rule. Dashed lines are the targets.",
     "Total miss: every quarter, add the squared distance of inflation from 2% and of unemployment from its "
     "natural rate. Same score as the track record (step 4).",
     "Oil and tariffs are the hardest case: inflation rises while the economy slows, so the two goals pull "
     "in opposite directions.",
     "If a rule wants rates below zero, it buys bonds instead (QE). 'Today's economy' starts from the latest "
     "data, so the rules also deal with today's above-target inflation."],
    [("Where do the shock sizes come from?",
      "Each slider starts at a typical shock of that kind. The crisis buttons use sizes matched to 2008, 2020 "
      "and 2022; for the financial panic, 2008 is a 3."),
     ("Why is the realistic pace off by default?",
      "Our backtests and slides let each rule move straight to its rate. Turn it on to see the rule moving "
      "in 0.5-point steps, as a real central bank would.")],
)
ui.pager(3)
