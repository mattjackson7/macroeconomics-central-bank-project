"""Step 4: replay history with each rule in charge (the deck's slides 10 and 11), and explore it."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

METRICS = {"Total miss": "miss", "Inflation": "infl", "Unemployment": "unrate", "Interest rate": "rate"}
period = st.session_state.get("period") or "1996–2026"
priority = st.session_state.get("priority") or "Balanced"
metric = st.session_state.get("metric") or "Total miss"
r = outputs.replay(period, outputs.PRIORITIES[priority])
end = r["miss"].iloc[-1]
span = period.split(", ")[-1]

if period == "1996–2026":
    takeaway = (f"Replaying 1996–2026 with the same shocks, our rule's total miss is <b>{1 - end['ours'] / end['taylor']:.0%} "
                f"smaller</b> than the Taylor rule's and {1 - end['ours'] / end['history']:.0%} smaller than what "
                "actually happened.")
else:
    peak = r["infl"].max()
    takeaway = (f"Facing only the two oil shocks, inflation peaks at <b>{peak['ours']:.1f}%</b> under our rule, not "
                f"the {peak['history']:.1f}% that actually happened. Its total miss is "
                f"{1 - end['ours'] / end['taylor']:.0%} smaller than the Taylor rule's.")
ui.header(4, "Would our rule have beaten the Fed?", takeaway)

with st.container(key="controls"):
    a, b, c = st.columns([2.3, 2.6, 3.4])
    with a:
        st.segmented_control("Period", list(outputs.PERIODS), default="1996–2026", key="period")
    with b:
        st.segmented_control("How much jobs count in the score", list(outputs.PRIORITIES), default="Balanced",
                             key="priority", help="Weight on unemployment misses relative to inflation misses: "
                             "0.25, 1 or 4. The slides use Balanced.")
    with c:
        st.segmented_control("Show", list(METRICS), default="Total miss", key="metric")

vs = lambda k: 1 - end["ours"] / end[k]  # noqa: E731
mark = lambda v, who: f'<span class="{"good" if v > 0 else "bad"}">{"▼" if v > 0 else "▲"} {abs(v):.0%} vs {who}</span>'  # noqa: E731
ui.stats([(f"{end['ours']:,.0f}", f"{ui.swatch('ours')}Our rule",
           f"{mark(vs('taylor'), 'Taylor')} · {mark(vs('history'), 'history')}", "ours"),
          (f"{end['taylor']:,.0f}", f"{ui.swatch('taylor')}Taylor rule", f"Total miss, {span}", ""),
          (f"{end['history']:,.0f}", f"{ui.swatch('history')}History", "What actually happened", "")], compact=True)

col = METRICS[metric]
f = r[col].dropna(how="all")
refs = {"infl": (2.0, "2% target"),
        "unrate": (float(r["u_star"].iloc[-1]), f"Natural rate, {r['u_star'].index[-1].year}")}
titles = {"miss": "Running total of the dual-mandate miss", "infl": "Core PCE inflation",
          "unrate": "Unemployment rate", "rate": "Interest rate (history: federal funds rate)"}
with st.container(key="chart"):
    fig = charts.chart(
        [charts.Panel(titles[col], {k: f[k].to_numpy() for k in ("ours", "taylor", "history")},
                      ref=refs.get(col), suffix="" if col == "miss" else "%", decimals=0 if col == "miss" else 1)],
        f.index, row_height=300, tips=col == "miss", frame_ms=45, shades=r["shades"],
        labels=[f"{d:%Y} Q{d.quarter}" for d in f.index])
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key=f"replay_{period}_{priority}_{col}")

ui.html('<div class="section">Where the difference comes from</div>')
ui.versus(outputs.replay_facts(period), history=True)

ui.explain(
    ["Total miss adds up, quarter by quarter, how far inflation and unemployment were from target. "
     "Flatter is better; it jumps in the shaded crises.",
     "Each rule faces only shocks the Fed did not cause (1996–2026: the 2008 crisis, the pandemic and the "
     "2021–22 supply shock; 1965–85: the two oil shocks) and sets rates every quarter.",
     "Switch 'Show' to see why: the interest rate each rule chose, and what happened to inflation and jobs. "
     "The table underneath marks the best of the three on each measure.",
     "Our rule wins under every weighting. The economy was estimated on 1960–77 data, so 1996–2026 is "
     "fully out of sample."],
    [("Why does History beat the Taylor rule?",
      "The real Fed used judgement beyond any formula. The Taylor rule is a fixed formula fitted to how the "
      "Fed behaved, so it can't adapt to unusual shocks."),
     ("Does your rule win in every test?",
      "No. In a separate replay that restarts in 2019 from actual data, our rule does worse than both over "
      "2019–26: it treats today's inflation as expected inflation, so it raised rates hard into a supply "
      "shock. Using survey or market inflation expectations is the clearest next step.")],
)
ui.pager(4)
