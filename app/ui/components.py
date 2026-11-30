"""HTML building blocks. Each function takes data and either returns an HTML string or renders it."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

import pandas as pd
import streamlit as st

from core.outputs import Outlook, PolicyRecommendation, RateBenchmark
from core.series import Reading
from ui import charts, theme


# ---- Formatting ------------------------------------------------------------------------

def month(ts: pd.Timestamp) -> str:
    """Takes a date. Returns e.g. 'Oct 2026'."""
    return ts.strftime("%b %Y")


def day(ts: pd.Timestamp) -> str:
    """Takes a date. Returns e.g. '23 Nov 2026'."""
    return f"{ts.day} {ts.strftime('%b %Y')}"


def quarter(ts: pd.Timestamp) -> str:
    """Takes a date. Returns e.g. 'Q3 2026'."""
    return f"Q{ts.quarter} {ts.year}"


def pct(v: float, d: int = 2) -> str:
    """Takes a value in %. Returns it formatted with a thin % sign."""
    return f"{v:.{d}f}<small>%</small>"


def html(markup: str) -> None:
    """Renders raw HTML (including inline SVG, which st.html strips).

    Lines are de-indented and blank lines removed so Markdown treats the whole string as
    one HTML block instead of turning indented lines into code.
    """
    flat = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(flat, unsafe_allow_html=True)


# ---- Shell -----------------------------------------------------------------------------

_MARK = f"""
<svg viewBox="0 0 80 80" fill="none" stroke="{theme.GOLD}" stroke-width="1" aria-hidden="true">
  <circle cx="40" cy="40" r="38.5" stroke-opacity=".75"/><circle cx="40" cy="40" r="34" stroke-opacity=".35"/>
  <path d="M22 33 L40 22 L58 33 Z" stroke-opacity=".9"/><path d="M21 35.5 H59" stroke-opacity=".9"/>
  <path d="M26 38 V54 M32 38 V54 M40 38 V54 M48 38 V54 M54 38 V54" stroke-opacity=".8"/>
  <path d="M22 56.5 H58 M19 59.5 H61" stroke-opacity=".9"/>
</svg>"""


def inject_css() -> None:
    """Adds the global stylesheet to the page."""
    st.html(f"<style>{theme.CSS}</style>")


def brand() -> None:
    """Renders the sidebar wordmark."""
    html(f'<div class="brand">{_MARK}<div class="name">FEDERAL<br>RESERVE</div><div class="sub">Policy model</div></div>')


def mark_active(key: str) -> None:
    """Takes the container key of the current page's nav link. Styles that link as active."""
    st.html(f"""<style>
.st-key-{key} a {{ background: linear-gradient(90deg, rgba(198,166,107,.14), rgba(198,166,107,0) 90%) !important; border-left-color: {theme.GOLD} !important; }}
.st-key-{key} a span {{ color: {theme.TEXT} !important; }}
.st-key-{key} [data-testid="stIconMaterial"] {{ color: {theme.GOLD} !important; }}
</style>""")


def side_footer(snapshot: pd.Timestamp) -> None:
    """Takes the snapshot date. Renders the data-status note at the foot of the sidebar."""
    html(f'<div class="side-foot"><b>Data</b>FRED snapshot<br>through {day(snapshot)}</div>')


def _facade() -> str:
    """Returns a line drawing of a classical facade used as the hero backdrop."""
    stroke = 'stroke="rgba(220,192,146,0.55)" stroke-width="1" vector-effect="non-scaling-stroke"'
    cols = []
    for i in range(8):
        x = 78 + i * 60
        cols.append(f'<rect x="{x}" y="132" width="26" height="128" {stroke} fill="url(#colfill)"/>'
                    f'<path d="M{x + 8.5} 138 V254 M{x + 17.5} 138 V254" {stroke} stroke-opacity=".45"/>'
                    f'<rect x="{x - 4}" y="126" width="34" height="6" {stroke} fill="none"/>'
                    f'<rect x="{x - 4}" y="260" width="34" height="6" {stroke} fill="none"/>')
    return f"""
<svg class="facade" viewBox="0 0 600 310" preserveAspectRatio="xMaxYMax meet" fill="none" aria-hidden="true">
  <defs>
    <linearGradient id="colfill" x1="0" x2="1"><stop offset="0" stop-color="rgba(230,200,150,0.10)"/><stop offset="1" stop-color="rgba(230,200,150,0)"/></linearGradient>
    <linearGradient id="pedfill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="rgba(230,200,150,0.14)"/><stop offset="1" stop-color="rgba(230,200,150,0.02)"/></linearGradient>
  </defs>
  <path d="M50 92 L300 22 L550 92 Z" {stroke} fill="url(#pedfill)"/>
  <path d="M86 86 L300 32 L514 86 Z" {stroke} stroke-opacity=".5"/>
  <rect x="44" y="92" width="512" height="14" {stroke}/>
  <rect x="52" y="106" width="496" height="20" {stroke}/>
  <path d="M60 116 H540" {stroke} stroke-opacity=".35"/>
  {''.join(cols)}
  <path d="M40 266 H560 M28 278 H572 M14 290 H586 M0 302 H600" {stroke}/>
</svg>"""


