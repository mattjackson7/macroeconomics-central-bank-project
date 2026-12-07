"""Step 4: replay history with each rule in charge (the deck's slides 10 and 11)."""

import pandas as pd
import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui

PERIODS = ["1996–2026", "Great Inflation, 1965–85"]
period = st.session_state.get("period") or PERIODS[0]

if period == PERIODS[0]:
    r = outputs.track_record()
    end = r.iloc[-1]
    ui.header(4, "Would our rule have beaten the Fed?",
              f"Replaying 1996–2026 with the same shocks, our rule's total miss is "
              f"<b>{1 - end['ours'] / end['taylor']:.0%} smaller</b> than the Taylor rule's, and "
              f"{1 - end['ours'] / end['history']:.0%} smaller than what actually happened.")
else:
    g = outputs.great_inflation()
    ui.header(4, "Would our rule have beaten the Fed?",
              f"Facing only the two oil shocks, inflation peaks at <b>{g['peak']['ours']:.1f}%</b> under our rule, "
              f"not the {g['peak']['history']:.1f}% that actually happened. Its total miss is "
              f"{1 - g['miss']['ours'] / g['miss']['taylor']:.0%} smaller than the Taylor rule's.")

st.segmented_control("Period", PERIODS, default=PERIODS[0], key="period")

if period == PERIODS[0]:
    ui.stats([(f"{end['ours']:,.0f}", f"{ui.swatch('ours')}Our rule", "Total miss, 1996–2026", "ours"),
              (f"{end['taylor']:,.0f}", f"{ui.swatch('taylor')}Taylor rule", "Total miss, 1996–2026", ""),
              (f"{end['history']:,.0f}", f"{ui.swatch('history')}History", "What actually happened", "")])
    fig = charts.chart(
        [charts.Panel("Running total of the dual-mandate miss", {k: r[k].to_numpy() for k in ("ours", "taylor", "history")},
                      decimals=0)],
        r.index, height=460, tips=True, frame_ms=45,
        shades=[(pd.Timestamp("2008-07-01"), pd.Timestamp("2009-04-01"), "2008–09 crisis"),
                (pd.Timestamp("2020-01-01"), pd.Timestamp("2022-10-01"), "Pandemic and supply shock")])
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key="since1996")
    ui.explain(
        ["The line adds up, quarter by quarter, how far inflation and unemployment were from target. "
         "Flatter is better. It jumps during the crises.",
         "We replay 1996–2026 with only the shocks the Fed did not cause: the 2008 financial crisis, the "
         "pandemic and the 2021–22 supply shock. Each rule then sets rates every quarter.",
         "The economy was estimated on 1960–77 data, so this whole test is out of sample."],
        [("Why does History beat the Taylor rule?",
          "The real Fed used judgement beyond any formula. The Taylor rule is a fixed formula fitted to how the "
          "Fed behaved, so it cannot adapt to unusual shocks."),
         ("Does your rule win in every period?",
          "Not in every test. In a separate replay that restarts in 2019 from actual data, our rule does worse "
          "than both over 2019–26: it treats today's inflation as expected inflation, so it raised rates hard "
          "into a supply shock. Using survey or market inflation expectations is the clearest next step.")],
    )
else:
    ui.stats([(f"{g['miss']['ours']:,.0f}", f"{ui.swatch('ours')}Our rule", "Total miss, 1965–85", "ours"),
              (f"{g['miss']['taylor']:,.0f}", f"{ui.swatch('taylor')}Taylor rule", "Total miss, 1965–85", ""),
              (f"{g['miss']['history']:,.0f}", f"{ui.swatch('history')}History", "What actually happened", "")])
    f = g["infl"]
    fig = charts.chart(
        [charts.Panel("Core PCE inflation", {k: f[k].to_numpy() for k in ("ours", "taylor", "history")},
                      ref=(2.0, "2% target"), suffix="%")],
        f.index, height=460, frame_ms=45,
        shades=[(pd.Timestamp("1973-10-01"), pd.Timestamp("1974-10-01"), "OPEC embargo"),
                (pd.Timestamp("1979-04-01"), pd.Timestamp("1980-04-01"), "Iranian revolution")])
    st.plotly_chart(fig, config=charts.PLOT_CONFIG, key="great_inflation")
    ui.explain(
        ["Both rules face only the two oil shocks, so the oil shocks are the only thing pushing inflation up.",
         "Both rules keep the peak far below history. Before 1973 our rule holds inflation at 2% while the "
         "Taylor rule lets it drift up to 5%, and after each shock ours brings it down faster.",
         "Oil shocks are the hardest case: inflation rises while the economy weakens, so the two goals pull "
         "in opposite directions."],
        [("Why is history so much worse?",
          "In the 1970s the Fed let real interest rates fall as inflation rose, and inflation expectations came "
          "unanchored. Both rules raise rates more than one-for-one with inflation.")],
    )
ui.pager(4)
