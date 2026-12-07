"""Step 1: the call our rule makes today, why, and how it changes if the numbers change."""

import streamlit as st

from core import outputs
from ui import components as ui

data_infl, data_un = outputs.today()["data"]
DEFAULTS = {"what_infl": round(data_infl, 1), "what_un": round(data_un, 1)}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def reset() -> None:
    """Puts both inputs back on the latest data."""
    st.session_state.update(DEFAULTS)


def reason(x: float, n: float) -> str:
    """Takes the inflation gap and the unemployment gap (points). Returns one sentence on which way they push."""
    infl = ("on target" if abs(x) < 0.05 else
            f"{abs(x):.1f} {'points above' if x > 0 else 'points below'} the 2% target")
    jobs = ("at its natural rate" if abs(n) < 0.05 else
            f"{abs(n):.1f} {'points above' if n > 0 else 'points below'} its natural rate")
    up_i, up_n = x > 0.05, n < -0.05          # high inflation and low unemployment both call for higher rates
    down_i, down_n = x < -0.05, n > 0.05
    if (up_i or down_i) and (up_n or down_n) and up_i != up_n:
        verdict = "The two pull in opposite directions; the rule weighs both."
    elif up_i or up_n:
        verdict = "Both point to higher rates." if up_i and up_n else "That points to higher rates."
    elif down_i or down_n:
        verdict = "Both point to lower rates." if down_i and down_n else "That points to lower rates."
    else:
        verdict = "The economy is balanced, so the rule sits at neutral."
    return f"Inflation is {infl} and unemployment is {jobs}. {verdict}"


# Sliders snap to 0.1; while they sit on the latest data, use the exact numbers
infl = data_infl if st.session_state.what_infl == DEFAULTS["what_infl"] else st.session_state.what_infl
unrate = data_un if st.session_state.what_un == DEFAULTS["what_un"] else st.session_state.what_un
what_if = (infl, unrate) != (data_infl, data_un)
t = outputs.today(infl, unrate)
latest = outputs.today()
quarter = f"Q{t['as_of'].quarter} {t['as_of'].year}"
ours = max(t["ours"], 0.0)
neutral = t["parts"][0][1] + outputs.PI_STAR
d = outputs.decision(t["ours"], t["fed"])
x, n = infl - outputs.PI_STAR, unrate - t["u_star"]

first = outputs.decision(latest["ours"], latest["fed"])
ui.header(1, "What would our central bank do today?",
          f"On the latest data our rule says <b>{first['action'].lower()}</b>: its rate is "
          f"{latest['ours']:.1f}%, against the Fed's {t['fed']:.1f}%. Change the inputs on the right and watch "
          "the call change.")

left, right = st.columns([1.45, 1], gap="medium")
with left, st.container(key="decision"):
    ui.decision(d, quarter="your inputs" if what_if else quarter, target=ours, current=t["fed"])
    ui.html(f'<div class="dec-why">{reason(x, n)}</div>')
    ui.bars([("Our rule", ours, "ours"), ("Taylor rule", t["taylor"], "taylor"), ("The Fed today", t["fed"], "history")],
            mark=(neutral, "Neutral"))

with right, st.container(key="inputs"):
    ui.html(ui.panel_head("Inputs", "Edited" if what_if else f"{quarter} data"))
    st.slider("Inflation (core PCE, %)", 0.0, 8.0, step=0.1, key="what_infl")
    ui.html(f'<div class="reading-sub">Target 2.0% · gap <span class="{"up" if x > 0.05 else ""}">'
            f'{ui.pts(x, 1)}</span> pts</div>')
    st.slider("Unemployment (%)", 2.5, 10.0, step=0.1, key="what_un")
    ui.html(f'<div class="reading-sub">Natural rate {t["u_star"]:.1f}% · gap {ui.pts(n, 1)} pts</div>')
    st.button("Back to the latest data", on_click=reset, disabled=not what_if, use_container_width=True,
              icon=":material/restart_alt:")
    ui.html(f'<div class="note">Latest: core PCE inflation {data_infl:.2f}%, unemployment {data_un:.2f}%, '
            f'{quarter} averages. Fed: effective funds rate. Neutral rate: New York Fed.</div>')

with st.container(key="sum"):
    ui.html(ui.panel_head(f"How our rule gets to {ours:.2f}%",
                          "rate = neutral + inflation + 0.90 × inflation gap − 2.33 × jobs gap"))
    ui.total_of(t["parts"], ("Our rule", ours, "the rate it sets"))
    if t["ours"] < 0:
        ui.note(f"The formula gives {t['ours']:.1f}%. Rates can't go below zero, so the rule buys bonds (QE) "
                "to deliver the rest.")

ui.explain(
    ["The big word is what our rule tells the next meeting. It moves at most half a point per meeting, so a "
     "large gap takes several meetings to close.",
     "The bars put the three rates on one scale. The dashed line is neutral: the rate when inflation is at 2% "
     "and unemployment at its natural rate.",
     "The four boxes are our rule from the slides, added up. Try inflation at 2% and unemployment at its "
     "natural rate: the call becomes a cut, toward neutral.",
     "The Taylor rule is the formula that best fits how the Fed has set rates since 1985. It moves slowly, so "
     "it barely changes when you move the inputs."],
    [("Why is your rule so much higher than the Fed?",
      f"Inflation ({data_infl:.1f}%) has been above 2% since {t['above_since'].year}, and unemployment "
      f"({data_un:.1f}%) is below its natural rate ({t['u_star']:.1f}%). Both say tighten. The Taylor rule agrees "
      "on the direction; it just moves slowly."),
     ("Would you really raise rates by two points?",
      f"Not at once. The call is +0.5 at the next meeting, reaching {latest['ours']:.1f}% over about "
      f"{first['meetings']} meetings. Step 3 has a 'realistic pace' switch that runs the whole simulation that way.")],
)
ui.pager(1)
