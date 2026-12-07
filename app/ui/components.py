"""Building blocks every step uses, so each screen has the same shape:

    header()   step number, title, one-sentence takeaway
    (one control row, one main visual)
    explain()  presenter notes, closed until opened
    pager()    previous / next
"""

from __future__ import annotations

import streamlit as st

from ui import theme

# The walkthrough, in presentation order: (file, title in the top bar, url = the file's name)
STEPS = [
    ("views/today.py", "Today's call", "today"),
    ("views/spring.py", "How it works", "spring"),
    ("views/shocks.py", "Try a shock", "shocks"),
    ("views/history.py", "Track record", "history"),
    ("views/stress.py", "Stress tests", "stress"),
    ("views/costs.py", "Trade-offs", "costs"),
]

NAMES = {"ours": "Our rule", "taylor": "Taylor rule", "history": "History"}
COLORS = {"ours": theme.OURS, "taylor": theme.TAYLOR, "history": theme.HISTORY}


def html(markup: str) -> None:
    """Takes HTML. Renders it (blank lines removed so Markdown leaves it alone)."""
    st.markdown("\n".join(line.strip() for line in markup.splitlines() if line.strip()), unsafe_allow_html=True)


def header(step: int, title: str, takeaway: str) -> None:
    """Takes the step number (1-based), the title and the one-sentence takeaway. Renders the heading."""
    html(f"""<div class="kicker">Step {step} of {len(STEPS)}</div>
<h1 class="title">{title}</h1>
<p class="takeaway">{takeaway}</p>""")


def swatch(key: str) -> str:
    """Takes "ours", "taylor" or "history". Returns a short line in that series' chart colour."""
    return f'<span class="swatch" style="background:{COLORS[key]}"></span>'


def stats(items: list[tuple[str, str, str, str]]) -> None:
    """Takes [(value, label, sub, key)]; key "ours" shows the value in maroon. Renders big-number cards."""
    cards = "".join(f'<div class="stat {k}"><div class="v">{v}</div><div class="l">{l}</div>'
                    f'<div class="s">{s}</div></div>' for v, l, s, k in items)
    html(f'<div class="stats">{cards}</div>')


def total_of(parts: list[tuple[str, float, str]], total: tuple[str, float, str]) -> None:
    """Takes [(label, value, why)] and the (label, value, why) they add up to. Renders a + b + c = total."""
    boxes = '<div class="op">+</div>'.join(
        f'<div class="part"><div class="v">{v:.1f}%</div><div class="l">{l}</div><div class="s">{s}</div></div>'
        for l, v, s in parts)
    l, v, s = total
    html(f'<div class="sum">{boxes}<div class="op">=</div><div class="part total"><div class="v">{v:.1f}%</div>'
         f'<div class="l">{l}</div><div class="s">{s}</div></div></div>')


def table(headers: list[str], rows: list[list[str]]) -> None:
    """Takes column headers (last one is our rule) and rows of strings. Renders a slide-style table."""
    head = "".join(f'<th class="{"ours n" if i == len(headers) - 1 else ("n" if i else "")}">{h}</th>'
                   for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(
        f'<td class="{"ours n" if i == len(r) - 1 else ("n" if i else "")}">{c}</td>' for i, c in enumerate(r))
        + "</tr>" for r in rows)
    html(f'<table class="t"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def callout(text: str) -> None:
    """Takes one sentence. Renders it in a maroon bar (the slides' conclusion style)."""
    html(f'<div class="callout">{text}</div>')


def note(text: str) -> None:
    """Takes a short source or caveat line. Renders it small and grey."""
    html(f'<p class="note">{text}</p>')


def explain(points: list[str], questions: list[tuple[str, str]] = ()) -> None:
    """Presenter notes, closed by default so the screen stays clean.

    Takes points (how to read the screen) and questions [(likely question, short answer)].
    """
    with st.expander("Explain this screen"):
        st.markdown("\n".join(f"- {p}" for p in points))
        for q, a in questions:
            st.markdown(f"**If asked: {q}**  \n{a}")


def pager(step: int) -> None:
    """Takes the step number (1-based). Renders links to the previous and next steps."""
    with st.container(key="pager"):
        left, right = st.columns(2)
        if step > 1:
            path, title, _ = STEPS[step - 2]
            with left:
                st.page_link(path, label=f"Back: {title}", icon=":material/arrow_back:")
        if step < len(STEPS):
            path, title, _ = STEPS[step]
            with right, st.container(key="next"):
                st.page_link(path, label=f"Next: {title}", icon=":material/arrow_forward:")
