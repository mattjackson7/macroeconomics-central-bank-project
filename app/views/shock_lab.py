"""Shock lab: hit the economy with a shock and watch both rules respond, quarter by quarter."""

import streamlit as st

from core import outputs
from ui import components as ui
from ui.shocklab import shock_lab

import scenario as sc

ui.headline("Shock lab · six years forward from today",
            "Hit the economy and watch <em>our bank</em> and the Taylor rule respond.",
            "Pick a scenario or build one from five shocks. Each run starts from today's economy and plays out "
            "quarter by quarter: the dot is the economy, and the target is the centre. Space plays and pauses; "
            "the arrow keys step one quarter; hovering a chart scrubs to that quarter.")

shock_lab(st.query_params.get("preset"))

cal = outputs.calibration()
ui.notes(
    "<b>How this works.</b> Python runs the model and the page only animates it, so every number here comes from "
    "models/scenario.py, the same economy and rules as the history replays (checked to match them exactly in "
    "tests/test_scenario.py). Economy: inflation gap x' = α·x − h·n, unemployment gap n' = ρ·n + g·(real rate gap), "
    f"with h = {cal['h']:.3f}, g = {cal['g']:.3f}, ρ = {cal['rho']:.2f}, α = {cal['alpha']:.3f}. Each shock adds a "
    "total push of its size to inflation or unemployment, spread over the quarters it lasts. "
    "<b>Markets:</b> the 10-year yield is the average policy rate expected over 10 years plus a term premium; the "
    "dollar follows uncovered interest parity (higher expected rates than neutral → stronger dollar) plus a "
    "safe-haven premium in a panic. Markets price the Taylor rule until a shock hits and learn of shocks only when "
    "they happen. A term-premium shock tightens like a policy-rate rise of tp ÷ "
    f"{cal['pass_through']:.2f} (the same exchange rate the QE rule uses). "
    "<b>Debt:</b> b' = b·(1 + i_debt)/(1 + nominal growth) − primary balance, with the average rate on the debt "
    f"repricing {cal['repricing']['delta'] * 100:.0f}% a quarter toward the policy rate (models/debt.py). "
    "<b>Limits:</b> a two-equation economy, perfect foresight once a shock is known, no foreign central banks, "
    f"and deficits that do not respond to the economy. Shock sizes are illustrative; presets are rough analogues "
    f"of {', '.join(sc.PRESETS)}, not fitted to them.")
