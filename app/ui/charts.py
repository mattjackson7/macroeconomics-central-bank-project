"""Chart builders, in one style.

chart() stacks panels on one shared time axis, so a move in interest rates lines up with what it does
to inflation and jobs underneath. Every panel draws our rule and the Taylor rule (and history, where
there is one) on the same axes, so the two are compared directly, never side by side.

Two modes:
    animated  opens on the full picture; Play redraws it quarter by quarter, and the timeline under the
              chart scrubs to any quarter
    reveal    draws only up to one quarter and marks it: the guided story in step 2
pairs() is the dot chart for the stress tests.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ui import theme
from ui.components import COLORS, NAMES

PLOT_CONFIG = {"displayModeBar": False, "responsive": True}


@dataclass
class Panel:
    """One panel: title, {"ours"/"taylor"/"history": values}, a dashed reference line (y, label) and units."""

    title: str
    series: dict[str, np.ndarray]
    ref: tuple[float, str] | None = None
    suffix: str = ""
    decimals: int = 1
    y_range: tuple[float, float] | None = None


def _range(panel: Panel) -> list[float]:
    """Takes a panel. Returns a fixed y-range (so Play never rescales), padded and including the reference."""
    if panel.y_range:
        return list(panel.y_range)
    vals = np.concatenate([np.asarray(v, float) for v in panel.series.values()])
    lo, hi = np.nanmin(vals), np.nanmax(vals)
    if panel.ref:
        lo, hi = min(lo, panel.ref[0]), max(hi, panel.ref[0])
    pad = max(0.12 * (hi - lo), 0.25)
    return [lo - pad, hi + pad]


def _fmt(v: float, p: Panel) -> str:
    """Takes a value and its panel. Returns the value formatted with the panel's decimals and units."""
    v = 0.0 if abs(v) < 0.5 * 10 ** -p.decimals else v
    return f"{v:,.{p.decimals}f}{p.suffix}".replace("-", "−")


