"""Step 1: what our rule says today, built up as a sum, with sliders to try other numbers."""

import streamlit as st

from core import outputs
from ui import components as ui

data_infl, data_un = outputs.today()["data"]
DEFAULTS = {"what_infl": round(data_infl, 1), "what_un": round(data_un, 1)}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)


def reset() -> None:
    """Puts both sliders back on the latest data."""
    st.session_state.update(DEFAULTS)


# Sliders snap to 0.1; while they sit on the latest data, use the exact numbers
infl = data_infl if st.session_state.what_infl == DEFAULTS["what_infl"] else st.session_state.what_infl
unrate = data_un if st.session_state.what_un == DEFAULTS["what_un"] else st.session_state.what_un
what_if = (infl, unrate) != (data_infl, data_un)
t = outputs.today(infl, unrate)
quarter = f"Q{t['as_of'].quarter} {t['as_of'].year}"
ours = max(t["ours"], 0.0)

ui.header(1, "What would our central bank do today?",
          f"On the latest data our rule sets rates at <b>{outputs.today()['ours']:.1f}%</b>, well above the Fed's "
          f"{t['fed']:.1f}%. Move the sliders to see how it reacts to other numbers.")

ui.stats([
    (f"{ours:.1f}%", "Our rule", "With your numbers" if what_if else f"On {quarter} data", "ours"),
    (f"{t['fed']:.1f}%", "The Fed", f"Actual federal funds rate, {quarter}", ""),
    (f"{t['taylor']:.1f}%", "Estimated Taylor rule", "Next quarter; it moves 10% of the way each quarter", ""),
])

with st.container(key="controls"):
    a, b, c = st.columns([5, 5, 1.6], vertical_alignment="bottom")
    with a:
        st.slider("Inflation (core PCE, %)", 0.0, 8.0, step=0.1, key="what_infl",
                  help="Target is 2%")
    with b:
        st.slider("Unemployment (%)", 2.5, 10.0, step=0.1, key="what_un",
                  help=f"Natural rate is {t['u_star']:.1f}%")
    with c:
        st.button("Back to today", on_click=reset, disabled=not what_if, use_container_width=True)

ui.total_of(t["parts"], ("Our rule", ours, "the rate it sets"))
if t["ours"] < 0:
    ui.note(f"The formula gives {t['ours']:.1f}%. Rates can't go below zero, so the rule buys bonds (QE) "
            "to deliver the rest.")
else:
    ui.note(f"Latest data: core PCE inflation {data_infl:.1f}%, unemployment {data_un:.1f}% (natural rate "
            f"{t['u_star']:.1f}%), {quarter} averages. Neutral rate from the New York Fed.")

ui.explain(
    ["The four boxes are our rule from the slides: rate = neutral rate + inflation + 0.90 × (inflation − 2) "
     "− 2.33 × (unemployment − natural rate).",
     "Try inflation at 2% and unemployment at its natural rate: the rule lands on the neutral rate plus 2%, "
     "neither pushing nor holding back the economy.",
     "The Taylor rule is the formula that best fits how the Fed has set rates since 1985. It moves slowly, "
     "so it changes far less when you move the sliders."],
    [("Why is your rule so much higher than the Fed?",
      f"Inflation ({data_infl:.1f}%) has been above 2% since {t['above_since'].year}, and unemployment "
      f"({data_un:.1f}%) is below its natural rate ({t['u_star']:.1f}%). Both say tighten. The Taylor rule agrees "
      "on the direction; it just moves slowly."),
     ("Would you really raise rates by two points at once?",
      "That is where the rule says rates should be. A real central bank would get there over several "
      "meetings: step 3 has a 'realistic pace' switch that caps moves at 0.5 points per meeting.")],
)
ui.pager(1)
