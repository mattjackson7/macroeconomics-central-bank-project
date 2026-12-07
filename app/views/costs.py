"""Step 6: what acting decisively costs, and what the model leaves out (the deck's slides 15 and 17)."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

c = outputs.costs()

ui.header(6, "What does it cost?",
          "Acting decisively has side effects: much more bond buying in a crisis, and higher government "
          "borrowing costs.")

ui.stats([
    (f"{c['qe_ours']:.0f}%", "Peak bond holdings (QE) / GDP", f"Our rule. The Fed's actual peak: {c['qe_history']:.0f}%",
     "ours"),
    (f"{c['debt_ours']:.0f}%", "Public debt / GDP in 2026", f"Our rule. Taylor rule: {c['debt_taylor']:.0f}%. "
     f"Actual: {c['debt_history']:.0f}%", "ours"),
])

with st.container(key="chart"):
    view = st.segmented_control("Show", ["Bond holdings (QE)", "Public debt"], default="Bond holdings (QE)",
                                key="cost_view", label_visibility="collapsed")
    col, title = ("debt", "Public debt (% of GDP)") if view == "Public debt" else \
                 ("qe", "Bonds bought to push rates below zero (% of GDP)")
    f = c[col].dropna(how="all")
    fig = charts.chart([charts.Panel(title, {k: f[k].to_numpy() for k in ("ours", "taylor", "history")}, suffix="%",
                                     decimals=0)],
                       f.index, height=480, tips=True, frame_ms=45, labels=[f"{d:%Y} Q{d.quarter}" for d in f.index],
                       shades=outputs.replay("1996–2026")["shades"])
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"cost_{col}")

left, right = st.columns(2, gap="medium")
with left:
    ui.html("""<div class="list"><h3>Model limitations</h3><ul>
<li>No explicit expectations channel: today's inflation stands in for expected inflation</li>
<li>Long-run effects of interest rates may be overstated</li>
<li>The effect of QE is uncertain, and the VAR sample is small</li></ul></div>""")
with right:
    ui.html("""<div class="list"><h3>Financial and international effects</h3><ul>
<li>Higher rates raise the government's borrowing costs</li>
<li>Higher yields lower the value of bonds banks and investors already hold</li>
<li>Rate differences move the dollar and capital flows abroad</li></ul></div>""")

ui.callout("A policy benchmark, not a replacement: a systematic rule can guide and check the Fed's judgement.")

ui.explain(
    ["QE: when a rule wants rates below zero, it buys bonds instead. Both rules respond to 2008 and 2020 far "
     "more forcefully than the Fed did, so they buy far more bonds.",
     "Debt: both rules keep rates higher on average than the Fed did, so interest costs, and debt, grow faster."],
    [("Why is debt so much higher than history?",
      f"Mostly because of the replay, not our rule: the Taylor rule ends at {c['debt_taylor']:.0f}%. Both rules "
      "keep rates higher on average than the Fed did, which raises interest costs on the debt."),
     (f"Is {c['qe_ours']:.0f}% of GDP in QE realistic?",
      "It is far beyond anything tried, which is why we flag it. Capping QE at the Fed's largest (step 5) "
      "still leaves our rule ahead of the Taylor rule.")],
)
ui.pager(6)
