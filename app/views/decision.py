"""Today's decision: the call, where the number comes from, the path, and how it compares."""

import pandas as pd
import streamlit as st

from core import outputs, series
from ui import charts
from ui import components as ui
from ui import theme as t

d = outputs.decision()
q = outputs.quarterly()
move = d.next_rate - d.current
verb = "Raise" if move > 0.124 else ("Cut" if move < -0.124 else "Hold")
rng = outputs._range(d.next_rate)

# ---- Headline -------------------------------------------------------------------------------------
title = (f"{verb} {abs(move) * 100:.0f}bp to <em>{rng}</em> at the next meeting, heading for {d.target:.1f}%."
         if verb != "Hold" else f"Hold at <em>{outputs._range(d.current)}</em>.")
ui.headline(
    f"Policy decision · data to {ui.month(d.as_of + pd.offsets.QuarterEnd(0))}",
    title,
    f"Inflation is {d.infl:.1f}%, {d.x:+.1f} points from target, and unemployment is {abs(d.n):.1f} points "
    f"{'below' if d.n < 0 else 'above'} its natural rate. Our rule wants a real rate "
    f"{d.target - d.infl - d.rstar:.1f} points above neutral. The Fed is at {d.current:.2f}%, closer to what its own "
    f"past behaviour (the estimated Taylor rule) implies.")

# ---- Where the number comes from + statement -------------------------------------------------------
left, right = st.columns([1.25, 1])
with left, st.container(key="panel_waterfall"):
    ui.panel_head(f"Where {d.target:.2f}% comes from",
                  "i = r* + π + φπ·(π − 2) − φn·(u − u*), plus an offset while bonds run off. Hover a bar for the arithmetic.")
    st.plotly_chart(charts.waterfall(d.pieces, d.target, d.current), config=charts.PLOT_CONFIG, theme=None)
with right, st.container(key="panel_statement"):
    ui.panel_head("Statement", "Written from the numbers on this page; nothing in it is typed by hand.")
    ui.html('<div class="statement">' + "".join(f"<p>{p}</p>" for p in d.statement) + "</div>")

# ---- Rules on one axis -------------------------------------------------------------------------------
with st.container(key="panel_rules"):
    ui.panel_head("Four answers to the same question", "Each rule applied to the same latest data. Hover for exact values.")
    bench = dict(d.benchmarks)
    pts = [("Fed today", d.current, t.FED, True),
           ("Estimated Taylor rule", bench["Estimated Taylor rule"], t.TAYLOR, False),
           ("Our next meeting", d.next_rate, t.OURS, True),
           ("Taylor (1993)", bench["Taylor (1993)"], t.MUTED, False),
           ("Our target", d.target, t.OURS, True)]
    lo = min(p[1] for p in pts) - 0.6
    hi = max(p[1] for p in pts) + 0.6
    st.plotly_chart(charts.number_line(pts, lo, hi, height=170), config=charts.PLOT_CONFIG, theme=None)

# ---- Path ------------------------------------------------------------------------------------------
hist = q.loc[q.index >= d.as_of - pd.DateOffset(years=4)]
ours = d.path.set_index("date")
tay = d.taylor_path.set_index("date")
a, b = st.columns(2)
with a, st.container(key="panel_path_rate"):
    pk_rate, pk_when = d.peak
    ui.panel_head(f"Our path front-loads: up to {pk_rate:.1f}% by {ui.q(pk_when)}, then down",
                  "Policy rate, quarterly. Projections assume no new shocks; our moves capped at 50bp a meeting.")
    st.plotly_chart(charts.lines([
        charts.Line("Fed (history)", hist["fedfunds"], t.FED, 2.2),
        charts.Line("Our bank", ours["rate"], t.OURS, 3),
        charts.Line("Taylor rule", tay["rate"], t.TAYLOR, 2.2, "dot"),
    ], height=330, decimals=2, marks=[(d.as_of, "Today")]), config=charts.PLOT_CONFIG, theme=None)
with b, st.container(key="panel_path_infl"):
    back = d.returns_to_target
    ui.panel_head(f"Inflation back to 2% by {ui.q(back)} under our rule" if back is not None else "Inflation path",
                  "Core PCE inflation, 12-month. Same model and assumptions as the rate path.")
    st.plotly_chart(charts.lines([
        charts.Line("History", hist["infl"], t.FED, 2.2),
        charts.Line("Our bank", ours["infl"], t.OURS, 3),
        charts.Line("Taylor rule", tay["infl"], t.TAYLOR, 2.2, "dot"),
    ], height=330, refs=[(2.0, "2% target")], marks=[(d.as_of, "Today")]), config=charts.PLOT_CONFIG, theme=None)

