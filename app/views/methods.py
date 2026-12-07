"""How the bank works: the rule, the economy it was designed for, the checks, and the limits."""

import streamlit as st

from core import outputs
from ui import charts
from ui import components as ui
from ui import theme as t

from sho_rule import gains

p = outputs.rule_settings()
cal = outputs.calibration()
lc = outputs.lambda_check()

ui.headline(
    "Methods · models/sho_rule.py, estimate.py, var_model.py",
    "A rule built like a well-damped spring: <em>close both gaps as fast as possible without overshooting</em>.",
    "The economy is two relationships estimated on 1960–77, before the dual mandate, when the Fed did not yet offset "
    "shocks systematically: slack lowers inflation (Phillips curve), and a real rate above neutral raises "
    "unemployment (IS curve). Our rule picks the response to each gap so both shrink by the same factor λ every "
    "quarter, with no overshoot (critical damping). λ is chosen to minimize a loss that penalizes both gaps and large "
    "rate moves.")

# ---- Damping explainer ----------------------------------------------------------------------------
with st.container(key="panel_damping"):
    c1, c2 = st.columns([1, 2.2], vertical_alignment="top")
    with c1:
        ui.panel_head("Try a different λ", "λ is the share of each gap left after one quarter. Lower is faster and more aggressive.")
        lam = st.slider("λ (our optimum is marked)", 0.70, 0.97, float(round(p["lam"], 3)), 0.005, key="lam")
        phi_pi, phi_n = gains(lam, p["h"], p["g"], p["rho"], p["design_alpha"])
        dmp = outputs.damping(lam)
        o, tay = dmp["ours"], dmp["taylor"]
        ui.stats([("Response to inflation gap", f'<span class="num">{1 + phi_pi:.2f}</span>', "rate pts per pt"),
                  ("Response to jobs gap", f'<span class="num">−{phi_n:.2f}</span>', "rate pts per pt")])
        ui.html(f'<p class="sub" style="margin-top:.6rem">At λ = {lam:.3f} the rule raises the real rate '
                f'<b class="num">{o["i"].iloc[0] - 1:.1f}</b> pts on impact and the 10-year loss is '
                f'<b class="num ours">{o["loss"].iloc[-1]:.1f}</b> (Taylor rule: <span class="num taylor">'
                f'{tay["loss"].iloc[-1]:.1f}</span>). Our optimum, λ = {p["lam"]:.3f}, balances speed against the size '
                f'of rate moves (weight r = {p["r"]:.2f}) and the chance of hitting zero.</p>')
    with c2:
        ui.panel_head("One shock, nothing else: inflation 1 point above target",
                      "Our rule glides back without overshooting; the estimated Taylor rule overshoots and cycles.")
        a, b, c = st.columns(3)
        for col, var, title in ((a, "x", "Inflation gap"), (b, "n", "Unemployment gap"), (c, "i", "Policy rate vs neutral")):
            with col:
                ui.html(f'<h3 class="ph" style="font-size:14px">{title}, pts</h3>')
                st.plotly_chart(charts.lines([charts.Line("Taylor", tay[var], t.TAYLOR, 2.2),
                                              charts.Line("Ours", o[var], t.OURS, 3)],
                                             height=250, suffix="", decimals=2, refs=[(0.0, "")], dates=False,
                                             x_title="Quarters"), config=charts.PLOT_CONFIG, theme=None)

# ---- Equations and parameters --------------------------------------------------------------------
a, b = st.columns([1, 1.25])
with a, st.container(key="panel_eq"):
    ui.panel_head("The model, with today's numbers")
    ui.html(f"""<div class="statement">
<p><b>Economy</b> (quarterly, gaps in points)<br>
<span class="num">x' = α·x − {p['h']:.3f}·n</span> &nbsp; inflation gap<br>
<span class="num">n' = {p['rho']:.2f}·n + {p['g']:.3f}·z</span> &nbsp; unemployment gap<br>
<span class="num">z = i − QE/{cal['k']:.1f} − π − r*</span> &nbsp; real rate gap, counting bonds held</p>
<p><b>Our rule</b><br>
<span class="num ours">i = r* + π + {p['phi_pi']:.2f}·(π − 2) − {p['phi_n']:.2f}·(u − u*)</span><br>
both coefficients follow from h, g and λ = {p['lam']:.3f}; below zero, the bank holds i at 0 and buys bonds until
holdings worth −i·{cal['k']:.1f}% of GDP replace the missing cut.</p>
<p><b>Estimated Taylor rule</b> (the Fed's past behaviour, models/taylor.py)<br>
<span class="num taylor">i = {cal['taylor']['rho']:.2f}·i₋₁ + (1 − {cal['taylor']['rho']:.2f})·[neutral + {cal['taylor']['phi_pi']:.2f}·(π − 2) + {cal['taylor']['phi_y']:.2f}·output gap]</span></p>
</div>""")
with b, st.container(key="panel_params"):
    ui.panel_head("Table 1, filled in", "Proposal section 4.1: every parameter, its value and where it comes from.")
    ui.table(["Parameter", "Meaning", "Value", "Source or method"], [
        ["h", "Phillips curve slope", f"{p['h']:.3f}", "Regression, core PCE on unemployment gap, 1960–77"],
        ["g = β/θ", "Rate effect on unemployment", f"{p['g']:.3f}", "IS curve and Okun's law (θ = " f"{p['theta']:.2f}), 1960–77"],
        ["ρ", "Unemployment-gap persistence", f"{p['rho']:.2f}", "IS curve regression"],
        ["α", "Inflation persistence, anchored", f"{p['alpha']:.3f}", "From 1985; the rule is designed for α = 1"],
        ["u*", "Natural unemployment", f"{cal['u_star']:.2f}%", "CBO noncyclical rate"],
        ["r*", "Neutral real rate", f"{cal['rstar']:.2f}%", "NY Fed Holston–Laubach–Williams"],
        ["πᵉ", "Expected inflation", "current core PCE", "Fisher step uses realized inflation (see Today's decision)"],
        ["ω, r", "Loss weights: jobs, rate moves", f"{p['omega']:.1f}, {p['r']:.2f}", "ω = 1 (dual mandate); r minimizes zero-bound risk"],
        ["λ", "Decay factor", f"{p['lam']:.3f}", "Minimizes the loss"],
        ["k", "QE worth a 1-pt cut", f"{cal['k']:.1f}% GDP", "10-year pass-through of rates vs of QE (models/balance_sheet.py)"],
        ["ELB, caps", "Floor; QT pace", "0%; 1% GDP/qtr", "FOMC history (2022 runoff caps)"],
    ], numeric={2})

