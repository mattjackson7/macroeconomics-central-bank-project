"""Building blocks every step uses, so each screen has the same shape:

    header()   step number, title, one-sentence takeaway
    (one control row, one main visual)
    explain()  presenter notes, closed until opened
    pager()    previous / next
"""

from __future__ import annotations

import streamlit as st

from ui import theme

# The walkthrough, in presentation order: (file, label in the app bar, url = the file's name)
STEPS = [
    ("views/today.py", "Today", "today"),
    ("views/why.py", "Why it wins", "why"),
    ("views/shocks.py", "Try a shock", "shocks"),
    ("views/history.py", "Track record", "history"),
    ("views/robust.py", "Robustness", "robust"),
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


def panel_head(left: str, right: str = "") -> str:
    """Takes the left and right text of a panel's label row. Returns its HTML."""
    return f'<div class="ph"><span>{left}</span><span>{right}</span></div>'


ARROWS = {"Raise": "▲", "Cut": "▼", "Hold": "■"}


def pts(v: float, decimals: int = 2) -> str:
    """Takes a number of points. Returns it signed, with a true minus (+0.50, −0.25)."""
    return f"{v:+.{decimals}f}".replace("-", "−")


def decision(d: dict, *, quarter: str, target: float, current: float) -> None:
    """The call for the next meeting, large.

    Takes outputs.decision() output, the data quarter label, the rule's rate and the current policy rate.
    """
    word = d["action"].upper()
    if d["action"] == "Hold":
        move = f'Hold at {current:.2f}%<span class="s">The rule\'s rate ({target:.2f}%) is within ⅛ point of today\'s</span>'
    else:
        pace = ("close enough to reach in one meeting" if d["meetings"] == 1 else
                f"about {d['meetings']} meetings away at ≤ 0.5 pts each")
        move = (f'{pts(d["move"])} pts → {d["next"]:.2f}%<span class="s">at the next meeting. The rule\'s rate '
                f'is {target:.2f}%, {pace}</span>')
    html(f"""{panel_head(f"Policy decision · {quarter} data", "Our rule")}
<div class="dec"><div class="dec-word"><span class="dec-arrow">{ARROWS[d["action"]]}</span>{word}</div>
<div class="dec-move">{move}</div></div>""")


def bars(rows: list[tuple[str, float, str]], *, mark: tuple[float, str] | None = None) -> None:
    """Rates as bars on one shared scale.

    Takes rows [(label, rate %, series key)] and an optional marked rate (value, label), e.g. neutral.
    """
    top = max(8.0, max(v for _, v, _ in rows) + 1)
    top = float(int(top) + (int(top) % 2))
    pos = lambda v: f"{100 * max(v, 0) / top:.2f}%"  # noqa: E731
    out = ""
    for label, v, key in rows:
        m = f'<div class="mark" style="left:{pos(mark[0])}"></div>' if mark else ""
        out += (f'<div class="k">{swatch(key)}{label}</div><div class="track"><div class="fill" '
                f'style="width:{pos(v)};background:{COLORS[key]}"></div>{m}</div><div class="v">{v:.2f}%</div>')
    ticks = "".join(f'<span style="left:{pos(t)}">{t:.0f}%</span>' for t in range(0, int(top) + 1, 2))
    if mark:
        ticks += f'<span style="left:{pos(mark[0])};top:1.05rem">{mark[1]} {mark[0]:.1f}%</span>'
    html(f'<div class="bars">{out}<div class="scale" style="height:{2.2 if mark else 1.1}rem">{ticks}</div></div>')


def calls(rows: list[tuple[str, str, str]]) -> None:
    """Each rule's call at one moment. Takes rows [(series key, action, detail)]."""
    html('<div class="calls">' + "".join(
        f'<div class="who">{swatch(k)}{NAMES[k]}</div><div><div class="act">{ARROWS[a]} {a.upper()}</div>'
        f'<div class="det">{d}</div></div>' for k, a, d in rows) + "</div>")


def log(columns: list[str], rows: dict[str, list[tuple[str, float, float]]]) -> None:
    """Rate decisions as a log, one column per quarter.

    Takes column labels and {series key: [(action, move, rate)]} (outputs.decision_log()).
    """
    head = '<th class="who"></th>' + "".join(f"<th>{c}</th>" for c in columns)
    body = ""
    for key, entries in rows.items():
        cells = "".join(f'<td><span class="a {a}">{ARROWS[a]} {pts(m) if a != "Hold" else "HOLD"}</span>'
                        f'<span class="r">{r:.2f}%</span></td>' for a, m, r in entries)
        body += f'<tr><td class="who">{swatch(key)}{NAMES[key]}</td>{cells}</tr>'
    html(f'<table class="log"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')


def swatch(key: str) -> str:
    """Takes "ours", "taylor" or "history". Returns a short line in that series' chart colour."""
    return f'<span class="swatch" style="background:{COLORS[key]}"></span>'


def stats(items: list[tuple[str, str, str, str]], compact: bool = False) -> None:
    """Number cards: a small label, the number, a note (smaller with compact).

    Takes [(value, label, sub, key)]; key "ours" makes the card the hero (our rule), "good" or "bad" colours
    the number green or red, "" leaves it plain.
    """
    cards = "".join(f'<div class="stat {k}"><div class="l">{l}</div><div class="v">{v}</div>'
                    f'<div class="s">{s}</div></div>' for v, l, s, k in items)
    html(f'<div class="stats{" compact" if compact else ""}">{cards}</div>')


def total_of(parts: list[tuple[str, float, str]], total: tuple[str, float, str]) -> None:
    """Takes [(label, value, why)] and the (label, value, why) they add up to. Renders a + b + c = total."""
    boxes = '<div class="op">+</div>'.join(
        f'<div class="part"><div class="v">{v:.1f}%</div><div class="l">{l}</div><div class="s">{s}</div></div>'
        for l, v, s in parts)
    l, v, s = total
    html(f'<div class="sum">{boxes}<div class="op">=</div><div class="part total"><div class="v">{v:.1f}%</div>'
         f'<div class="l">{l}</div><div class="s">{s}</div></div></div>')


def versus(rows: list[tuple], history: bool = False) -> None:
    """Head-to-head table that marks the better value in each row.

    Takes rows (measure, ours, taylor, winner) or, with history, (measure, ours, taylor, history, winner);
    winner is "ours", "taylor" or "".
    """
    cols = ["ours", "taylor"] + (["history"] if history else [])
    head = "".join(f'<th class="n">{swatch(c)}{NAMES[c]}</th>' for c in cols)
    body = ""
    for r in rows:
        m, vals, w = r[0], r[1:-1], r[-1]
        body += f"<tr><td>{m}</td>" + "".join(
            f'<td class="n {"win" if w == c else ""}">{v}</td>' for c, v in zip(cols, vals)) + "</tr>"
    html(f'<table class="vs"><thead><tr><th></th>{head}</tr></thead><tbody>{body}</tbody></table>')


def callout(text: str) -> None:
    """Takes one sentence. Renders it as the closing line of a screen."""
    html(f'<div class="callout">{text}</div>')


def note(text: str) -> None:
    """Takes a short source or caveat line. Renders it small and grey."""
    html(f'<div class="note">{text}</div>')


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
