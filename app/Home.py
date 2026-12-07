"""Dashboard entry point: page config, the top bar and tabs, then the selected page.

Run from the repo root with:  streamlit run app/Home.py
Add ?present=1 to the URL for larger type on a projector.
"""

import streamlit as st

from core import outputs, series
from ui import components as ui

st.set_page_config(page_title="Model Fed · rule-based policy model", page_icon=":material/show_chart:",
                   layout="wide", initial_sidebar_state="collapsed")

PAGES = [
    st.Page("views/decision.py", title="Today's decision", url_path="decision", default=True),
    st.Page("views/shock_lab.py", title="Shock lab", url_path="lab"),
    st.Page("views/history.py", title="Would we have beaten the Fed?", url_path="history"),
    st.Page("views/debt_dollar.py", title="Debt & the dollar", url_path="debt-dollar"),
    st.Page("views/methods.py", title="How the bank works", url_path="methods"),
]
current = st.navigation(PAGES, position="hidden")

present = st.query_params.get("present") in ("1", "true")
ui.inject_css(present)

d = outputs.decision()
infl = series.latest_of(series.core_pce_yoy(), series.CORE_PCE_YOY)
un = series.latest("UNRATE")
eff = series.latest("FEDFUNDS")

with st.container(key="topbar"):
    ui.topbar([
        ("Core PCE", f"{infl.value:.1f}%", ""),
        ("Unemployment", f"{un.value:.1f}%", ""),
        ("Fed funds", f"{eff.value:.2f}%", "fed"),
        ("Our target", f"{d.target:.2f}%", "ours"),
        ("Data to", ui.month(max(infl.date, un.date)), ""),
    ])
    with st.container(key="tabs"):
        cols = st.columns(len(PAGES))
        for i, (col, page) in enumerate(zip(cols, PAGES)):
            with col, st.container(key=f"tab_{i}"):
                st.page_link(page, label=page.title)
    ui.mark_active(f"tab_{next(i for i, p in enumerate(PAGES) if p.title == current.title)}")

current.run()
