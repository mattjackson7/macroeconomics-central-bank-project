"""Chart builders. Each takes plain pandas data and returns a figure or an SVG string."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from ui import theme as t

INFLATION_TARGET = 2.0


def policy_chart(inflation: pd.Series, policy_rate: pd.Series, start: pd.Timestamp,
                 target_range: tuple[pd.Series, pd.Series] | None = None,
                 rule_paths: list[tuple[str, pd.Series]] | None = None) -> go.Figure:
    """Core PCE inflation against the policy rate, with the 2% target.

    Takes: inflation and policy_rate (% by date), start (first date shown),
           target_range (optional lower/upper FOMC limits, drawn as a band behind the rate),
           rule_paths (optional (name, % by date) model paths, drawn dashed in gold).
    Returns: a Plotly figure.
    """
    infl = inflation[inflation.index >= start]
    rate = policy_rate[policy_rate.index >= start]
    fig = go.Figure()

    if target_range is not None:
        lo, hi = (s[s.index >= start] for s in target_range)
        fig.add_trace(go.Scatter(x=hi.index, y=hi, line=dict(width=0, shape="hv"), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=lo.index, y=lo, line=dict(width=0, shape="hv"), fill="tonexty",
                                 fillcolor="rgba(127,166,216,0.10)", hoverinfo="skip", showlegend=False))

    for name, path in rule_paths or []:
        p = path[path.index >= start]
        fig.add_trace(go.Scatter(x=p.index, y=p, name=name, line=dict(color=t.MODEL, width=1.4, dash="dot"),
                                 hovertemplate="%{y:.2f}%"))

    fig.add_trace(go.Scatter(x=rate.index, y=rate, name="Effective fed funds rate",
                             line=dict(color=t.POLICY, width=1.8, shape="hv"),
                             hovertemplate="Effective fed funds rate  <b>%{y:.2f}%</b><extra></extra>"))
    fig.add_trace(go.Scatter(x=infl.index, y=infl, name="Core PCE inflation",
                             line=dict(color=t.INFLATION, width=2.1),
                             hovertemplate="Core PCE inflation  <b>%{y:.1f}%</b><extra></extra>"))

    shown = [infl, rate] + [p[p.index >= start] for _, p in rule_paths or []]
    lo_y = min(0.0, float(np.nanmin([s.min() for s in shown]))) - 0.15
    hi_y = float(np.nanmax([s.max() for s in shown])) * 1.08 + 0.2
    span_years = (infl.index[-1] - start).days / 365.25
    height, m_top, m_bottom = 468, 12, 34
    px_per_pt = (height - m_top - m_bottom) / (hi_y - lo_y)  # pixels per percentage point

    # End-of-series value tags, pushed apart when they would overlap (tags are ~22px tall).
    y_infl, y_rate = infl.iloc[-1], rate.iloc[-1]
    overlap = 24 - abs(y_infl - y_rate) * px_per_pt
    nudge = max(0.0, overlap / 2) * (1 if y_infl >= y_rate else -1)
    ends = [(infl, t.INFLATION, f"{y_infl:.1f}%", nudge), (rate, t.POLICY, f"{y_rate:.2f}%", -nudge)]
    for s, color, label, shift in ends:
        filled = color == t.INFLATION
        fig.add_trace(go.Scatter(x=[s.index[-1]], y=[s.iloc[-1]], mode="markers", hoverinfo="skip", showlegend=False,
                                 marker=dict(size=7, color=color, line=dict(width=3, color="rgba(14,18,26,0.9)"))))
        fig.add_annotation(x=s.index[-1], y=s.iloc[-1], text=f"<b>{label}</b>", showarrow=False, xanchor="left",
                           xshift=10, yshift=shift, borderpad=4, bordercolor=color, borderwidth=1,
                           bgcolor=color if filled else "rgba(14,18,26,0.92)",
                           font=dict(size=12, color="#11151c" if filled else color, family=t.DISPLAY))

    # 2% target label: at the right end, moved left of the value tags when one sits near the line.
    near = min(abs(y_infl + nudge / px_per_pt - INFLATION_TARGET), abs(y_rate - nudge / px_per_pt - INFLATION_TARGET))
    right = near * px_per_pt > 26
    fig.add_hline(y=INFLATION_TARGET, line=dict(color="rgba(235,229,217,0.38)", width=1, dash="dash"))
    fig.add_annotation(x=1, xref="paper", y=INFLATION_TARGET, yref="y", text="2% TARGET",
                       showarrow=False, xanchor="right", yanchor="bottom", yshift=3, xshift=0 if right else -34,
                       bgcolor="rgba(14,18,26,0.85)", borderpad=2,
                       font=dict(size=10, color=t.MUTED, family=t.DISPLAY))

    fig.update_layout(
        height=height, margin=dict(l=46, r=62, t=m_top, b=m_bottom),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=t.DISPLAY, color=t.MUTED, size=12),
        showlegend=False, hovermode="x unified", legend=dict(traceorder="reversed"),
        hoverlabel=dict(bgcolor="#151b25", bordercolor="rgba(255,255,255,0.12)",
                        font=dict(family=t.DISPLAY, color=t.TEXT, size=12)),
        xaxis=dict(showgrid=False, showline=True, linecolor="rgba(255,255,255,0.14)", ticks="outside",
                   tickcolor="rgba(255,255,255,0.14)", ticklen=4, hoverformat="%b %Y",
                   tickformat="%Y", nticks=12, tickangle=0, fixedrange=True,
                   range=[start, max(infl.index[-1], rate.index[-1]) + pd.Timedelta(days=int(span_years * 4) + 20)],
                   showspikes=True, spikecolor="rgba(235,229,217,0.28)", spikethickness=-1, spikedash="solid", spikemode="across"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.055)", zeroline=False, ticksuffix="%", tickformat=".1f",
                   range=[lo_y, hi_y], fixedrange=True, nticks=8, side="left"),
    )
    return fig


def sparkline(series: pd.Series, uid: str) -> str:
    """Takes a series and a unique id. Returns an HTML sparkline (inline SVG plus an end dot)."""
    s = series.dropna()
    if len(s) > 180:  # daily data: weekly closes are smoother and lighter
        s = s.resample("W").last().dropna()
    y = s.to_numpy(dtype=float)
    lo, hi = float(y.min()), float(y.max())
    pad = (hi - lo) * 0.08 or 1.0
    lo, hi = lo - pad, hi + pad
    w, h = 300.0, 46.0
    xs = np.linspace(0, w, len(y))
    ys = h - (y - lo) / (hi - lo) * h
    pts = " ".join(f"{x:.1f},{v:.2f}" for x, v in zip(xs, ys))
    top_pct = ys[-1] / h * 100
    return f"""
