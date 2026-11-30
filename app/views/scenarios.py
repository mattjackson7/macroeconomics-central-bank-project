"""Scenarios: shock simulations under the proposed rule."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui
from ui import theme as t

ui.hero("Scenarios", ["Shock simulations"], compact=True)

if outputs.scenario("since1996_events") is None:
    ui.stub(
        "How the economy and the recommended policy respond to supply, demand and financial shocks, "
        "compared with the Taylor rule's response to the same shock.",
        [
            ("Rule simulation", '<code class="path">models/sho_rule.py</code> · <code class="path">simulate()</code>'),
            ("Economy's response", '<code class="path">models/var_model.py</code>'),
        ],
    )
    st.stop()

PLOT = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
labels = {"since1996_events": "Since 1996", "since1996_none": "No shocks", "1970s_oil": "1970s oil"}
left, right = st.columns([2.15, 1])

with left, st.container(key="chart_panel"):
    head, ctrl = st.columns([2.2, 1.8], vertical_alignment="top")
    with head:
        ui.section_head("Core PCE inflation")
    with ctrl, st.container(key="range"):
        key = st.segmented_control("Scenario", list(labels), format_func=labels.get, default="since1996_events",
                                   key="scenario", label_visibility="collapsed") or "since1996_events"
    s = outputs.scenario(key)
    paths = s["paths"]

    def traces(col: str) -> list:
        """Takes a column name. Returns the history, Taylor rule and our rule traces for it."""
        return [("Actual history (all shocks)", paths["history"][col], t.MUTED, "solid"),
                ("Estimated Taylor rule", paths["taylor"][col], t.POLICY, "solid"),
                ("Our rule", paths["our_rule"][col], t.MODEL, "solid")]

    st.plotly_chart(charts.lines(traces("infl"), height=420, target=2.0, windows=s["windows"]),
                    width="stretch", theme=None, config=PLOT)

with right, st.container(key="policy_panel"):
    sc = s["scores"]
    ui.card("Scoreboard", s["label"], [
        ("Dual-mandate miss", "Lower is better", [
            ("Our rule", f"{sc['our_rule']['miss']:.0f}", ""),
            ("Estimated Taylor rule", f"{sc['taylor']['miss']:.0f}", ""),
            ("Actual history", f"{sc['history']['miss']:.0f}", "History includes every shock, so it is shown for reference"),
        ]),
        ("Typical miss", "Our rule · Taylor", [
            ("Inflation", f"{sc['our_rule']['infl_rms']:.2f} · {sc['taylor']['infl_rms']:.2f}", "Points from 2%"),
            ("Unemployment", f"{sc['our_rule']['ugap_rms']:.2f} · {sc['taylor']['ugap_rms']:.2f}",
             "Points from the natural rate"),
        ]),
        ("Zero lower bound", "Our rule · Taylor", [
            ("Quarters at zero", f"{sc['our_rule']['zlb']} · {sc['taylor']['zlb']}", ""),
            ("Peak QE", f"{sc['our_rule']['peak_qe']:.0f}% · {sc['taylor']['peak_qe']:.0f}%", "Of GDP"),
        ]),
    ])

a, b = st.columns(2)
for col, var, title in [(a, "unrate", "Unemployment rate"), (b, "rate", "Policy rate")]:
    with col:
        ui.section_head(title, s["label"])
        st.plotly_chart(charts.lines(traces(var), height=320, windows=s["windows"], decimals=2),
                        width="stretch", theme=None, config=PLOT)

rob = outputs.robustness()
if rob is not None:
    ui.section_head("Robustness", "If our model of the economy is wrong · 1996–2026, exogenous shocks")
    wins = int(rob["sho_better_all_weights"].sum())
    ui.card("Loss by scenario", f"Our rule wins {wins} of {len(rob)}", [
        ("Scenario", "Our rule · Taylor", [(r["scenario"], f"{r['sho_loss_w1.0']:.1f} · {r['taylor_loss_w1.0']:.1f}", "")
                                           for _, r in rob.iterrows()]),
    ])

ui.html("""<div class="sources"><b>Method:</b> Each quarter's shocks are backed out of the data with the model
estimated on 1960–77; replaying the Fed's actual decisions reproduces history exactly. Each rule then starts from
the actual economy and faces only shocks the Fed did not cause (shaded): the 2008–09 financial crisis, the 2020
pandemic and the 2021–22 supply and energy shock, or the 1973–74 and 1979–80 oil shocks. Both rules use asset
purchases at the zero lower bound. The dual-mandate miss adds up (inflation gap)² + (unemployment gap)² over
the period. Robustness reruns the 1996–2026 replay in economies different from the one our rule was designed for;
loss is the average quarterly miss.</div>""")