def chart(panels: list[Panel], x, *, x_title: str = "", row_height: int = 190, shades=(), tips: bool = False,
          frame_ms: int = 70, labels: list[str] | None = None, reveal: int | None = None) -> go.Figure:
    """Builds a stacked chart.

    Takes panels (top to bottom), the shared x values, an x-axis title, the height of each panel in px,
    shades [(start, end, label)] for crisis periods, tips (label each line's latest value at its tip),
    frame_ms (milliseconds per quarter during Play), labels (one per x, shown on the timeline) and
    reveal (an index: draw only up to it and mark it, with no Play or timeline).
    Returns a plotly Figure.
    """
    x = list(x)
    animated = reveal is None
    n_rows = len(panels)
    top = 92 if animated else 64
    bottom = 30 + (34 if x_title else 0) + (78 if animated else 0)
    plot_h = row_height * n_rows
    height = top + bottom + plot_h
    gap_px = 52
    fig = make_subplots(rows=n_rows, cols=1, shared_xaxes=True, subplot_titles=[p.title for p in panels],
                        vertical_spacing=gap_px / plot_h if n_rows > 1 else 0)
    end = len(x) - 1 if animated else reveal
    lines = []  # (row, key, values, panel) for every line, in trace order
    for row, p in enumerate(panels, start=1):
        for key, values in p.series.items():
            values = np.asarray(values, float)
            fig.add_trace(go.Scatter(
                x=x[:end + 1], y=values[:end + 1], mode="lines", name=NAMES[key], legendgroup=key,
                showlegend=row == 1, line=dict(color=COLORS[key], width=4 if key == "ours" else 3),
                hovertemplate=f"{NAMES[key]}: %{{y:,.{p.decimals}f}}{p.suffix}<extra></extra>",
            ), row=row, col=1)
            lines.append((row, key, values, p))
        if p.ref:
            fig.add_hline(y=p.ref[0], line=dict(color=theme.MUTED, width=1.5, dash="dash"), row=row, col=1,
                          annotation=dict(text=p.ref[1], font=dict(size=13, color=theme.MUTED),
                                          xanchor="right", yanchor="bottom"),
                          annotation_position="top right")
        y_range = _range(p)
        if not animated:   # room above the top line for its label
            y_range[1] += 0.2 * (y_range[1] - y_range[0])
        fig.update_yaxes(range=y_range, ticksuffix=p.suffix, row=row, col=1)
        for start, stop, label in shades:
            fig.add_vrect(x0=start, x1=stop, fillcolor=theme.SHADE, line_width=0, layer="below", row=row, col=1,
                          annotation=dict(text=label, font=dict(size=13, color=theme.MUTED)) if row == 1 else None,
                          annotation_position="top left")
    n_lines = len(lines)
    if tips or not animated:
        # In reveal mode the label goes above the higher line in each panel and below the others
        top_key = {r: max((ln for ln in lines if ln[0] == r), key=lambda ln: ln[2][end])[1] for r in range(1, n_rows + 1)}
        for row, key, values, p in lines:
            fig.add_trace(go.Scatter(
                x=[x[end]], y=[values[end]], mode="markers+text", text=[" " + _fmt(values[end], p)],
                textposition="middle right" if animated else ("top right" if key == top_key[row] else "bottom right"), textfont=dict(size=14, color=COLORS[key], family=theme.MONO),
                marker=dict(size=10, color=COLORS[key], line=dict(color=theme.PANEL, width=2)), showlegend=False,
                hoverinfo="skip", cliponaxis=False,
            ), row=row, col=1)
    if not animated:
        for row in range(1, n_rows + 1):
            fig.add_vline(x=x[reveal], line=dict(color=theme.WHITE, width=1.2, dash="dot"), row=row, col=1)

    layout = {}
    if animated:
        frames = []
        for k in range(1, len(x) + 1):
            data = [go.Scatter(x=x[:k], y=v[:k]) for _, _, v, _ in lines]
            if tips:
                data += [go.Scatter(x=[x[k - 1]], y=[v[k - 1]], text=[" " + _fmt(v[k - 1], p)]) for _, _, v, p in lines]
            frames.append(go.Frame(data=data, traces=list(range(n_lines * (2 if tips else 1))), name=str(k)))
        fig.frames = frames
        labels = labels or [str(v) for v in x]
        play = dict(frame=dict(duration=frame_ms, redraw=False), transition=dict(duration=0), fromcurrent=False,
                    mode="immediate")
        layout["updatemenus"] = [dict(
            type="buttons", showactive=False, x=1, xanchor="right", y=1 + 46 / plot_h, yanchor="bottom",
            pad=dict(t=0, r=0), bgcolor=theme.WHITE, bordercolor=theme.WHITE, borderwidth=1,
            font=dict(size=15, color=theme.BG, family=theme.SANS),
            buttons=[dict(label="   ▶  Play   ", method="animate", args=[None, play])])]
        layout["sliders"] = [dict(
            active=len(frames) - 1, x=0, len=1, y=0, yanchor="top", pad=dict(t=56 if x_title else 30, b=0),
            bgcolor=theme.RAISED, activebgcolor=theme.WHITE, bordercolor=theme.LINE, borderwidth=1,
            tickcolor="rgba(0,0,0,0)", ticklen=0, minorticklen=0, font=dict(size=1, color="rgba(0,0,0,0)"),
            currentvalue=dict(prefix="Showing to ", xanchor="left", offset=10, font=dict(size=13, color=theme.MUTED, family=theme.MONO)),
            transition=dict(duration=0),
            steps=[dict(label=labels[k], method="animate",
                        args=[[str(k + 1)], dict(frame=dict(duration=0, redraw=False), mode="immediate",
                                                 transition=dict(duration=0))]) for k in range(len(frames))])]

    fig.update_xaxes(range=[x[0], x[-1]], showgrid=False, automargin=True, linecolor=theme.LINE, ticks="outside",
                     tickcolor=theme.LINE, tickfont=dict(color=theme.MUTED, family=theme.MONO, size=13))
    fig.update_xaxes(title=dict(text=x_title, font=dict(size=14, color=theme.MUTED)), row=n_rows, col=1)
    fig.update_yaxes(gridcolor=theme.GRID, zeroline=False, linecolor="rgba(0,0,0,0)", automargin=True,
                     tickfont=dict(color=theme.MUTED, family=theme.MONO, size=13))
    titles = {p.title for p in panels}
    for a in fig.layout.annotations:
        if a.text in titles:   # panel titles: left-aligned above each panel
            a.update(x=0, xanchor="left", font=dict(size=15, color=theme.WHITE, family=theme.SANS))
    fig.update_layout(
        height=height, margin=dict(l=10, r=70 if (tips or not animated) else 20, t=top, b=bottom),
        paper_bgcolor=theme.PANEL, plot_bgcolor=theme.PANEL, font=dict(family=theme.SANS, size=15, color=theme.TEXT),
        legend=dict(orientation="h", x=0, xanchor="left", y=1 + (46 if animated else 30) / plot_h, yanchor="bottom",
                    font=dict(size=16)),
        hovermode="x unified", hoverlabel=dict(font=dict(family=theme.MONO, size=13), bgcolor=theme.RAISED, bordercolor=theme.LINE), **layout,
    )
    return fig