<div class="spark">
  <svg viewBox="0 0 {w:.0f} {h:.0f}" preserveAspectRatio="none" aria-hidden="true">
    <defs><linearGradient id="g{uid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{t.INFLATION}" stop-opacity="0.13"/><stop offset="1" stop-color="{t.INFLATION}" stop-opacity="0"/>
    </linearGradient></defs>
    <polygon points="0,{h:.0f} {pts} {w:.0f},{h:.0f}" fill="url(#g{uid})"/>
    <polyline points="{pts}" fill="none" stroke="{t.INFLATION}" stroke-opacity="0.82" stroke-width="1.3"
      stroke-linejoin="round" vector-effect="non-scaling-stroke"/>
  </svg>
  <span class="dot" style="top:{top_pct:.1f}%"></span>
</div>"""


def lines(traces: list[tuple[str, pd.Series, str, str]], height: int = 360, suffix: str = "%",
          target: float | None = None, windows: list[tuple[str, str]] | None = None,
          x_title: str | None = None, decimals: int = 1) -> go.Figure:
    """Several series on one axis, in the same style as policy_chart.

    Takes: traces as (name, series, color, dash) with dash "solid", "dot" or "dash"; height in px;
           suffix for the y ticks and hover ("%" or ""); target (optional dashed reference line, e.g. 2.0);
           windows (optional (start, end) date pairs shaded behind the lines); x_title (optional, for a
           non-date x axis); decimals shown on hover.
    Returns: a Plotly figure.
    """
    fig = go.Figure()
    for start, end in windows or []:
        fig.add_vrect(x0=start, x1=end, fillcolor="rgba(255,255,255,0.045)", line_width=0, layer="below")
    for name, s, color, dash in traces:
        s = s.dropna()
        fig.add_trace(go.Scatter(x=s.index, y=s, name=name,
                                 line=dict(color=color, width=1.4 if dash == "dot" else 1.8, dash=dash),
                                 hovertemplate=f"{name}  <b>%{{y:.{decimals}f}}{suffix}</b><extra></extra>"))
    if target is not None:
        fig.add_hline(y=target, line=dict(color="rgba(235,229,217,0.38)", width=1, dash="dash"))
    dates = x_title is None
    fig.update_layout(
        height=height, margin=dict(l=46, r=24, t=12, b=40 if x_title else 34),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=t.DISPLAY, color=t.MUTED, size=12),
        showlegend=True, hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, font=dict(size=11, color=t.MUTED),
                    bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#151b25", bordercolor="rgba(255,255,255,0.12)",
                        font=dict(family=t.DISPLAY, color=t.TEXT, size=12)),
        xaxis=dict(showgrid=False, showline=True, linecolor="rgba(255,255,255,0.14)", ticks="outside",
                   tickcolor="rgba(255,255,255,0.14)", ticklen=4, tickangle=0, fixedrange=True,
                   title=dict(text=x_title, font=dict(size=11)) if x_title else None,
                   **(dict(hoverformat="%b %Y", tickformat="%Y", nticks=12) if dates else {}),
                   showspikes=True, spikecolor="rgba(235,229,217,0.28)", spikethickness=-1, spikedash="solid",
                   spikemode="across"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.055)", zeroline=False, ticksuffix=suffix, tickformat=".1f",
                   fixedrange=True, nticks=8, side="left"),
    )
    return fig
