"""Plotly chart builders in the control-room style. Each takes plain pandas data and returns a figure.

Conventions: lines are labelled at their right end (no legends); reference lines (2% target, natural
rate, floor) are dashed grey; event marks are thin vertical rules with a label at the top; colours
come only from ui.theme and keep their meaning (OURS, TAYLOR, FED, QE, SHOCK).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from ui import theme as t

PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False, "responsive": True}


@dataclass(frozen=True)
class Line:
    """One series: name (end label), data, colour, width, dash ("solid", "dot", "dash"), opacity."""

    name: str
    s: pd.Series
    color: str
    width: float = 2.2
    dash: str = "solid"
    opacity: float = 1.0
    label: bool = True


def _base(fig: go.Figure, height: int, suffix: str = "%", dates: bool = True, x_title: str | None = None,
          right: int = 96, decimals: int = 1) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=48, r=right, t=26, b=40 if x_title else 30),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=t.SANS, color=t.MUTED, size=12.5), showlegend=False, hovermode="x unified",
        hoverlabel=dict(bgcolor=t.RAISED, bordercolor=t.RULE, font=dict(family=t.MONO, color=t.TEXT, size=12.5)),
        xaxis=dict(showgrid=False, showline=True, linecolor=t.RULE, ticks="outside", tickcolor=t.RULE, ticklen=4,
                   fixedrange=True, tickfont=dict(family=t.MONO, size=12),
                   title=dict(text=x_title, font=dict(size=12.5, color=t.MUTED)) if x_title else None,
                   showspikes=True, spikecolor=t.MUTED, spikethickness=-1, spikedash="solid", spikemode="across",
                   **(dict(hoverformat="%b %Y") if dates else {})),
        yaxis=dict(gridcolor=t.GRID, zeroline=False, ticksuffix=suffix, fixedrange=True, nticks=7,
                   tickfont=dict(family=t.MONO, size=12), tickformat=f".{max(0, decimals - 1)}f"),
    )
    return fig


def _end_labels(fig: go.Figure, lines: list[Line], decimals: int, suffix: str, height: int) -> None:
    """Writes each line's name and last value at its right end, nudging labels apart when they collide."""
    ends = [(ln, ln.s.dropna()) for ln in lines if ln.label and len(ln.s.dropna())]
    if not ends:
        return
    ys = [float(s.iloc[-1]) for _, s in ends]
    lo = min(float(s.min()) for _, s in ends)
    hi = max(float(s.max()) for _, s in ends)
    px = (height - 60) / max(hi - lo, 1e-6)
    order = sorted(range(len(ends)), key=lambda i: ys[i])
    shifts, last = [0.0] * len(ends), None
    for i in order:
        y = ys[i] * px
        if last is not None and y - last < 30:
            shifts[i] = 30 - (y - last)
            y = last + 30
        last = y
    for (ln, s), shift in zip(ends, shifts):
        fig.add_annotation(x=s.index[-1], y=float(s.iloc[-1]), xanchor="left", xshift=8, yshift=shift, showarrow=False,
                           align="left", text=f"<b>{float(s.iloc[-1]):.{decimals}f}{suffix}</b><br>{ln.name}",
                           font=dict(family=t.SANS, size=12, color=ln.color))


def lines(series: list[Line], height: int = 360, suffix: str = "%", decimals: int = 1,
          refs: list[tuple[float, str]] | None = None, windows: list[tuple] | None = None,
          marks: list[tuple[str, str]] | None = None, x_title: str | None = None,
          dates: bool = True, y_range: tuple[float, float] | None = None) -> go.Figure:
    """Several series on one axis with end labels.

    Takes: series (Line list), height, y suffix and decimals, refs [(y, label)] dashed reference lines,
    windows [(start, end)] shaded shock periods, marks [(date, label)] event rules, x_title for a
    non-date axis, dates (False for a numeric x), y_range to fix the axis.
    Returns: a Plotly figure.
    """
    fig = go.Figure()
    for w in windows or []:
        fig.add_vrect(x0=w[0], x1=w[1], fillcolor=t.SHOCK, opacity=0.09, line_width=0, layer="below")
    for y, label in refs or []:
        fig.add_hline(y=y, line=dict(color=t.TARGET, width=1, dash="dash"))
        fig.add_annotation(x=0, xref="paper", y=y, text=label, showarrow=False, xanchor="left", yanchor="bottom",
                           font=dict(size=11.5, color=t.MUTED))
    for d, label in marks or []:
        fig.add_vline(x=pd.Timestamp(d).value / 1e6 if dates else d, line=dict(color=t.MUTED, width=1, dash="dot"))
        fig.add_annotation(x=pd.Timestamp(d) if dates else d, y=1, yref="paper", text=label, showarrow=False,
                           xanchor="left", yanchor="bottom", xshift=3, font=dict(size=11.5, color=t.BODY))
    for ln in series:
        s = ln.s.dropna()
        fig.add_trace(go.Scatter(x=s.index, y=s, name=ln.name, opacity=ln.opacity,
                                 line=dict(color=ln.color, width=ln.width, dash=ln.dash),
                                 hovertemplate=f"{ln.name}  <b>%{{y:.{decimals}f}}{suffix}</b><extra></extra>"))
    _base(fig, height, suffix, dates, x_title, decimals=decimals)
    _end_labels(fig, series, decimals, suffix, height)
    if y_range:
        fig.update_yaxes(range=list(y_range))
    return fig


