"""Policy: the model's rate and balance-sheet recommendations against benchmarks."""

import pandas as pd
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui
from ui import theme as t

ui.hero("Policy", ["Rate rule", "Balance sheet", "Benchmarks"], compact=True)

hist, p, shock = outputs.policy_history(), outputs.rule_settings(), outputs.one_shock()
if hist is None or p is None or shock is None:
    ui.stub(
        "The recommended policy rate and balance-sheet stance, the reasoning behind them, and how they "
        "compare with the Taylor rule and the FOMC's actual decisions over time.",
        [
            ("Proposed rate rule", '<code class="path">models/sho_rule.py</code>'),
            ("Taylor rule benchmark", '<code class="path">models/taylor.py</code>'),
            ("QE / QT rule", '<code class="path">models/balance_sheet.py</code>'),
        ],
    )
    st.stop()

PLOT = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
RANGES = {"10Y": 10, "25Y": 25, "All": None}
left, right = st.columns([2.15, 1])

with left, st.container(key="chart_panel"):
    head, ctrl = st.columns([2.6, 1.4], vertical_alignment="top")
    with head:
        ui.section_head("Policy rate by rule", "Quarterly")
    with ctrl:
        choice = st.segmented_control("Range", list(RANGES), default="All", key="range",
                                      label_visibility="collapsed") or "All"
    years = RANGES[choice]
    h = hist[hist.index >= hist.index[-1] - pd.DateOffset(years=years)] if years else hist
    fig = charts.lines([("Actual fed funds rate", h["actual"], t.POLICY, "solid"),
                        ("Estimated Taylor rule (long-run target)", h["taylor"], t.POLICY, "dash"),
                        ("Our rule", h["our_rule"], t.MODEL, "dot")], height=440, decimals=2)
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOT)

with right, st.container(key="policy_panel"):
    ui.card("Our rule", "How it sets the rate", [
        ("Response", "Per point", [
            ("Inflation", f"+{1 + p['phi_pi']:.2f}", "Policy rate change per point of inflation"),
            ("Unemployment gap", f"−{p['phi_n']:.2f}", "Per point of unemployment above its natural rate"),
        ]),
        ("Speed", "Spring model", [
            ("Gap left each quarter", f"{p['lam']:.3f}",
             f"Closes about {100 * (1 - p['lam']):.0f}% of both gaps a quarter, without overshooting"),
            ("Zero-rate risk", ui.pct(100 * p["p_zlb"], 1), "Share of quarters it would want a rate below zero"),
        ]),
        ("Economy", "Estimated, 1960–77", [
            ("Phillips curve slope", f"{p['h']:.3f}", "Fall in inflation per point of unemployment gap, per quarter"),
            ("Rate effect on unemployment", f"{p['g']:.3f}", "Per point of real rate above neutral, per quarter"),
            ("Neutral real rate", ui.pct(p["r_star"]), "NY Fed Holston–Laubach–Williams, latest"),
        ]),
    ])

ui.section_head("One shock, nothing else", "Inflation 1 point above target, then no further shocks")
a, b = st.columns(2)
for col, var, title in [(a, "x", "Inflation gap, points"), (b, "i", "Policy rate vs neutral, points")]:
    with col:
        ui.section_head(title)
        fig = charts.lines([("Estimated Taylor rule", shock["taylor"][var], t.POLICY, "solid"),
                            ("Our rule", shock["our_rule"][var], t.MODEL, "solid")],
                           height=300, suffix="", x_title="Quarters after the shock", decimals=2)
        st.plotly_chart(fig, width="stretch", theme=None, config=PLOT)

ui.html("""<div class="sources"><b>Notes:</b> Our rule sets the real interest rate from the inflation and
unemployment gaps so that both return to target as fast as possible without overshooting, like a well-damped
spring. The estimated Taylor rule is a regression on the Fed's past decisions (models/taylor.py); the line above
is its long-run target without smoothing. Each rule is applied to that quarter's actual data, so the chart does
not show how the economy would have responded; the Scenarios page does.</div>""")
