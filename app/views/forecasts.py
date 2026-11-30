"""Forecasts: VAR projections and impulse responses."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui
from ui import theme as t

ui.hero("Forecasts", ["VAR projections", "Impulse responses"], compact=True)

out, irf = outputs.outlook(), outputs.impulse_responses()
if out is None or irf is None:
    ui.stub(
        "Projections for inflation, unemployment, output and the policy rate with uncertainty bands, "
        "and impulse responses showing how each variable reacts to a policy shock.",
        [
            ("Forecasts and impulse responses", '<code class="path">models/var_model.py</code>'),
        ],
    )
    st.stop()

PLOT = {"displayModeBar": False, "scrollZoom": False, "responsive": True}
VARIABLES = {"x": "Inflation", "n": "Unemployment"}
left, right = st.columns([2.15, 1])

with left, st.container(key="chart_panel"):
    head, ctrl = st.columns([2.6, 1.4], vertical_alignment="top")
    with head:
        ui.section_head("After a rate rise", "Same rate path in both, no rule steering back")
    with ctrl, st.container(key="range"):
        var = st.segmented_control("Variable", list(VARIABLES), format_func=VARIABLES.get, default="x",
                                   key="irf_var", label_visibility="collapsed") or "x"
    fig = charts.lines([("VAR, 1961–77 (statistical model)", irf[f"{var}_var"], t.TEXT, "solid"),
                        ("Our model of the economy, same rate path", irf[f"{var}_model"], t.MODEL, "dot")],
                       height=420, suffix="", x_title="Quarters after the rate rise", decimals=2)
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOT)

with right, st.container(key="policy_panel"):
    names = {"core_pce": "Core PCE inflation", "unrate": "Unemployment", "gdp_growth": "Real GDP growth",
             "policy_rate": "Policy rate"}
    f0 = next(iter(out.forecasts.values()))
    ui.card("Outlook", out.horizon, [
        (f"For {ui.quarter(f0.target_date)}", f0.model, [
            (names[k], ui.pct(f.value, 2 if k == "policy_rate" else 1),
             f"68% range {f.lower:.1f}–{f.upper:.1f}%") for k, f in out.forecasts.items()]),
    ])

ui.html(f"""<div class="sources"><b>Notes:</b> The outlook comes from a VAR of inflation, unemployment, real GDP
growth and the fed funds rate estimated on 1985–2019 (before COVID), with data to {ui.quarter(f0.as_of)}. It describes
the economy under the Fed's past behaviour, not under our rule. The impulse responses compare our model of the
economy with a separate VAR of commodity inflation, inflation, unemployment and the real rate estimated on
1961–77, with policy ordered last (Christiano, Eichenbaum and Evans 1999). Both are fed the same path for the real
policy rate, which stays about 0.4 points above neutral for five years, and no rule responds. They agree for about two
years. After that, in our model a rate held above neutral keeps raising unemployment, and inflation keeps falling for
as long as unemployment is above its natural rate, while in the VAR the effects level off. Our model therefore
probably overstates the long-run effect of holding rates high; under our rule, rates would be brought back before
this happens (Policy page, "One shock, nothing else"). The robustness checks on the Scenarios page test what happens
when our model's slopes are wrong.</div>""")