# ---- Expectations + indicators -----------------------------------------------------------------------
mich, bei = series.latest("MICH"), series.latest("T10YIE")
alt = d.target - d.infl + mich.value
ui.panel_head("Inflation expectations: the first priority in our mandate",
              "The rule uses current core inflation as its estimate of expected inflation. Here is what other measures say.")
ui.stats([
    ("Used by the rule: core PCE now", ui.pct(d.infl, 2), "Backward-looking: what inflation has been"),
    ("Households, 1 year ahead (Michigan)", ui.pct(mich.value, 1),
     f"If the rule used this, the target would be <span class='num ours'>{alt:.2f}%</span>"),
    ("Markets, 10-year breakeven", ui.pct(bei.value, 2),
     "Long-run expectations still close to 2%: credibility intact" if abs(bei.value - 2.25) < 0.5 else
     "Long-run expectations drifting away from 2%"),
    ("Gap: households vs markets", f'<span class="num">{mich.value - bei.value:+.1f}</span><small>pts</small>',
     "Households expect much more inflation than markets price"),
])

un, ten, usd, vix = (series.latest(i) for i in ("UNRATE", "DGS10", "DTWEXBGS", "VIXCLS"))


def chg(fid: str, years: int = 1) -> float:
    """Takes a FRED id. Returns the change over the last `years` (level difference)."""
    r = series.latest(fid)
    return r.value - series.value_at(fid, r.date - pd.DateOffset(years=years)).value


usd_prev = series.value_at("DTWEXBGS", usd.date - pd.DateOffset(years=1)).value
assets_gdp = float(q["fed_assets_gdp"].dropna().iloc[-1])
ui.panel_head("The rest of the board", "Change over 12 months; green moves help the mandate, red moves hurt it.")
ui.stats([
    ("Unemployment", ui.pct(un.value, 1), f"{ui.signed(chg('UNRATE'), 1, True, ' pts')} · natural rate {d.u_star:.1f}%"),
    ("10-year Treasury", ui.pct(ten.value, 2), f"<span class='num'>{chg('DGS10') * 100:+.0f}bp</span> · borrowing costs for the Treasury"),
    ("Dollar, trade-weighted", f'<span class="num">{usd.value:.1f}</span>', f"<span class='num'>{(usd.value / usd_prev - 1) * 100:+.1f}%</span> · stronger dollar tightens conditions abroad"),
    ("Financial stress (VIX)", f'<span class="num">{vix.value:.1f}</span>', "Calm below 20" if vix.value < 20 else "Elevated: above 20"),
    ("Fed balance sheet", f'<span class="num">{assets_gdp:.1f}</span><small>% GDP</small>', d.stance_detail),
])

# ---- Outlook ---------------------------------------------------------------------------------------
f = outputs.outlook()
if f is not None:
    ours4 = d.path.iloc[4]
    ui.panel_head("Two forecasts, four quarters out, and why they differ",
                  "The VAR forecasts the economy if the Fed keeps behaving as it did in 1985–2019. Our model forecasts it "
                  "if our bank sets the rate. Neither includes new shocks.")
    names = {"core_pce": ("Core PCE inflation", "infl", 1), "unrate": ("Unemployment", "unrate", 1),
             "policy_rate": ("Policy rate", "rate", 2), "gdp_growth": ("Real GDP growth", None, 1)}
    rows = []
    for k, (label, col, dec) in names.items():
        r = f.loc[k]
        rows.append([label, f"{r['value']:.{dec}f}%", f"{r['lower']:.{dec}f} to {r['upper']:.{dec}f}%",
                     f'<span class="ours">{ours4[col]:.{dec}f}%</span>' if col else '<span class="muted">not modelled</span>'])
    ui.table(["", f"VAR: Fed as usual, {ui.q(pd.Timestamp(f['target_date'].iloc[0]))}", "68% range", "Our bank (our model)"],
             rows, numeric={1, 2, 3})

ui.notes("<b>Method.</b> Our rule sets the real rate from the inflation and unemployment gaps so both close as fast as "
         "possible without overshooting (a critically damped spring, λ = "
         f"{outputs.calibration()['lam']:.3f}). The waterfall applies it to the latest quarterly data; the path runs the "
         "same model forward (models/scenario.py). Gradualism: our bank moves at most 50bp a meeting (two meetings a "
         "quarter); the target itself is unconstrained. Estimated Taylor rule: models/taylor.py, with its interest-rate "
         "smoothing. Sources: BEA, BLS, CBO, Federal Reserve Board, NY Fed, University of Michigan, Cboe, via FRED.")
