"""Dashboard entry point: a five-step walkthrough of why our rule beats the estimated Taylor rule.

Run from the repo root with:  streamlit run app/Home.py
"""

import streamlit as st

from core import outputs
from ui import assistant
from ui import components as ui
from ui import theme

st.set_page_config(page_title="AI Fed · Policy console", page_icon=":material/account_balance:",
                   layout="wide", initial_sidebar_state="collapsed")

pages = [st.Page(path, title=title, url_path=url, default=i == 0) for i, (path, title, url) in enumerate(ui.STEPS)]
current = st.navigation(pages, position="hidden")
active = next(i for i, p in enumerate(pages) if p.title == current.title)

st.html(f"<style>{theme.CSS}{theme.nav(active)}</style>")

as_of = outputs.calibration()["quarter"]
with st.container(key="topbar", horizontal=True, vertical_alignment="center", horizontal_alignment="distribute",
                  gap=None):
    ui.html(f'<div class="brand">{theme.LOGO}<span class="name"><i>AI</i> FED</span><span class="sep"></span>'
            '<span class="tag">Policy console</span></div>')
    with st.container(key="steps", horizontal=True, vertical_alignment="center", width="content", gap=None):
        for i, page in enumerate(pages):
            with st.container(key=f"step_{i}", width="content"):
                st.page_link(page, label=page.title)
    ui.html(f'<div class="stamp">Data through <b>Q{as_of.quarter} {as_of.year}</b></div>')

current.run()
assistant.render(current.title)
