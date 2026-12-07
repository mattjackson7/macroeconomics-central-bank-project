"""Debt & the dollar: what the bank's decisions mean for the federal budget and for the rest of the world."""

import pandas as pd
import streamlit as st

from core import outputs, series
from ui import charts
from ui import components as ui
from ui import theme as t

import scenario as sc

cal = outputs.calibration()
q = outputs.quarterly()
interest = q["interest_gdp"].dropna()
growth_nom = 2.0 + cal["x"] + cal["pot_growth"]
stab = sc.stabilizing_balance(cal["debt"], cal["eff"], growth_nom)
record = interest.idxmax()

ui.headline(
    "Fiscal and international spillovers",
    f"Interest costs are <em>{interest.iloc[-1]:.1f}% of GDP</em>, near their highest since 1960. "
    f"Debt keeps rising unless the primary deficit shrinks from {abs(sc.CBO_PRIMARY_BALANCE):.1f}% to "
    f"{abs(stab):.1f}% of GDP.",
    "The bank cannot fix the debt: the primary balance is set by Congress and the Treasury. But its rate sets what the "
    "Treasury pays as the debt rolls over, and its decisions move the dollar that the rest of the world borrows in. "
    "Set the primary balance below and see what each rule does to the debt.")

# ---- Interactive debt path -----------------------------------------------------------------------
with st.container(key="panel_debt_ctrl"):
    c1, c2, c3 = st.columns([1.3, 1, 1], vertical_alignment="bottom")
    with c1:
        pb = st.slider("Primary balance, % of GDP a year (negative = deficit before interest)", -7.0, 2.0,
                       float(sc.CBO_PRIMARY_BALANCE), 0.1, key="pb")
    with c2:
        strike = st.segmented_control("Treasury market", ["Calm", "Buyers' strike"], default="Calm", key="strike") or "Calm"
    with c3:
        start = st.segmented_control("Start from", ["Today", "On target"], default="Today", key="dd_start") or "Today"

shocks = (sc.Shock("treasury", 1.0, 8),) if strike == "Buyers' strike" else ()
runs = outputs.lab(sc.Settings(primary_balance=pb, shocks=shocks, from_today=start == "Today"))
o, tr = runs["ours"].set_index("date"), runs["taylor"].set_index("date")
hist_debt = q["debt_gdp"].dropna().loc["2010":]
a, b = st.columns(2)
with a, st.container(key="panel_debt"):
    end_o, end_t = o["debt_gdp"].iloc[-1], tr["debt_gdp"].iloc[-1]
    ui.panel_head(f"Debt reaches {end_o:.0f}% of GDP by {o.index[-1].year} under our bank ({end_t:.0f}% under Taylor)",
                  f"Debt held by the public. Primary balance {pb:+.1f}% of GDP; debt-stabilizing balance today "
                  f"{stab:+.1f}%.")
    st.plotly_chart(charts.lines([charts.Line("History", hist_debt, t.FED, 2.2),
                                  charts.Line("Our bank", o["debt_gdp"], t.OURS, 3),
                                  charts.Line("Taylor rule", tr["debt_gdp"], t.TAYLOR, 2.2, "dot")],
                                 height=330, decimals=0, marks=[(cal["quarter"], "Today")]),
                    config=charts.PLOT_CONFIG, theme=None)
with b, st.container(key="panel_interest"):
    peak_o = o["interest_gdp"].max()
    ui.panel_head(f"Interest costs peak at {peak_o:.1f}% of GDP under our bank",
                  f"Interest outlays, % of GDP. Dotted line: the {record.year} record in this data "
                  f"({interest.max():.1f}%). A fiscal-dominance warning sign is the bank being pressed to hold rates down "
                  "to keep this number low.")
    st.plotly_chart(charts.lines([charts.Line("History", interest.loc["1980":], t.FED, 2.2),
                                  charts.Line("Our bank", o["interest_gdp"], t.OURS, 3),
                                  charts.Line("Taylor rule", tr["interest_gdp"], t.TAYLOR, 2.2, "dot")],
                                 height=330, decimals=1, refs=[(float(interest.max()), f"{record.year} record")],
                                 marks=[(cal["quarter"], "Today")]), config=charts.PLOT_CONFIG, theme=None)

