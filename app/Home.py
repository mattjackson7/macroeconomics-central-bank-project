"""Dashboard entry point: a six-step walkthrough of why our rule beats the estimated Taylor rule.

Run from the repo root with:  streamlit run app/Home.py
"""

import streamlit as st

from ui import components as ui
from ui import theme

st.set_page_config(page_title="AI Federal Reserve", page_icon=":material/account_balance:",
                   layout="wide", initial_sidebar_state="collapsed")

pages = [st.Page(path, title=title, url_path=url, default=i == 0) for i, (path, title, url) in enumerate(ui.STEPS)]
current = st.navigation(pages, position="hidden")
active = next(i for i, p in enumerate(pages) if p.title == current.title)

st.html(f"<style>{theme.CSS}{theme.active_step(active)}</style>")

with st.container(key="topbar"):
    cols = st.columns([2] + [1] * len(pages), vertical_alignment="center", gap="small")
    with cols[0]:
        ui.html(f'<div class="brand">{theme.LOGO}<div><div class="name">AI Fed</div>'
                '<div class="tag">Rule-based policy simulator</div></div></div>')
    for i, (col, page) in enumerate(zip(cols[1:], pages)):
        with col, st.container(key=f"step_{i}"):
            st.page_link(page, label=page.title, icon=f":material/counter_{i + 1}:")

current.run()
