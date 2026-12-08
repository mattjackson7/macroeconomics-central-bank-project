"""Step 2: why our rule wins, told in five moments. One shock, nothing else; Next reveals the next moment."""

import numpy as np
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

KINDS = {label: key for key, (label, _, _) in outputs.STORY_SHOCKS.items()}
st.session_state.setdefault("beat", 0)


def go(step: int) -> None:
    """Takes +1 or -1. Moves the story forward or back."""
    st.session_state.beat = max(0, st.session_state.beat + step)


def restart() -> None:
    """Back to the first moment."""
    st.session_state.beat = 0


def new_shock() -> None:
    """A different shock: start its story from the top (clicking the chosen shock again keeps it)."""
    if st.session_state.story_shock is None:
        st.session_state.story_shock = st.session_state.get("story_last", "Inflation too high")
    st.session_state.story_last = st.session_state.story_shock
    restart()


ui.header(2, "Why our rule wins",
          "One shock, nothing else. Click <b>Next</b> to walk through what each rule does, moment by moment.")

st.session_state.setdefault("story_shock", "Inflation too high")
kind = KINDS[st.session_state.story_shock or "Inflation too high"]
beats = outputs.story(kind)
i = min(st.session_state.beat, len(beats) - 1)
beat = beats[i]
paths = outputs.spring(kind)

left, right = st.columns([1, 2], gap="medium")
with left, st.container(key="story"):
    st.pills("The shock", list(KINDS), key="story_shock", on_change=new_shock)
    dots = "".join(f'<span class="{"on" if j <= i else ""}"></span>' for j in range(len(beats)))
    ui.html(f'<div class="beat-dots">{dots}</div><div class="beat-n">Moment {i + 1} of {len(beats)}'
            f'{"" if beat["q"] == 0 else f" · quarter {beat["q"]}"}</div>'
            f'<div class="beat-title">{beat["title"]}</div><div class="beat-text">{beat["text"]}</div>')
    q = beat["q"]
    rows = []
    for k in ("ours", "taylor"):
        rate = paths[k]["i"].to_numpy()
        move = rate[q] - (rate[q - 1] if q else 0.0)
        action = "Raise" if move >= 0.05 else "Cut" if move <= -0.05 else "Hold"
        rows.append((k, action, f"{ui.pts(move)} this quarter · rate {ui.pts(rate[q], 1)} vs neutral"))
    ui.calls(rows)
    back, nxt = st.columns(2)
    back.button("Back", on_click=go, args=(-1,), disabled=i == 0, use_container_width=True, icon=":material/arrow_back:")
    if i < len(beats) - 1:
        nxt.button("Next", on_click=go, args=(1,), type="primary", use_container_width=True,
                   icon=":material/arrow_forward:")
    else:
        nxt.button("Start over", on_click=restart, type="primary", use_container_width=True,
                   icon=":material/replay:")

with right, st.container(key="chart"):
    both = ("ours", "taylor")
    fig = charts.chart([
        charts.Panel("Inflation vs 2% target (pts)", {k: paths[k]["x"].to_numpy() for k in both}, ref=(0, "Target")),
        charts.Panel("Unemployment vs natural rate (pts)", {k: paths[k]["n"].to_numpy() for k in both}, ref=(0, "Target")),
        charts.Panel("Interest rate vs neutral (pts)", {k: paths[k]["i"].to_numpy() for k in both}, ref=(0, "Neutral")),
    ], np.arange(outputs.STORY_QUARTERS + 1), x_title="Quarters after the shock", row_height=118, reveal=beat["q"])
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"story_{kind}_{i}")

g = paths["gains"]
ui.explain(
    ["Each chart stacks both rules on the same axes. The dotted line marks the moment in the story.",
     f"Our rule: rate = neutral + inflation + {g[0]:.2f} × (inflation gap) − {g[1]:.2f} × (unemployment gap). "
     "It is designed like a door closer, so each gap shrinks to about 88% of itself every quarter (λ = 0.88): "
     "fast, and without swinging past target.",
     "The Taylor rule is the formula that best fits the Fed since 1985. It puts 90% weight on last quarter's "
     "rate, so it moves slowly, falls behind, and then overshoots.",
     "This is the model economy estimated on 1960–77 data. Steps 3 and 4 test the rule on many shocks and on history."],
    [("Why not move even faster?",
      "Faster means bigger rate swings, and in a recession that risks hitting zero rates. 0.88 balances speed "
      "against that risk."),
     ("Isn't a 2-point move in one quarter unrealistic?",
      "The rule's point is timing. Step 3 has a 'realistic pace' switch that caps moves at 0.5 points per meeting; "
      "our rule still does better.")],
)
ui.pager(2)
