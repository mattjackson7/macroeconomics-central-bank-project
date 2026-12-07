"""Step 2: the spring. One shock and nothing else, so the difference between the rules is easy to see."""

import numpy as np
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

ui.header(2, "How our rule works: like a spring that settles",
          "Our rule acts hard and early, so the economy returns to target without overshooting. "
          "The Taylor rule reacts late, then overcorrects and swings for over a decade.")

choice = st.segmented_control("The shock", ["Inflation 1 point too high", "Unemployment 1 point too high"],
                              default="Inflation 1 point too high", key="spring_shock")
kind = "unemployment" if choice and choice.startswith("Unemployment") else "inflation"
paths = outputs.spring(kind)
gap, gap_title = ("x", "Inflation above target (points)") if kind == "inflation" else \
                 ("n", "Unemployment above its natural rate (points)")

fig = charts.chart([
    charts.Panel(gap_title, {k: paths[k][gap].to_numpy() for k in ("ours", "taylor")}, ref=(0, "Target")),
    charts.Panel("Interest rate above neutral (points)", {k: paths[k]["i"].to_numpy() for k in ("ours", "taylor")},
                 ref=(0, "Neutral")),
], np.arange(outputs.SPRING_QUARTERS + 1), x_title="Quarters after the shock", height=430, frame_ms=55)
st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"spring_{kind}")

p = outputs.rule()["ours"]
ui.explain(
    ["Left: how far the economy is from target. Right: what each rule does with interest rates.",
     "Orange, our rule: raises rates sharply straight away, then eases as the gap closes. No overshoot.",
     "Green, the Taylor rule: moves only 10% of the way each quarter, so the gap grows at first. "
     "It then keeps rates high too long, and the economy swings past target.",
     "This is the model economy estimated on 1960–77 data, with one shock and nothing else."],
    [("What does 'critically damped' mean?",
      "Think of a door closer: the fastest way back without swinging past. We chose the rule so the economy "
      f"keeps {p['lam']:.0%} of its gap each quarter (λ = {p['lam']:.2f}). That sets the two responses: "
      f"{p['phi_pi']:.2f} to inflation and {p['phi_n']:.2f} to unemployment."),
     ("Is this real data?",
      "No. It isolates one shock so the behaviour is easy to see. Steps 4 and 5 test the rule on history.")],
)
ui.pager(2)
