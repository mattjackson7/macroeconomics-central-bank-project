"""Dashboard entry point: page config, navigation shell, then the selected page.

Run with:  streamlit run app/Home.py
"""

import streamlit as st

from core import series
from ui import components as ui

st.set_page_config(page_title="Federal Reserve Policy Model", page_icon=":material/account_balance:",
                   layout="wide", initial_sidebar_state="auto")

PAGES = [
    st.Page("views/overview.py", title="Overview", icon=":material/monitoring:", default=True),
    st.Page("views/policy.py", title="Policy", icon=":material/tune:"),
    st.Page("views/forecasts.py", title="Forecasts", icon=":material/bar_chart:"),
    st.Page("views/scenarios.py", title="Scenarios", icon=":material/layers:"),
    st.Page("views/research.py", title="Research", icon=":material/menu_book:"),
]
current = st.navigation(PAGES, position="hidden")

ui.inject_css()
with st.sidebar:
    ui.brand()
    for page in PAGES:
        with st.container(key=f"nav_{page.url_path or 'home'}"):
            st.page_link(page)
    ui.mark_active(f"nav_{current.url_path or 'home'}")
    ui.side_footer(series.snapshot_date())

current.run()