def waterfall(pieces: list[tuple[str, float, str]], total: float, current: float, height: int = 330) -> go.Figure:
    """How the recommended rate is built, piece by piece, against the current rate.

    Takes: pieces [(label, points, detail)], total, current fed funds. Returns: a Plotly figure.
    """
    labels = [p[0] for p in pieces] + ["Our target"]
    fig = go.Figure(go.Waterfall(
        x=labels, y=[p[1] for p in pieces] + [total], measure=["relative"] * len(pieces) + ["total"],
        text=[f"{p[1]:+.2f}" for p in pieces] + [f"{total:.2f}%"], textposition="outside",
        textfont=dict(family=t.MONO, size=13, color=t.TEXT),
        customdata=[p[2] for p in pieces] + ["sum of the pieces"],
        hovertemplate="%{x}<br><b>%{y:.2f}</b>  %{customdata}<extra></extra>",
        connector=dict(line=dict(color=t.RULE, width=1)),
        increasing=dict(marker=dict(color=t.OURS)), decreasing=dict(marker=dict(color=t.QE)),
        totals=dict(marker=dict(color=t.OURS, line=dict(color=t.TEXT, width=1.5))),
    ))
    fig.add_hline(y=current, line=dict(color=t.FED, width=1.5, dash="dash"))
    fig.add_annotation(x=1, xref="paper", y=current, text=f"Fed today {current:.2f}%", showarrow=False, xanchor="right",
                       yanchor="bottom", font=dict(size=12, color=t.FED, family=t.MONO))
    _base(fig, height, "%", dates=False, right=16)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(showspikes=False, tickfont=dict(family=t.SANS, size=12.5, color=t.BODY))
    fig.update_yaxes(range=[0, total * 1.18])
    return fig


def number_line(points: list[tuple[str, float, str, bool]], lo: float, hi: float, suffix: str = "%",
                decimals: int = 2, height: int = 150, band: tuple[float, float, str] | None = None) -> go.Figure:
    """Values as labelled dots on one axis, e.g. rates prescribed by each rule.

    Takes: points [(label, value, colour, label_above)], axis limits, suffix, decimals, height, and an optional
    band (lo, hi, label) drawn behind. Returns: a Plotly figure.
    """
    fig = go.Figure()
    if band:
        fig.add_shape(type="rect", x0=band[0], x1=band[1], y0=-0.35, y1=0.35, fillcolor=t.TAYLOR, opacity=0.14, line_width=0)
        fig.add_annotation(x=(band[0] + band[1]) / 2, y=-0.42, text=band[2], showarrow=False, yanchor="top",
                           font=dict(size=11.5, color=t.TAYLOR))
    fig.add_shape(type="line", x0=lo, x1=hi, y0=0, y1=0, line=dict(color=t.RULE, width=2))
    for label, v, color, above in points:
        fig.add_trace(go.Scatter(x=[v], y=[0], mode="markers", marker=dict(size=15, color=color, line=dict(color=t.BG, width=2)),
                                 hovertemplate=f"{label}  <b>{v:.{decimals}f}{suffix}</b><extra></extra>"))
        fig.add_annotation(x=v, y=0, text=f"<b>{v:.{decimals}f}{suffix}</b><br>{label}", showarrow=False,
                           yshift=26 if above else -28, yanchor="bottom" if above else "top",
                           font=dict(size=12, color=color, family=t.SANS))
    fig.update_layout(height=height, margin=dict(l=16, r=16, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=False,
                      hoverlabel=dict(bgcolor=t.RAISED, bordercolor=t.RULE, font=dict(family=t.MONO, color=t.TEXT)),
                      xaxis=dict(range=[lo, hi], visible=True, showgrid=False, zeroline=False, fixedrange=True,
                                 ticksuffix=suffix, tickfont=dict(family=t.MONO, size=11.5, color=t.MUTED), showline=False),
                      yaxis=dict(range=[-1.25, 1.25], visible=False, fixedrange=True))
    return fig


def hbars(rows: list[tuple[str, dict[str, float]]], series: list[tuple[str, str, str]], height: int | None = None,
          decimals: int = 0, x_title: str | None = None) -> go.Figure:
    """Grouped horizontal bars, one group per row (e.g. one per history episode).

    Takes: rows [(group label, {series key: value})], series [(key, name, colour)], height, decimals, x_title.
    Returns: a Plotly figure.
    """
    fig = go.Figure()
    groups = [r[0] for r in rows]
    for key, name, color in reversed(series):
        vals = [r[1].get(key, np.nan) for r in rows]
        fig.add_trace(go.Bar(y=groups, x=vals, name=name, orientation="h", marker=dict(color=color),
                             text=[f"{v:.{decimals}f}  {name}" for v in vals], textposition="outside",
                             textfont=dict(family=t.MONO, size=12, color=color), cliponaxis=False,
                             hovertemplate=f"{name}  <b>%{{x:.{decimals}f}}</b><extra></extra>"))
    h = height or 70 + 92 * len(rows)
    _base(fig, h, "", dates=False, x_title=x_title, right=150)
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.08, hovermode="closest")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", tickfont=dict(family=t.SANS, size=13, color=t.TEXT))
    fig.update_xaxes(showspikes=False, gridcolor=t.GRID, showgrid=True)
    return fig