# ---- Findings about the design -------------------------------------------------------------------
a, b = st.columns(2)
with a, st.container(key="panel_prefs"):
    by = lc["by_omega"]
    spread = max(by.values()) - min(by.values())
    ui.panel_head(f"An inflation hawk and a jobs-first bank end up with almost the same rule (λ within {spread:.3f})",
                  "Optimal λ for each weight on unemployment, holding the rate-move weight r fixed.")
    ui.table(["Bank", "Weight on jobs ω", "Optimal λ", "Inflation response", "Jobs response"],
             [[name, f"{w:.2f}", f"{by[name]:.3f}",
               f"{1 + gains(by[name], p['h'], p['g'], p['rho'], p['design_alpha'])[0]:.2f}",
               f"{gains(by[name], p['h'], p['g'], p['rho'], p['design_alpha'])[1]:.2f}"]
              for name, w in zip(by, (0.25, 1.0, 4.0))], numeric={1, 2, 3, 4})
    ui.html('<p class="sub" style="margin-top:.6rem">Critical damping ties the two responses together: both gaps decay '
            'at the same rate λ, so there is little room left to favour one gap over the other. What preferences '
            'really choose is <i>speed</i> (λ), and the binding constraint on speed is the cost of large rate moves '
            'and of hitting zero. The Shock lab\'s "Priority" setting shows this: it changes outcomes only slightly.</p>')
with b, st.container(key="panel_varcheck"):
    irf = outputs.impulse_responses()
    ui.panel_head("A statistical check: the model and a VAR agree for about two years",
                  "Unemployment gap after the real rate rises 1 point, same rate path in both. VAR on 1961–77, "
                  "policy ordered last (Christiano, Eichenbaum and Evans 1999).")
    st.plotly_chart(charts.lines([charts.Line("VAR", irf["n_var"], t.QE, 2.4),
                                  charts.Line("Our model", irf["n_model"], t.OURS, 3, "dot")],
                                 height=260, suffix="", decimals=2, refs=[(0.0, "")], dates=False,
                                 x_title="Quarters after the rate rise"), config=charts.PLOT_CONFIG, theme=None)
    ui.html('<p class="sub">After that, holding rates above neutral keeps raising unemployment in our model, while in '
            'the VAR the effect levels off. Our model probably overstates the long-run effect of high rates; under our '
            'rule rates come back down before it matters.</p>')

# ---- Rule vs history (no feedback) ---------------------------------------------------------------
ph = outputs.policy_history()
with st.container(key="panel_static"):
    ui.panel_head("What each rule prescribes on the data as it happened",
                  "No feedback: each rule is applied to that quarter's actual inflation and unemployment, so this shows "
                  "the prescription, not the outcome. The history replays (Would we have beaten the Fed?) show outcomes.")
    ph = ph.loc["1985":]
    st.plotly_chart(charts.lines([charts.Line("Actual fed funds", ph["actual"], t.FED, 2.2),
                                  charts.Line("Taylor, long run", ph["taylor"], t.TAYLOR, 1.8, "dot"),
                                  charts.Line("Our rule", ph["our_rule"], t.OURS, 2.6)],
                                 height=340, decimals=2, refs=[(0.0, "floor")],
                                 marks=[("2008-12-16", "Zero bound"), ("2022-03-16", "Liftoff")]),
                    config=charts.PLOT_CONFIG, theme=None)

# ---- Limitations ---------------------------------------------------------------------------------
with st.container(key="panel_limits"):
    ui.panel_head("Limitations, in order of how much they matter")
    ui.html("""<ul class="plain">
<li><b>Two equations stand in for the economy.</b> Slopes come from 1960–77; the Phillips curve is flatter today. The
robustness checks (Would we have beaten the Fed?) vary each slope and the rule still wins, but it is a model of a model.</li>
<li><b>Expected inflation is current inflation.</b> The rule reacts to supply shocks the quarter they appear. This is why it
loses the 2019–26 replay. Using survey or market expectations is the obvious next step.</li>
<li><b>No forward guidance, credibility or lending facilities.</b> The history replays absorb these into the backed-out shocks,
which flatters the actual Fed's line relative to any pure rate rule.</li>
<li><b>Revised data</b> are used everywhere except the three ALFRED vintages; real-time data move our calls by up to about a
point.</li>
<li><b>The open-economy VAR shows the exchange-rate and price puzzles</b> after a policy shock; we use theory (uncovered
interest parity) for the dollar and report the VAR as a check.</li>
<li><b>Fiscal policy is exogenous.</b> Deficits do not respond to the economy, foreign central banks are not modelled, and the
safe-haven pattern has not held in every crisis.</li>
<li><b>Not done from the proposal:</b> high-frequency fed funds futures/OIS shocks, the NLP sentiment index from FOMC text,
SPF expectations and BIS cross-border data (no access in this project).</li>
</ul>""")