def hero(title: str, meta: list[str], compact: bool = False) -> None:
    """Takes a page title and short meta items. Renders the page header."""
    items = "".join(f"<span>{escape(m)}</span>" for m in meta)
    html(f'<header class="hero{" compact" if compact else ""}">{_facade()}'
         f'<div class="copy rise"><h1>{escape(title)}</h1><div class="meta">{items}</div></div></header>')


# ---- Overview: chart header ------------------------------------------------------------

def chart_header(inflation: Reading, policy: Reading, policy_label: str) -> None:
    """Takes the latest inflation and policy-rate readings. Renders the chart title and legend."""
    html(f"""
<div class="chart-head"><div>
  <div class="title-caps">Inflation &amp; policy rate</div>
  <div class="legend">
    <div class="item"><span class="swatch" style="border-color:{theme.INFLATION}"></span>
      <span class="lbl">Core PCE inflation, y/y</span><span class="val fig">{inflation.value:.1f}%</span><span class="when">{month(inflation.date)}</span></div>
    <div class="item"><span class="swatch" style="border-color:{theme.POLICY}"></span>
      <span class="lbl">{escape(policy_label)}</span><span class="val fig">{policy.value:.2f}%</span><span class="when">{month(policy.date)}</span></div>
    <div class="item"><span class="swatch dash" style="border-color:rgba(235,229,217,.5)"></span><span class="lbl">2% inflation target</span></div>
  </div>
</div></div>""")


# ---- Overview: policy decision ---------------------------------------------------------

def _row(k: str, v: str | None, d: str = "") -> str:
    val = f'<span class="v fig">{v}</span>' if v else '<span class="v none">—</span>'
    return f'<div class="row"><span class="k">{k}</span>{val}{f"<span class=d>{d}</span>" if d else ""}</div>'


def _action(rec_rate: float, current: float) -> str:
    """Returns Cut / Hold / Raise by comparing the recommended rate with the current one (±12.5 bp band)."""
    diff = rec_rate - current
    return "Hold" if abs(diff) < 0.125 else ("Raise" if diff > 0 else "Cut")


def policy_panel(rec: PolicyRecommendation | None, current: Reading, current_row: tuple[str, str, str],
                 assets: Reading, assets_change: float, benchmarks: list[RateBenchmark]) -> None:
    """Renders the policy decision card.

    Takes: rec (model recommendation or None), current (observed policy rate the recommendation
           is compared with), current_row (label, value, detail used to display it),
           assets (latest Fed total assets), assets_change (12-month % change),
           benchmarks (reference rules).
    """
    if rec:
        bp = round((rec.policy_rate - current.value) * 100)
        decision = f"""
<div class="decision"><span class="bar"></span><div>
  <div class="action">{_action(rec.policy_rate, current.value).upper()}</div>
  <div class="rate fig">{rec.policy_rate:.2f}%</div>
  <div class="action-sub">Recommended policy rate · {bp:+d} bp vs. current</div>
</div></div>"""
        why = "".join(f"<li>{escape(r)}</li>" for r in rec.reasoning)
        rec_group = (f'<div class="group"><div class="eyebrow"><span>Recommendation</span><span>{escape(rec.model)}</span></div>'
                     + _row("Balance sheet", rec.balance_sheet.capitalize(), escape(rec.balance_sheet_detail or ""))
                     + f'<ul class="why">{why}</ul></div>')
        status = f"Data to {month(rec.as_of)}"
    else:
        decision = """
<div class="decision"><span class="bar off"></span><div>
  <div class="action pending">Awaiting model</div>
  <div class="action-sub">No recommendation yet</div>
</div></div>"""
        rec_group = ('<div class="group"><div class="eyebrow"><span>Recommendation</span></div>'
                     + _row("Policy rate", None, '<code class="path">models/sho_rule.py</code>')
                     + _row("Balance sheet", None, '<code class="path">models/balance_sheet.py</code>')
                     + "</div>")
        status = "Not connected"

    observed = ('<div class="group"><div class="eyebrow"><span>Observed · Federal Reserve</span></div>'
                + _row(*current_row)
                + _row("Total assets", f"${assets.value / 1e6:.2f}T",
                       f"Week of {day(assets.date)} · {assets_change:+.1f}% over 12 months")
                + "</div>")

    if benchmarks:
        bench_rows = "".join(_row(escape(b.name), f"{b.policy_rate:.2f}%", month(b.as_of)) for b in benchmarks)
    else:
        bench_rows = _row("Taylor rule", None, '<code class="path">models/taylor.py</code>')
    bench = f'<div class="group"><div class="eyebrow"><span>Benchmark</span></div>{bench_rows}</div>'

    html(f"""
<div class="policy">
  <div class="head"><span class="title-caps" style="font-size:.86rem">Policy decision</span><span class="eyebrow" style="font-size:.6rem">{status}</span></div>
  {decision}{rec_group}{observed}{bench}
</div>""")