# ---- Fiscal dominance monitor + recommendations -----------------------------------------------------
r_minus_g = cal["eff"] - growth_nom
ui.panel_head("Fiscal-dominance monitor", "The numbers that decide whether high debt starts to lean on monetary policy.")
ui.stats([
    ("Debt held by the public", f'<span class="num">{cal["debt"]:.0f}</span><small>% GDP</small>', "Latest quarter"),
    ("Average rate on the debt", ui.pct(cal["eff"], 2),
     f"Reprices {cal['repricing']['delta'] * 100:.0f}% a quarter toward the policy rate (avg maturity "
     f"{cal['repricing']['avg_maturity_years']:.1f} yrs)"),
    ("Interest rate minus growth (r − g)", f'<span class="num {"good" if r_minus_g < 0 else "bad"}">{r_minus_g:+.1f}</span><small>pts</small>',
     "Negative: growth erodes the debt ratio on its own" if r_minus_g < 0 else "Positive: interest compounds the debt"),
    ("Debt-stabilizing primary balance", f'<span class="num">{stab:+.1f}</span><small>% GDP</small>',
     f"vs CBO FY26 ≈ {sc.CBO_PRIMARY_BALANCE:+.1f}%: a gap of {stab - sc.CBO_PRIMARY_BALANCE:.1f} pts"),
])
ui.callout(
    "<p><b>Recommendations to the fiscal authorities</b>, kept separate from the bank's own decisions:</p>"
    "<ul class='plain'>"
    f"<li><b>Publish the debt-stabilizing primary balance</b> each year. Today it is {stab:+.1f}% of GDP, against a "
    f"planned {sc.CBO_PRIMARY_BALANCE:+.1f}%.</li>"
    "<li><b>Coordinate debt issuance with bond runoff (QT).</b> Both add duration to the market at the same time; "
    "the Buyers' strike setting above shows what a term-premium shock does to the budget.</li>"
    "<li><b>Do not rely on inflation to reduce the debt.</b> With the average maturity under three years, surprise "
    "inflation is passed into interest costs within a few years, and the bank would raise rates in response.</li></ul>",
    t.QE)

# ---- Dollar -----------------------------------------------------------------------------------------
oe = outputs.open_economy()
if oe is not None:
    irf, meta = oe["irf"], oe["meta"]
    m = irf.index.to_series()
    ui.panel_head("The dollar: a safe haven in a panic",
                  f"Open-economy VAR, monthly {meta['sample'][0][:4]}–{meta['sample'][1][:4]} "
                  f"({meta['lags']} lags; shaded: {int(meta['band'] * 100)}% bands). Response to a jump of 10 points in "
                  "the VIX, holding the economy's state fixed in that month.")
    a, b, c = st.columns(3)
    for col, (var, title, suffix, dec) in zip((a, b, c), [("log_dollar", "Dollar, %", "%", 1),
                                                           ("ten_year", "10-year yield, pts", "", 2),
                                                           ("fedfunds", "Fed funds rate, pts", "", 2)]):
        with col, st.container(key=f"panel_stress_{var}"):
            k = f"stress__{var}"
            pk = irf[k].abs().idxmax()
            ui.html(f'<h3 class="ph" style="font-size:14.5px">{title}: {irf.at[pk, k]:+.{dec}f} at month {pk}</h3>')
            fig = charts.lines([charts.Line("upper", irf[f"{k}__hi"], t.QE, 0.5, opacity=0.5, label=False),
                                charts.Line("lower", irf[f"{k}__lo"], t.QE, 0.5, opacity=0.5, label=False),
                                charts.Line("VAR", irf[k], t.QE, 2.6)], height=220, suffix=suffix, decimals=dec,
                               refs=[(0.0, "")], dates=False, x_title="Months after the shock")
            fig.data[1].update(fill="tonexty", fillcolor="rgba(180,140,255,0.16)")
            st.plotly_chart(fig, config=charts.PLOT_CONFIG, theme=None)
    ui.html(f'<p class="sub">Investors buy dollars and Treasuries, and the Fed cuts. This is the pattern the Shock lab\'s '
            f'"Financial panic" uses: its dollar and 10-year effects are calibrated to these responses.</p>')

    a, b = st.columns(2)
    with a, st.container(key="panel_policy_ten"):
        ui.panel_head("A Fed rate rise lifts the 10-year about as theory says",
                      "Response to a 1-point fed funds shock. Orange: our model's formula (the 10-year is the average "
                      "expected policy rate) fed the VAR's own fed funds path.")
        fig = charts.lines([charts.Line("upper", irf["policy__ten_year__hi"], t.QE, 0.5, opacity=0.5, label=False),
                            charts.Line("lower", irf["policy__ten_year__lo"], t.QE, 0.5, opacity=0.5, label=False),
                            charts.Line("VAR", irf["policy__ten_year"], t.QE, 2.4),
                            charts.Line("Our formula", irf["policy__ten_year__theory"], t.OURS, 2.6, "dot")],
                           height=260, suffix="", decimals=2, refs=[(0.0, "")], dates=False, x_title="Months after the shock")
        fig.data[1].update(fill="tonexty", fillcolor="rgba(180,140,255,0.16)")
        st.plotly_chart(fig, config=charts.PLOT_CONFIG, theme=None)
    with b, st.container(key="panel_policy_usd"):
        ui.panel_head("For the dollar, the VAR and theory disagree",
                      "Theory (uncovered interest parity) says a rate rise strengthens the dollar. This VAR shows it "
                      "weakening: the exchange-rate puzzle, common in short samples dominated by the zero lower bound.")
        fig = charts.lines([charts.Line("upper", irf["policy__log_dollar__hi"], t.QE, 0.5, opacity=0.5, label=False),
                            charts.Line("lower", irf["policy__log_dollar__lo"], t.QE, 0.5, opacity=0.5, label=False),
                            charts.Line("VAR", irf["policy__log_dollar"], t.QE, 2.4),
                            charts.Line("Our formula", irf["policy__log_dollar__theory"], t.OURS, 2.6, "dot")],
                           height=260, suffix="%", decimals=1, refs=[(0.0, "")], dates=False, x_title="Months after the shock")
        fig.data[1].update(fill="tonexty", fillcolor="rgba(180,140,255,0.16)")
        st.plotly_chart(fig, config=charts.PLOT_CONFIG, theme=None)
    ui.html('<p class="sub">We keep the theory in the Shock lab and report the VAR result as a limitation. With rates '
            'at zero from 2008 to 2015, the policy shock is identified mainly from 2006–08 and 2016–19, when the Fed '
            'was easing into a crisis and tightening into a strong dollar.</p>')

