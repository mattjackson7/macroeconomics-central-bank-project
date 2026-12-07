"""Step 6: what acting decisively costs, and what the model leaves out (the deck's slides 15 and 17)."""

import streamlit as st

from core import outputs
from ui import components as ui

c = outputs.tradeoffs()

ui.header(6, "What does it cost?",
          "Acting decisively has side effects: much more bond buying in a crisis, and higher government "
          "borrowing costs.")

ui.stats([
    (f"{c['qe_ours']:.0f}%", "Peak bond holdings (QE) / GDP", f"Our rule, 1996–2026 replay. Fed's actual peak: "
     f"{c['qe_history']:.0f}%", "ours"),
    (f"{c['debt_ours']:.0f}%", "Public debt / GDP in 2026", f"Our rule, 1996–2026 replay. Actual: "
     f"{c['debt_history']:.0f}%", "ours"),
])

left, right = st.columns(2, gap="large")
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
    ["QE: when the rule wants rates below zero, it buys bonds instead. Its decisive response in 2008 and "
     "2020 means far more bond buying than the Fed actually did.",
     "Debt: both rules keep rates higher on average than the Fed did, so interest costs, and debt, grow faster."],
    [("Why is debt so much higher than history?",
      f"Mostly because of the replay, not our rule: the Taylor rule ends at {c['debt_taylor']:.0f}%. Both rules "
      "keep rates higher on average than the Fed did, which raises interest costs on the debt."),
     (f"Is {c['qe_ours']:.0f}% of GDP in QE realistic?",
      "It is far beyond anything tried, which is why we flag it. Capping QE at the Fed's largest (step 5) "
      "still leaves our rule ahead of the Taylor rule.")],
)
ui.pager(6)
