"""Would we have beaten the Fed? History replays, real-time data, damping and robustness."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui
from ui import theme as t

sc_ = outputs.scorecard()
wins = sc_[sc_["winner"] == "sho"]
lost = sc_[sc_["winner"] != "sho"]
ui.headline(
    "Critical evaluation · our rule replaces the Fed in past crises",
    f"Our rule beat the Fed in {len(wins)} of {len(sc_)} episodes. "
    + (" ".join(f"It lost <em>{r['label']}</em> ({r['span']})"
                + (" to both the Fed and the Taylor rule." if r["ours"] > max(r["actual"], r["taylor"]) else ".")
                for _, r in lost.iterrows()) if len(lost) else "It never lost."),
    "Each replay feeds the same historical shocks, backed out of the data, through the same model economy. Only the "
    "policy changes, so the actual Fed's line reproduces history exactly. Total miss adds up (inflation gap)² + "
    "(unemployment gap)² every quarter: lower is better.")

# ---- Scorecard ---------------------------------------------------------------------------------------
left, right = st.columns([1.1, 1])
with left, st.container(key="panel_score"):
    ui.panel_head("Total mandate miss by episode", "Lower is better. Same shocks, three policies.")
    rows = [(f"{r['label']}<br><span style='font-size:11.5px;color:{t.MUTED}'>{r['span']}</span>",
             {"actual": r["actual"], "taylor": r["taylor"], "ours": r["ours"]}) for _, r in sc_.iterrows()]
    st.plotly_chart(charts.hbars(rows, [("actual", "Actual Fed", t.FED), ("taylor", "Taylor rule", t.TAYLOR),
                                        ("ours", "Our rule", t.OURS)]), config=charts.PLOT_CONFIG, theme=None)
with right, st.container(key="panel_verdicts"):
    ui.panel_head("What the replays say")
    paras = []
    for _, r in sc_.iterrows():
        e = outputs.episode(r["key"])
        rel = (r["ours"] / r["actual"] - 1) * 100
        tag = (f'<span class="good">{abs(rel):.0f}% lower miss than the Fed</span>' if rel < 0 else
               f'<span class="bad">{rel:.0f}% higher miss than the Fed</span>')
        peak_u = {p: e[p]["unrate"].max() for p in e}
        peak_i = {p: e[p]["infl"].max() for p in e}
        paras.append(f"<p><b>{r['label']}</b>: {tag}. Unemployment peaks at {peak_u['sho']:.1f}% (Fed: "
                     f"{peak_u['actual']:.1f}%); inflation at {peak_i['sho']:.1f}% (Fed: {peak_i['actual']:.1f}%). "
                     f"Our rate tops out at {r['ours_peak_rate']:.1f}%.</p>")
    covid = sc_[sc_["key"] == "covid_inflation"]
    if len(covid) and covid.iloc[0]["winner"] != "sho":
        paras.append("<p><b>Why we lost 2019–26.</b> Our rule reacts to inflation the quarter it appears. In 2021 it "
                     "read the supply-driven jump as a reason to raise rates hard, to about "
                     f"{covid.iloc[0]['ours_peak_rate']:.0f}%, which pushed unemployment up while the supply shock was "
                     "already fading. The estimated Taylor rule's smoothing, which our rule is designed to drop, is exactly "
                     "what helped here. A rule that looked through supply shocks, or used expected rather than current "
                     "inflation, would likely have done better.</p>")
    ui.html('<div class="statement">' + "".join(paras) + "</div>")

# ---- Episode explorer --------------------------------------------------------------------------------
with st.container(key="panel_episode"):
    head, ctrl = st.columns([1.3, 1], vertical_alignment="bottom")
    with ctrl:
        key = st.segmented_control("Episode", list(outputs.EPISODES), default="covid_inflation",
                                   format_func=lambda k: outputs.EPISODES[k]["label"], key="ep",
                                   label_visibility="collapsed") or "covid_inflation"
    meta, e = outputs.EPISODES[key], outputs.episode(key)
    with head:
        ui.panel_head(f"{meta['label']}, {meta['span']}", "Hover any chart to read all three policies at that date.")
    names = {"actual": ("Actual Fed", t.FED, 2.2), "taylor": ("Taylor rule", t.TAYLOR, 2.2), "sho": ("Our rule", t.OURS, 3)}

    def panel(col: str, title: str, refs=None, decimals=1, suffix="%"):
        """Takes a column, a title, reference lines. Renders one replay chart."""
        ui.html(f'<h3 class="ph" style="font-size:14.5px">{title}</h3>')
        st.plotly_chart(charts.lines([charts.Line(n, e[p][col], c, w) for p, (n, c, w) in names.items()],
                                     height=280, refs=refs, decimals=decimals, suffix=suffix, marks=meta["marks"]),
                        config=charts.PLOT_CONFIG, theme=None)

    a, b = st.columns(2)
    with a:
        panel("infl", "Core PCE inflation", refs=[(2.0, "2% target")])
    with b:
        panel("unrate", "Unemployment rate")
    a, b = st.columns(2)
    with a:
        panel("rate", "Policy rate", refs=[(0.0, "floor")], decimals=2)
    with b:
        panel("loss", "Running total of the mandate miss (lower is better)", decimals=0, suffix="")

# ---- Real time, damping ------------------------------------------------------------------------------
a, b = st.columns(2)
with a, st.container(key="panel_realtime"):
    ui.panel_head("With only the data the Fed had at the time",
                  "Our rule's call using ALFRED vintages (as published that day) vs today's revised data.")
    rt = outputs.realtime_episodes()
    ui.table(["Meeting", "Fed set", "Our rule, real-time data", "Our rule, revised data", "Revision effect"],
             [[r["label"], f"{r['actual']:.2f}%", f'<span class="ours">{r["realtime"]:.2f}%</span>',
               f"{r['revised']:.2f}%", f"{r['revised'] - r['realtime']:+.2f}"] for r in rt], numeric={1, 2, 3, 4})
    big = max(rt, key=lambda r: abs(r["revised"] - r["realtime"]))
    ui.html(f'<p class="sub" style="margin-top:.6rem">Data revisions move our call by up to '
            f'{abs(big["revised"] - big["realtime"]):.2f} points ({big["label"]}). In March 2022, with the data then '
            f'available, our rule already called for {rt[-1]["realtime"]:.1f}% against the Fed\'s '
            f'{rt[-1]["actual"]:.2f}%: being late was not a data problem.</p>' if len(rt) == 3 else "")

with b, st.container(key="panel_lambda"):
    lc = outputs.lambda_check()
    fed = lc["fed"]
    est = [v for v in (fed["lam_n"], fed["lam_pi"], fed["lam_ratio"]) if v == v]
    ui.panel_head("The Fed's rule is not critically damped",
                  "λ is the share of each gap left after a quarter. If the Fed's estimated rule were a critically damped "
                  "rule like ours, the three ways of backing out its λ would agree. They do not.")
    pts = [("Ours", lc["ours"], t.OURS, True)]
    labels = {"lam_n": "from its jobs response", "lam_pi": "from its inflation response", "lam_ratio": "from their ratio"}
    for k, above in (("lam_n", False), ("lam_pi", False), ("lam_ratio", False)):
        if fed[k] == fed[k]:
            pts.append((f"Fed, {labels[k]}", fed[k], t.TAYLOR, above))
    st.plotly_chart(charts.number_line(pts, 0.84, 1.0, suffix="", decimals=3, height=190,
                                       band=(min(est), max(est), "Fed: no single λ fits")),
                    config=charts.PLOT_CONFIG, theme=None)
    ui.html(f'<p class="sub">Read as one of our rules, the Fed reacts to inflation as if λ ≈ {fed["lam_pi"]:.2f} but to '
            f'unemployment as if λ ≈ {fed["lam_n"]:.2f}. That mismatch is what makes the Taylor rule overshoot and '
            f'cycle after a single shock (How the bank works → one shock, nothing else).</p>')

# ---- Thirty-year replay and robustness ---------------------------------------------------------------
a, b = st.columns([1.2, 1])
with a, st.container(key="panel_replay"):
    rp = outputs.replay("since1996_events")
    tot = rp["totals"]
    ui.panel_head(f"Thirty years, only shocks the Fed did not cause: our miss {tot['sho']:.0f}, Taylor {tot['taylor']:.0f}",
                  "1996–2026 with just the 2008 crisis, the pandemic and the 2021–22 supply shock (shaded). History, "
                  f"with every shock, scored {tot['history']:.0f}, shown for reference.")
    p = rp["paths"]
    st.plotly_chart(charts.lines([charts.Line("History", p["history"]["infl"], t.FED, 1.6, opacity=0.6),
                                  charts.Line("Taylor rule", p["taylor"]["infl"], t.TAYLOR, 2.2),
                                  charts.Line("Our rule", p["sho"]["infl"], t.OURS, 3)],
                                 height=300, refs=[(2.0, "2% target")], windows=rp["windows"]),
                    config=charts.PLOT_CONFIG, theme=None)
with b, st.container(key="panel_robust"):
    rob = outputs.robustness()
    n_win = int(rob["sho_better_all_weights"].sum())
    ui.panel_head(f"If our model of the economy is wrong, our rule still wins {n_win} of {len(rob)}",
                  "Average quarterly miss, 1996–2026 replay, in economies different from the one the rule was designed "
                  "for. Log scale.")
    fig = go.Figure()
    ys = rob["scenario"].tolist()
    for _, r in rob.iterrows():
        fig.add_shape(type="line", x0=r["sho_loss_w1.0"], x1=r["taylor_loss_w1.0"], y0=r["scenario"], y1=r["scenario"],
                      line=dict(color=t.RULE, width=2))
    fig.add_trace(go.Scatter(x=rob["taylor_loss_w1.0"], y=ys, mode="markers", name="Taylor rule",
                             marker=dict(size=10, color=t.TAYLOR), hovertemplate="Taylor %{x:.1f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=rob["sho_loss_w1.0"], y=ys, mode="markers", name="Our rule",
                             marker=dict(size=11, color=t.OURS), hovertemplate="Ours %{x:.1f}<extra></extra>"))
    charts._base(fig, 34 * len(rob) + 70, "", dates=False, right=20)
    fig.update_layout(hovermode="closest", margin=dict(l=8))
    fig.update_xaxes(type="log", showgrid=True, gridcolor=t.GRID, showspikes=False, tickformat=".0f")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", automargin=True,
                     tickfont=dict(family=t.SANS, size=12, color=t.BODY))
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, theme=None)

ui.notes("<b>Method.</b> models/backtest.py backs out each quarter's inflation and unemployment shocks with the model "
         "estimated on 1960–77, so replaying the Fed's actual rate and balance sheet reproduces history exactly; the "
         "rules then face the same shocks. Both rules buy bonds at the zero lower bound (models/balance_sheet.py). "
         "Episode replays include every backed-out shock, which also absorbs Fed actions the model leaves out "
         "(guidance, lending facilities): a reason the Fed's line looks better than a pure rate rule could. "
         "Real-time vintages: ALFRED, as published on 16 Dec 2008, 15 Mar 2020 and 16 Mar 2022.")
