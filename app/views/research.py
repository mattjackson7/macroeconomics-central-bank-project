"""Research: historical validation and fiscal analysis."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui
from ui import theme as t

ui.hero("Research", ["Historical validation", "Fiscal analysis"], compact=True)

debt, episodes = outputs.debt_paths(), outputs.realtime_episodes()
if debt is None or not episodes:
    ui.stub(
        "What the model would have recommended in 2008, 2020 and 2022 using only the data available at "
        "the time, and how policy choices affect federal debt and interest costs.",
        [
            ("Real-time data vintages", '<code class="path">data/raw/vintages/</code> · loaded'),
            ("Debt and interest cost", '<code class="path">models/debt.py</code>'),
        ],
    )
    st.stop()

PLOT = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
left, right = st.columns([2.15, 1])

with left, st.container(key="chart_panel"):
    ui.section_head("Federal debt held by the public, % of GDP", "1996–2026 replay · exogenous shocks")
    fig = charts.lines([("Actual history", debt["history"], t.MUTED, "solid"),
                        ("Estimated Taylor rule", debt["taylor"], t.POLICY, "solid"),
                        ("Our rule", debt["our_rule"], t.MODEL, "solid")], height=440, decimals=1)
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOT)

with right, st.container(key="policy_panel"):
    end = debt["history"].index[-1]
    ui.card("With the data at the time", "Our rule's recommendation", [
        ("Episode", "Real-time data", [
            (f"{e['label']} · {ui.quarter(e['quarter'])}", ui.pct(e["realtime"]),
             f"Actual fed funds {e['actual']:.2f}% · with today's revised data {e['revised']:.2f}%")
            for e in episodes]),
        ("Debt", f"{end.year}, % of GDP", [
            ("Actual", f"{debt['history'].iloc[-1]:.0f}%", ""),
            ("Our rule", f"{debt['our_rule'].dropna().iloc[-1]:.0f}%", ""),
            ("Estimated Taylor rule", f"{debt['taylor'].dropna().iloc[-1]:.0f}%", ""),
        ]),
    ])

ui.html("""<div class="sources"><b>Notes:</b> Real-time figures use the inflation, unemployment and GDP data as
published on 16 Dec 2008, 15 Mar 2020 and 16 Mar 2022 (ALFRED vintages). Debt: same deficits before interest, as a
share of GDP, as in history; interest on the debt reprices toward each rule's policy rate as the debt matures, and
nominal GDP follows each rule's inflation and output. Both rules end with more debt than history mainly because they
keep rates near neutral through the 2010s, when the actual Fed held them near zero. Deficits do not respond to
the economy, and interest the Fed pays on reserves created by QE is not modelled.</div>""")
