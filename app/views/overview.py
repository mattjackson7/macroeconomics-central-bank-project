"""Overview: inflation vs. policy rate, the policy decision, key indicators and the outlook."""

import pandas as pd
import streamlit as st

from core import outputs, series
from ui import charts
from ui import components as ui

# ---- Data ------------------------------------------------------------------------------
inflation = series.core_pce_yoy()
infl_now = series.latest_of(inflation, series.CORE_PCE_YOY)
effective = series.observed("FEDFUNDS")
eff_now = series.latest("FEDFUNDS")

# The FOMC's actual decision is the target range. Use it when it has been downloaded;
# otherwise fall back to the effective rate and say so.
if series.available("DFEDTARL") and series.available("DFEDTARU"):
    lo, hi = series.latest("DFEDTARL"), series.latest("DFEDTARU")
    target_range = (series.observed("DFEDTARL"), series.observed("DFEDTARU"))
    current = series.Reading((lo.value + hi.value) / 2, hi.date, hi.spec)
    current_row = ("Target range", f"{lo.value:.2f}–{hi.value:.2f}%", f"FOMC · as of {ui.day(hi.date)}")
else:
    target_range = None
    current = eff_now
    current_row = ("Effective fed funds rate", f"{eff_now.value:.2f}%", f"{ui.month(eff_now.date)} monthly average")

assets = series.latest("WALCL")
assets_prev = series.value_at("WALCL", assets.date - pd.DateOffset(years=1))

# ---- Header ----------------------------------------------------------------------------
ui.hero("Monetary policy", ["United States", "Policy overview", f"Data through {ui.day(series.snapshot_date())}"])

# ---- Chart + decision ------------------------------------------------------------------
RANGES = {"5Y": 5, "10Y": 10, "25Y": 25, "All": None}
left, right = st.columns([2.15, 1])

with left, st.container(key="chart_panel"):
    head, ctrl = st.columns([2.6, 1.4], vertical_alignment="top")
    with head:
        ui.chart_header(infl_now, eff_now, "Effective fed funds rate")
    with ctrl:
        choice = st.segmented_control("Range", list(RANGES), default="10Y", key="range",
                                      label_visibility="collapsed") or "10Y"
    years = RANGES[choice]
    start = inflation.index[-1] - pd.DateOffset(years=years) if years else inflation.index[0]
    paths = [(p.name, p.path) for p in outputs.rule_paths()]
    fig = charts.policy_chart(inflation, effective, start, target_range=target_range, rule_paths=paths)
    st.plotly_chart(fig, use_container_width=True, theme=None,
                    config={"displayModeBar": False, "scrollZoom": False, "responsive": True})

with right, st.container(key="policy_panel"):
    ui.policy_panel(outputs.recommendation(), current, current_row, assets,
                    (assets.value / assets_prev.value - 1) * 100, outputs.benchmarks())

# ---- Indicators ------------------------------------------------------------------------


def tile(key: str, label: str, fred_id: str, value: str, unit: str, context: str) -> ui.Tile:
    """Builds a Tile with a 12-month change and a 3-year history for one FRED series.

    Takes: key (unique id), label, fred_id, value (HTML for the latest value),
           unit ('pp', 'bp', '%' or 'pts', for the 12-month change), context (HTML line).
    Returns: a ui.Tile.
    """
    r = series.latest(fred_id)
    prev = series.value_at(fred_id, r.date - pd.DateOffset(years=1))
    s = series.observed(fred_id)
    if unit == "%":
        change = (r.value / prev.value - 1) * 100
        text = f"{abs(change):.1f}%"
    elif unit == "bp":
        change = (r.value - prev.value) * 100
        text = f"{abs(change):.0f} bp"
    else:
        change = r.value - prev.value
        text = f"{abs(change):.1f} {unit}"
    return ui.Tile(key, label, r, value, round(change, 2), text, prev.date,
                   s[s.index > r.date - pd.DateOffset(years=3)], context)


un, ten, usd, vix = (series.latest(i) for i in ("UNRATE", "DGS10", "DTWEXBGS", "VIXCLS"))
nrou = series.value_at("NROU", un.date)
bei = series.latest("T10YIE")
nfci = series.latest("NFCI")

ui.section_head("Indicators", "12-month change · 3-year trend")
ui.tiles([
    tile("un", "Unemployment", "UNRATE", ui.pct(un.value, 1), "pp",
         f'CBO noncyclical rate <span class="fig">{nrou.value:.1f}%</span>'),
    tile("ten", "10-year Treasury", "DGS10", ui.pct(ten.value), "bp",
         f'10-year breakeven inflation <span class="fig">{bei.value:.2f}%</span>'),
    tile("usd", "Dollar, trade-weighted", "DTWEXBGS", f"{usd.value:.1f}", "%",
         "Broad index, Jan 2006 = 100"),
    tile("vix", "Financial stress (VIX)", "VIXCLS", f"{vix.value:.1f}", "pts",
         f'Chicago Fed NFCI <span class="fig">{nfci.value:+.2f}</span>'.replace("-", "\u2212")),
])

# ---- Outlook ---------------------------------------------------------------------------
gdp = series.latest_of(series.gdp_growth(), series.GDP_GROWTH)
ui.outlook(outputs.outlook(), [
    ui.OutlookItem("core_pce", "Core PCE inflation", infl_now),
    ui.OutlookItem("unrate", "Unemployment", un),
    ui.OutlookItem("gdp_growth", "Real GDP growth", gdp, quarterly=True),
    ui.OutlookItem("policy_rate", "Policy rate", eff_now, decimals=2),
])

ui.html("""<div class="sources"><b>Sources:</b> BEA, BLS, CBO, Cboe, Federal Reserve Board, Federal Reserve Banks of
Chicago and St. Louis, all via FRED. Core PCE inflation is the 12-month change in the core PCE price index.
Real GDP growth is quarter-over-quarter, annualized. The effective federal funds rate is a monthly average of
market rates, not the FOMC target range. NFCI readings below zero indicate looser-than-average financial conditions.</div>""")