def pairs(labels: list[str], taylor: list[float], ours: list[float], *, x_title: str) -> go.Figure:
    """One row per test: a grey bar from the Taylor rule's dot (green) to ours (orange), log scale.

    Takes row labels (top to bottom), both rules' values and the x-axis title. Returns a plotly Figure.
    """
    labels, rows = list(labels)[::-1], list(range(len(labels)))
    taylor, ours = list(taylor)[::-1], list(ours)[::-1]
    fig = go.Figure()
    for y, t, o in zip(rows, taylor, ours):
        fig.add_shape(type="line", x0=o, x1=t, y0=y, y1=y, line=dict(color=theme.LINE, width=6), layer="below")
    for key, values, pos in (("taylor", taylor, "middle right"), ("ours", ours, "middle left")):
        fig.add_trace(go.Scatter(
            x=values, y=rows, mode="markers+text", name=NAMES[key], text=[f"  {v:.1f}  " for v in values],
            textposition=pos, textfont=dict(size=14, color=theme.WHITE, family=theme.MONO),
            marker=dict(size=16, color=COLORS[key], line=dict(color=theme.PANEL, width=2)),
            hovertemplate=f"{NAMES[key]}: %{{x:.1f}}<extra></extra>"))
    fig.update_yaxes(tickvals=rows, ticktext=labels, showgrid=False, zeroline=False, automargin=True,
                     tickfont=dict(size=15, color=theme.TEXT), range=[-0.7, len(rows) - 0.3])
    lo, hi = min(ours + taylor), max(ours + taylor)
    ticks = [v for v in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if lo / 2.5 <= v <= hi * 2.5]
    fig.update_xaxes(type="log", range=[np.log10(lo) - 0.35, np.log10(hi) + 0.35], gridcolor=theme.GRID,
                     tickvals=ticks, ticktext=[str(v) for v in ticks], minor=dict(showgrid=False, ticks=""),
                     title=dict(text=x_title, font=dict(size=14, color=theme.MUTED)), tickfont=dict(color=theme.MUTED))
    fig.update_layout(
        height=110 + 50 * len(rows), margin=dict(l=10, r=20, t=50, b=60), paper_bgcolor=theme.PANEL, plot_bgcolor=theme.PANEL,
        font=dict(family=theme.SANS, size=15, color=theme.TEXT), hovermode="closest",
        legend=dict(orientation="h", x=0, xanchor="left", y=1, yanchor="bottom", font=dict(size=16)))
    return fig
