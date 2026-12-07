"""HTML building blocks. Each function takes data and renders it (or returns an HTML string)."""

from __future__ import annotations

from html import escape

import pandas as pd
import streamlit as st

from ui import theme


def html(markup: str) -> None:
    """Renders raw HTML. Lines are de-indented and blank lines dropped so Markdown keeps it as one block."""
    st.markdown("\n".join(line.strip() for line in markup.splitlines() if line.strip()), unsafe_allow_html=True)


def inject_css(present: bool = False) -> None:
    """Adds the global stylesheet. Takes present (True scales type up for a projector)."""
    st.html(f"<style>{theme.CSS}</style>")
    if present:
        st.html("<style>:root { --fs: 1.22; } [data-testid='stMainBlockContainer'] { max-width: 1800px; }</style>")


def q(ts: pd.Timestamp) -> str:
    """Takes a date. Returns e.g. 'Q3 2026'."""
    return f"Q{ts.quarter} {ts.year}"


def month(ts: pd.Timestamp) -> str:
    """Takes a date. Returns e.g. 'Oct 2026'."""
    return ts.strftime("%b %Y")


# The mark: a critically damped oscillation, the idea the rule is built on.
MARK = f"""<svg viewBox="0 0 34 18" fill="none" aria-hidden="true">
<path d="M1 3 C 6 3, 7 15, 12 15 S 18 8, 22 9.5 S 28 9, 33 9" stroke="{theme.OURS}" stroke-width="2.2" stroke-linecap="round"/>
<path d="M1 9 H33" stroke="{theme.MUTED}" stroke-width="1" stroke-dasharray="2 2"/></svg>"""


def topbar(readouts: list[tuple[str, str, str]]) -> None:
    """Takes readouts [(label, value, css class)]. Renders the brand and the live readouts."""
    ro = "".join(f'<div class="ro"><span class="k">{escape(k)}</span><span class="v {c}">{v}</span></div>'
                 for k, v, c in readouts)
    html(f'<div class="bar"><div class="brand">{MARK}<b>{theme.BANK}</b><span>{theme.BANK_SUB}</span></div>'
         f'<div class="readouts">{ro}</div></div>')


def mark_active(key: str) -> None:
    """Takes the container key of the current tab. Styles that tab as active."""
    st.html(f"""<style>
.st-key-{key} [data-testid="stPageLink"] a {{ border-bottom-color: {theme.OURS} !important; }}
.st-key-{key} [data-testid="stPageLink"] a span, .st-key-{key} [data-testid="stPageLink"] a p {{ color: {theme.TEXT} !important; }}
</style>""")


def headline(kicker: str, title: str, dek: str = "") -> None:
    """Page opener. Takes a kicker (small mono line), a headline that states the finding (HTML), and a dek."""
    html(f'<div class="kicker">{escape(kicker)}</div><h1 class="headline">{title}</h1>'
         + (f'<p class="dek">{dek}</p>' if dek else ""))


def panel_head(title: str, sub: str = "") -> None:
    """Takes a panel title (a finding, sentence case) and an optional subline. Renders them."""
    html(f'<h3 class="ph">{title}</h3>' + (f'<div class="sub">{sub}</div>' if sub else ""))


def stats(items: list[tuple[str, str, str]]) -> None:
    """Takes [(label, value HTML, detail HTML)]. Renders a row of stat blocks."""
    cells = "".join(f'<div class="stat"><div class="k">{escape(k)}</div><div class="v">{v}</div>'
                    + (f'<div class="d">{d}</div>' if d else "") + "</div>" for k, v, d in items)
    html(f'<div class="stats" style="--cols:{len(items)}">{cells}</div>')


def table(headers: list[str], rows: list[list[str]], numeric: set[int] | None = None) -> None:
    """Takes column headers, rows of HTML cells, and the indexes of numeric columns. Renders a table."""
    numeric = numeric or set()
    th = "".join(f'<th class="{"n" if i in numeric else ""}">{h}</th>' for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="{"n" if i in numeric else ""}">{c}</td>' for i, c in enumerate(r))
                   + "</tr>" for r in rows)
    html(f'<table class="t"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>')


def callout(markup: str, color: str = theme.OURS) -> None:
    """Takes HTML and an accent colour. Renders a highlighted note."""
    html(f'<div class="callout" style="--c:{color}">{markup}</div>')


def notes(markup: str) -> None:
    """Takes HTML. Renders a method note in small type."""
    html(f'<div class="notes">{markup}</div>')


def pct(v: float, d: int = 2) -> str:
    """Takes a value in %. Returns it as mono HTML with a small % sign."""
    return f'<span class="num">{v:.{d}f}</span><small>%</small>'


def signed(v: float, d: int = 1, good_when_negative: bool = False, unit: str = "") -> str:
    """Takes a change. Returns it signed and coloured by whether it helps the mandate."""
    good = (v < 0) if good_when_negative else (v > 0)
    cls = "muted" if abs(v) < 10 ** -d / 2 else ("good" if good else "bad")
    return f'<span class="num {cls}">{"+" if v > 0 else "−" if v < 0 else ""}{abs(v):.{d}f}{unit}</span>'
