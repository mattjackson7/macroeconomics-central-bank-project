"""Step 2: the spring. One shock and nothing else, with a slider for how fast our rule closes gaps."""

import numpy as np
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

LAM = round(outputs.our_lambda(), 2)
st.session_state.setdefault("spring_lam", LAM)


def reset() -> None:
    """Puts the speed back on our rule's choice."""
    st.session_state.spring_lam = LAM


def back_on_target(gap: np.ndarray, tol: float = 0.1) -> int | None:
    """Takes a gap path. Returns the first quarter after which it stays within tol of zero, or None."""
    outside = np.flatnonzero(np.abs(gap) >= tol)
    q = 0 if outside.size == 0 else outside[-1] + 1
    return q if q < len(gap) else None


ui.header(2, "How our rule works: like a spring that settles",
          "Hit the economy with one shock and nothing else. Our rule acts hard and early and the economy settles "
          "without overshooting. The Taylor rule reacts late, then overcorrects.")

with st.container(key="controls"):
    a, b, c = st.columns([4, 5, 1.6], vertical_alignment="bottom")
    with a:
        choice = st.segmented_control("The shock", ["Inflation +1 point", "Unemployment +1 point"],
                                      default="Inflation +1 point", key="spring_shock")
    with b:
        lam = st.slider("Our rule's speed: share of a gap left after each quarter", 0.70, 0.97, step=0.01,
                        key="spring_lam", help=f"Lower is faster. Our rule uses {LAM:.2f}.")
    with c:
        st.button("Our choice", on_click=reset, disabled=lam == LAM, use_container_width=True)

kind = "unemployment" if choice and choice.startswith("Unemployment") else "inflation"
use = outputs.our_lambda() if lam == LAM else lam
paths = outputs.spring(kind, use)
gap_col, gap_title = ("x", "Inflation above target (pts)") if kind == "inflation" else \
                     ("n", "Unemployment above natural rate (pts)")
gaps = {k: paths[k][gap_col].to_numpy() for k in ("ours", "taylor")}
rates = {k: paths[k]["i"].to_numpy() for k in ("ours", "taylor")}
back = {k: back_on_target(gaps[k]) for k in gaps}
fmt = lambda q: f"{q}" if q is not None else f"{outputs.SPRING_QUARTERS}+"  # noqa: E731
overshoot = {k: max(0.0, -gaps[k].min()) for k in gaps}   # both shocks start the gap at +1

ui.stats([
    (f"{fmt(back['ours'])} quarters", "Back on target", f"Taylor rule: {fmt(back['taylor'])} quarters", "ours"),
    (f"{overshoot['ours']:.2f} pts", "Overshoot past target", f"Taylor rule: {overshoot['taylor']:.2f} pts", "ours"),
    (f"{np.abs(rates['ours']).max():.1f} pts", "Biggest rate move", f"Taylor rule: {np.abs(rates['taylor']).max():.1f} pts",
     "ours"),
])

quarters = np.arange(outputs.SPRING_QUARTERS + 1)
with st.container(key="chart"):
    fig = charts.chart([
        charts.Panel(gap_title, gaps, ref=(0, "Target")),
        charts.Panel("Interest rate above neutral (pts)", rates, ref=(0, "Neutral")),
    ], quarters, x_title="Quarters after the shock", height=500, frame_ms=55,
        labels=[f"Quarter {q}" for q in quarters])
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"spring_{kind}_{lam}")

phi_pi, phi_n = paths["gains"]
ui.explain(
    ["Left: how far the economy is from target. Right: what each rule does with interest rates.",
     "Orange, our rule: raises rates sharply straight away, then eases as the gap closes.",
     "Green, the Taylor rule: moves 10% of the way each quarter, so the gap grows at first. It then keeps "
     "rates high too long, and the economy swings past target.",
     f"Drag the speed slider: faster settings close the gap sooner but need bigger rate moves (now "
     f"{phi_pi:.2f} on inflation, {phi_n:.2f} on unemployment). Big moves risk hitting zero rates in a "
     f"recession, so we chose {LAM:.2f} to balance speed against that risk."],
    [("What does 'critically damped' mean?",
      "Think of a door closer: the fastest way back without swinging past. Every setting of the slider is "
      "critically damped; the slider only changes how fast."),
     ("Is this real data?",
      "No. It is the model economy estimated on 1960–77 data with one shock, so the behaviour is easy to see. "
      "Step 4 tests the rule on history.")],
)
ui.pager(2)
