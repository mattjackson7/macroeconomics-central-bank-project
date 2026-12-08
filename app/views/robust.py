"""Step 5: does it hold up if our model is wrong (slide 14), and what does it cost (slide 15)?"""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

part = st.session_state.get("robust_part") or "Stress tests"
priority = st.session_state.get("stress_priority") or "Balanced"
s = outputs.stress_tests(outputs.PRIORITIES[priority])
wins = int((s["ours"] < s["taylor"]).sum())
c = outputs.costs()

if part == "Stress tests":
    ui.header(5, "Does it still work if our model is wrong?",
              f"We changed the model's key assumptions {len(s)} ways and replayed 1996–2026 each time. "
              f"Our rule beat the Taylor rule in <b>{wins} of {len(s)}</b>.")
else:
    ui.header(5, "What does it cost?",
              "Acting decisively has side effects: far more bond buying in a crisis, and higher government "
              "borrowing costs.")

with st.container(key="controls"):
    a, b, d = st.columns([2.2, 3, 2.6])
    with a:
        st.segmented_control("Show", ["Stress tests", "Costs and limits"], default="Stress tests", key="robust_part")
    if part == "Stress tests":
        with b:
            st.segmented_control("How much jobs count in the score", list(outputs.PRIORITIES), default="Balanced",
                                 key="stress_priority")
        with d:
            which = st.segmented_control("Tests", ["The six on our slide", f"All {len(s)}"],
                                         default="The six on our slide", key="stress_rows")
    else:
        with b:
            view = st.segmented_control("Chart", ["Bond holdings (QE)", "Public debt"], default="Bond holdings (QE)",
                                        key="cost_view")

if part == "Stress tests":
    ui.stats([
        (f"{wins}/{len(s)}", "Tests won", f"Scored '{priority}'", "good" if wins == len(s) else ""),
        (f"{s['ours'].min():.1f}–{s['ours'].max():.1f}", f"{ui.swatch('ours')}Our rule's loss", "A narrow range", "ours"),
        (f"{s['taylor'].min():.1f}–{s['taylor'].max():.1f}", f"{ui.swatch('taylor')}Taylor rule's loss",
         "Breaks down in some economies", ""),
    ], compact=True)
    rows = s if which and which.startswith("All") else s[s["on_slide"]]
    with st.container(key="chart"):
        fig = charts.pairs(rows["label"].tolist(), rows["taylor"].tolist(), rows["ours"].tolist(),
                           x_title="Average loss per quarter (log scale; lower is better)")
        st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"stress_{priority}_{len(rows)}")
    by = s.set_index("label")
    base, steep = by.loc["Baseline economy"], by.loc["Phillips curve twice as steep"]
    ui.explain(
        ["Each row changes one thing about how the economy works, then replays 1996–2026 under both rules. "
         "The grey bar is how much better our rule does.",
         "Our rule's loss barely moves: it responds firmly to both gaps, so even when the economy behaves "
         "differently from our estimates the gaps still close without big swings.",
         f"A steeper Phillips curve (inflation reacts more to unemployment) makes the Taylor rule's swings explode: "
         f"its loss goes from {base.taylor:.1f} to {steep.taylor:.0f}. Ours goes from {base.ours:.1f} to {steep.ours:.1f}."],
        [("What does 'Real-time economic data' mean?",
          "Both rules only see the numbers as first published, before revisions (from the St. Louis Fed's ALFRED "
          "archive). Our rule still wins."),
         ("Why does capping QE hurt the Taylor rule so much?",
          f"It gets stuck at zero rates more often ({base.zlb_taylor} quarters vs {base.zlb_ours} for ours), so it "
          "leans harder on bond buying. Capped, it runs out of ammunition.")],
    )
else:
    ui.stats([
        (f"{c['qe_ours']:.0f}%", "Peak bond holdings (QE) / GDP", f"Our rule. The Fed's actual peak: {c['qe_history']:.0f}%",
         "bad"),
        (f"{c['debt_ours']:.0f}%", "Public debt / GDP in 2026", f"Our rule. Taylor rule: {c['debt_taylor']:.0f}%. "
         f"Actual: {c['debt_history']:.0f}%", "bad"),
    ], compact=True)
    col, title = ("debt", "Public debt (% of GDP)") if view == "Public debt" else \
                 ("qe", "Bonds bought to push rates below zero (% of GDP)")
    f = c[col].dropna(how="all")
    with st.container(key="chart"):
        fig = charts.chart([charts.Panel(title, {k: f[k].to_numpy() for k in ("ours", "taylor", "history")},
                                         suffix="%", decimals=0)],
                           f.index, row_height=260, tips=True, frame_ms=45, labels=[f"{d:%Y} Q{d.quarter}" for d in f.index],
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
          "It is far beyond anything tried, which is why we flag it. Capping QE at the Fed's largest (the stress "
          "tests) still leaves our rule ahead of the Taylor rule.")],
    )
ui.pager(5)