# ---- Overview: indicator tiles ---------------------------------------------------------

@dataclass(frozen=True)
class Tile:
    """One indicator tile. value/delta are pre-formatted HTML; history feeds the sparkline."""

    key: str
    label: str
    reading: Reading
    value: str
    delta: float
    delta_text: str
    vs: pd.Timestamp
    history: pd.Series
    context: str


def tiles(items: list[Tile]) -> None:
    """Takes a list of Tiles. Renders them as a responsive grid."""
    cells = []
    for i, it in enumerate(items):
        arrow = "▲" if it.delta > 0 else ("▼" if it.delta < 0 else "–")
        spec = it.reading.spec
        cells.append(f"""
<div class="tile rise" style="animation-delay:{0.1 + i * 0.05:.2f}s">
  <div class="label">{escape(it.label)}</div>
  <div class="figline"><span class="value fig">{it.value}</span>
    <span class="delta"><span class="arrow">{arrow}</span>{it.delta_text}<span class="vs">vs. {month(it.vs)}</span></span></div>
  {charts.sparkline(it.history, it.key)}
  <div class="context">{it.context}</div>
  <div class="foot">{day(it.reading.date) if spec.frequency in ("Daily", "Weekly") else month(it.reading.date)} · {spec.frequency} · {escape(spec.source)}</div>
</div>""")
    html(f'<div class="tiles">{"".join(cells)}</div>')


def section_head(title: str, note: str = "") -> None:
    """Takes a section title and optional right-aligned note. Renders a small section heading."""
    html(f'<div class="section-head"><span class="eyebrow">{escape(title)}</span><span class="note">{escape(note)}</span></div>')


# ---- Overview: outlook -----------------------------------------------------------------

@dataclass(frozen=True)
class OutlookItem:
    """One outlook column: the forecast key, its label, and the latest actual reading."""

    key: str
    label: str
    latest: Reading
    decimals: int = 1
    quarterly: bool = False


def outlook(data: Outlook | None, items: list[OutlookItem]) -> None:
    """Takes model forecasts (or None) and the variables to show. Renders the outlook strip."""
    sub = f"VAR forecast · {escape(data.horizon)}" if data else "VAR forecast<br>Not yet connected"
    cols = [f'<div><div class="title-caps">Outlook</div><span class="eyebrow">{sub}</span></div>']
    for it in items:
        f = data.forecasts.get(it.key) if data else None
        when = quarter if it.quarterly else month
        last = f'Latest actual <span class="fig">{it.latest.value:.{it.decimals}f}%</span> · {when(it.latest.date)}'
        if f:
            band = (f'<span class="band">{f.lower:.{it.decimals}f}–{f.upper:.{it.decimals}f}</span>'
                    if f.lower is not None and f.upper is not None else "")
            value = f'<div class="f fig">{f.value:.{it.decimals}f}%{band}</div>'
            last = f"For {quarter(f.target_date)} · " + last
        else:
            value = '<div class="f none">—</div>'
        cols.append(f'<div><div class="k">{escape(it.label)}</div>{value}<div class="last">{last}</div></div>')
    html(f'<section class="outlook rise" style="animation-delay:.3s">{"".join(cols)}</section>')


# ---- Placeholder pages -----------------------------------------------------------------

def stub(lead: str, feeds: list[tuple[str, str]]) -> None:
    """Takes a one-sentence purpose and (what, source) pairs. Renders a not-yet-built page."""
    rows = "".join(f'<div class="feed"><span class="what">{escape(w)}</span><span>{s}</span></div>' for w, s in feeds)
    html(f'<div class="stub rise"><p class="lead">{escape(lead)}</p>'
         f'<div class="section-head"><span class="eyebrow">Inputs</span><span class="note">Not yet connected</span></div>'
         f'<div class="feeds">{rows}</div></div>')


# ---- Cards for the Policy, Scenarios, Research and Forecasts pages ------------------------

def card(title: str, note: str, groups: list[tuple[str, str, list[tuple[str, str | None, str]]]]) -> None:
    """Renders a card in the same style as the Overview policy panel.

    Takes: title and note for the head; groups as (eyebrow, right-hand eyebrow, rows), where each row is
           (label, value or None, detail line).
    """
    body = "".join(f'<div class="group"><div class="eyebrow"><span>{escape(g)}</span><span>{escape(r)}</span></div>'
                   + "".join(_row(escape(k), v, escape(d)) for k, v, d in rows) + "</div>"
                   for g, r, rows in groups)
    html(f"""
<div class="policy">
  <div class="head"><span class="title-caps" style="font-size:.86rem">{escape(title)}</span><span class="eyebrow" style="font-size:.6rem">{escape(note)}</span></div>
  {body}
</div>""")