# ---- Swap lines --------------------------------------------------------------------------------------
swp = series.observed("SWPT").loc["2007":] / 1000
usd = series.observed("DTWEXBGS").loc["2007":]
pk08, pk20 = swp.loc[:"2010"].idxmax(), swp.loc["2020":"2021"].idxmax()
a, b = st.columns([1.4, 1])
with a, st.container(key="panel_swaps"):
    ui.panel_head(f"Swap lines: the Fed lent ${swp[pk08]:.0f}bn of dollars abroad in {ui.month(pk08)} and "
                  f"${swp[pk20]:.0f}bn in {ui.month(pk20)}",
                  "Central bank liquidity swaps outstanding, $ billions (weekly). Foreign banks borrow in dollars; in a "
                  "panic they cannot roll that funding, and the Fed lends dollars through their central banks.")
    st.plotly_chart(charts.lines([charts.Line("Swap lines", swp, t.QE, 2.4)], height=280, suffix="", decimals=0,
                                 marks=[("2008-09-15", "Lehman"), ("2020-03-15", "COVID")]),
                    config=charts.PLOT_CONFIG, theme=None)
with b, st.container(key="panel_swaps_usd"):
    u08 = usd.loc["2008-07":"2009-03"]
    u20 = usd.loc["2020-02":"2020-04"]
    ui.panel_head("Both times, the dollar jumped first",
                  "Broad trade-weighted dollar index. Swap lines are how the Fed caps that funding squeeze: they are the "
                  "practical side of the dollar's reserve-currency role.")
    ui.stats([
        ("2008: dollar rise", f'<span class="num">{(u08.max() / u08.iloc[0] - 1) * 100:+.0f}</span><small>%</small>', "Jul 2008 to its peak"),
        ("2020: dollar rise", f'<span class="num">{(u20.max() / u20.iloc[0] - 1) * 100:+.0f}</span><small>%</small>', "Feb 2020 to its peak"),
    ])

ui.notes("<b>Method.</b> Debt path: b' = b·(1 + i)/(1 + g) − primary balance, with the average rate on the debt i "
         "repricing toward the policy rate at the speed estimated in models/debt.py, and nominal growth g from each "
         "rule's inflation and output gap (models/scenario.py). Interest outlays: Treasury (FYOINT) over GDP. "
         "VAR: models/open_economy.py, Cholesky ordering inflation, unemployment, M2 growth, VIX, fed funds, Fed assets, "
         "10-year, dollar; M2 enters as a diagnostic, not a target. Not modelled: foreign central banks, deficits that "
         "respond to the economy, and interest paid on reserves created by QE.")
