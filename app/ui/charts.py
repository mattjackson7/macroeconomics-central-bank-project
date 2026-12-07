"""One chart builder for the whole dashboard, in the slides' style.

A chart is one or more side-by-side panels sharing an x-axis. Each panel draws our rule, the Taylor
rule and (where there is one) history, in the slides' colours, with a legend on top as on the slides.
It opens showing the full picture; Play redraws it from the start, one quarter at a time, so the
audience can watch the two rules pull apart.
"""

from __future__ import annotations

from dataclasses import dataclass, field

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
    extra: dict = field(default_factory=dict)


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


def chart(panels: list[Panel], x, *, x_title: str = "", height: int = 400, shades=(), tips: bool = False,
          frame_ms: int = 70, labels: list[str] | None = None) -> go.Figure:
    """Builds the figure.

    Takes panels, the shared x values (quarters or dates), an x-axis title, height in px, shades
    [(start, end, label)] for crisis periods, tips (label each line's current value at its tip, which
    then counts up during Play), frame_ms (milliseconds per quarter during Play) and labels (one per x,
    shown on the timeline under the chart; drag it to scrub to any quarter).
    Returns a plotly Figure with a Play button and a timeline.
    """
    x = list(x)
    fig = make_subplots(rows=1, cols=len(panels), subplot_titles=[p.title for p in panels],
                        horizontal_spacing=0.07 if len(panels) > 1 else 0)
    lines = []  # (col, key, values) for every animated line, in trace order
    for col, p in enumerate(panels, start=1):
        for key, values in p.series.items():
            values = np.asarray(values, float)
            fig.add_trace(go.Scatter(
                x=x, y=values, mode="lines", name=NAMES[key], legendgroup=key, showlegend=col == 1,
                line=dict(color=COLORS[key], width=4 if key == "ours" else 3),
                hovertemplate=f"{NAMES[key]}: %{{y:.{p.decimals}f}}{p.suffix}<extra></extra>",
            ), row=1, col=col)
            lines.append((col, key, values, p))
        if p.ref:
            fig.add_hline(y=p.ref[0], line=dict(color=theme.MUTED, width=1.5, dash="dash"), row=1, col=col,
                          annotation=dict(text=p.ref[1], font=dict(size=13, color=theme.MUTED),
                                          xanchor="right", yanchor="bottom"),
                          annotation_position="top right")
        fig.update_yaxes(range=_range(p), ticksuffix=p.suffix, row=1, col=col)
        for start, end, label in shades:
            fig.add_vrect(x0=start, x1=end, fillcolor=theme.SHADE, line_width=0, layer="below", row=1, col=col,
                          annotation=dict(text=label, font=dict(size=13, color=theme.MUTED)),
                          annotation_position="top left")
    n_lines = len(lines)
    if tips:
        for col, key, values, p in lines:
            fig.add_trace(go.Scatter(
                x=[x[-1]], y=[values[-1]], mode="markers+text", text=[f"{values[-1]:,.{p.decimals}f}"],
                textposition="middle right", textfont=dict(size=16, color=COLORS[key], family=theme.SANS),
                marker=dict(size=9, color=COLORS[key]), showlegend=False, hoverinfo="skip", cliponaxis=False,
            ), row=1, col=col)

    # Frames: everything up to quarter k
    frames = []
    for k in range(1, len(x) + 1):
        data = [go.Scatter(x=x[:k], y=v[:k]) for _, _, v, _ in lines]
        if tips:
            data += [go.Scatter(x=[x[k - 1]], y=[v[k - 1]], text=[f"{v[k - 1]:,.{p.decimals}f}"])
                     for _, _, v, p in lines]
        frames.append(go.Frame(data=data, traces=list(range(n_lines * (2 if tips else 1))), name=str(k)))
    fig.frames = frames

    fig.update_xaxes(range=[x[0], x[-1]], showgrid=False, automargin=True, linecolor=theme.MUTED, ticks="outside",
                     tickcolor=theme.RULE, title=dict(text=x_title, font=dict(size=14, color=theme.MUTED)))
    fig.update_yaxes(gridcolor=theme.GRID, zeroline=False, linecolor="rgba(0,0,0,0)", automargin=True)
    labels = labels or [str(v) for v in x]
    bottom = (70 if x_title else 40) + 70
    header_y = 1 + 48 / (height - 100 - bottom)   # legend and Play sit 48px above the plot, over the panel titles
    titles = {p.title for p in panels}
    for a in fig.layout.annotations:
        if a.text in titles:
            a.update(font=dict(size=17, color=theme.NAVY, family=theme.SANS))
    fig.update_layout(
        height=height, margin=dict(l=10, r=60 if tips else 20, t=100, b=bottom),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family=theme.SANS, size=15, color=theme.INK),
        legend=dict(orientation="h", x=0, xanchor="left", y=header_y, yanchor="bottom", font=dict(size=16),
                    itemwidth=40, traceorder="normal"),
        hovermode="x unified", hoverlabel=dict(font=dict(family=theme.SANS, size=14)),
        sliders=[dict(
            active=len(frames) - 1, x=0, len=1, y=0, yanchor="top", pad=dict(t=55 if x_title else 30, b=0),
            bgcolor=theme.GRID, activebgcolor=theme.MAROON, bordercolor=theme.RULE, borderwidth=1,
            tickcolor="rgba(0,0,0,0)", ticklen=0, minorticklen=0, font=dict(size=1, color="rgba(0,0,0,0)"),
            currentvalue=dict(prefix="", xanchor="left", offset=8, font=dict(size=14, color=theme.MUTED)),
            transition=dict(duration=0),
            steps=[dict(label=labels[k], method="animate",
                        args=[[str(k + 1)], dict(frame=dict(duration=0, redraw=False), mode="immediate",
                                                 transition=dict(duration=0))])
                   for k in range(len(frames))],
        )],
        updatemenus=[dict(
            type="buttons", showactive=False, x=1, xanchor="right", y=header_y, yanchor="bottom",
            pad=dict(t=0, r=0), bgcolor="white", bordercolor=theme.MAROON, borderwidth=1.5,
            font=dict(size=15, color=theme.MAROON, family=theme.SANS),
            buttons=[dict(label="  ▶  Play  ", method="animate",
                          args=[None, dict(frame=dict(duration=frame_ms, redraw=False),
                                           transition=dict(duration=0), fromcurrent=False, mode="immediate")])],
        )],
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
        fig.add_shape(type="line", x0=o, x1=t, y0=y, y1=y, line=dict(color=theme.RULE, width=6), layer="below")
    for key, values, pos in (("taylor", taylor, "middle right"), ("ours", ours, "middle left")):
        fig.add_trace(go.Scatter(
            x=values, y=rows, mode="markers+text", name=NAMES[key], text=[f"  {v:.1f}  " for v in values],
            textposition=pos, textfont=dict(size=14, color=theme.INK),
            marker=dict(size=16, color=COLORS[key], line=dict(color="white", width=2)),
            hovertemplate=f"{NAMES[key]}: %{{x:.1f}}<extra></extra>"))
    fig.update_yaxes(tickvals=rows, ticktext=labels, showgrid=False, zeroline=False, automargin=True,
                     tickfont=dict(size=15, color=theme.NAVY), range=[-0.7, len(rows) - 0.3])
    lo, hi = min(ours + taylor), max(ours + taylor)
    fig.update_xaxes(type="log", range=[np.log10(lo) - 0.35, np.log10(hi) + 0.35], gridcolor=theme.GRID,
                     title=dict(text=x_title, font=dict(size=14, color=theme.MUTED)), tickfont=dict(color=theme.MUTED))
    fig.update_layout(
        height=110 + 52 * len(rows), margin=dict(l=10, r=20, t=50, b=60), paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family=theme.SANS, size=15, color=theme.INK), hovermode="closest",
        legend=dict(orientation="h", x=0, xanchor="left", y=1, yanchor="bottom", font=dict(size=16)))
    return fig
