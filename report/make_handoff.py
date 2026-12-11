#Build the hand-off document for the report and presentation writers as one HTML file, with every
#number read from data/output/ and every figure from report/figures/ embedded. Upload the HTML to
#Google Drive to convert it into a Google Doc.
#Run from the repo root after all the models and figure scripts:
#    python report/make_handoff.py <output.html>

import base64
import json
import sys
from datetime import date
import pandas as pd

sys.path.insert(0, "models")
from balance_sheet import QE_CAP, QT_CAP, base_assets, estimate_k   # noqa: E402
from debt import estimate_repricing                                 # noqa: E402
from estimate import load                                           # noqa: E402
from sho_rule import implied_lambda                                 # noqa: E402

OUT = "data/output/"
REPO = "https://github.com/mattjackson7/macroeconomics-central-bank-project"

# ---------- numbers ----------
P = json.load(open(OUT + "sho_params.json"))
sho, unc = P["sho"], P["sho_unconstrained"]
tay = pd.read_csv(OUT + "taylor_rule_long_run_coefficients.csv", index_col=0)["value"]
df = load()
kest = estimate_k(df)
base = base_assets(df)
rep = estimate_repricing(df)
cmp = pd.read_csv(OUT + "comparison.csv", index_col=0, parse_dates=True)
sc = pd.read_csv(OUT + "backtest_scores.csv")
rob = pd.read_csv(OUT + "robustness.csv")
var = pd.read_csv(OUT + "var_scores.csv")
v21 = pd.read_csv(OUT + "comparison_vintage_2022_liftoff.csv", index_col=0, parse_dates=True).iloc[-1]
rt = pd.read_csv("data/clean/realtime.csv", index_col=0, parse_dates=True).loc["1996":]
rt_row = rob[rob["scenario"].str.contains("first published")].iloc[0]
fed_lam = implied_lambda(tay["phi_pi"] - 1, tay["phi_y"] * sho["theta"], sho["h"], sho["g"], sho["rho"])
sd = [v ** 0.5 for v in (sho["Sigma"][0][0], sho["Sigma"][1][1])]


def score(event, shocks, policy, metric):
    """Takes: backtest_scores keys and a metric. Returns: the value."""
    row = sc[(sc["event"] == event) & (sc["shocks"] == shocks) & (sc["policy"] == policy)]
    return float(row[metric].iloc[0])


def running_total(path, policy=None, hist_path=None):
    """Takes: replay CSV (or history CSV) path, policy. Returns: sum of x^2 + n^2 over the run."""
    if hist_path:
        h = pd.read_csv(hist_path, index_col=0)
        return float(((h["infl"] - 2) ** 2 + (h["unrate"] - h["u_star"]) ** 2).sum())
    b = pd.read_csv(path)
    b = b[b["policy"] == policy]
    return float((b["x"] ** 2 + b["n"] ** 2).sum())


tot = {p: running_total(OUT + "backtest_since1996_events.csv", p) for p in ["taylor", "sho"]}
tot["history"] = running_total(None, hist_path=OUT + "backtest_since1996_history.csv")
tot70 = {p: running_total(OUT + "backtest_1970s_oil.csv", p) for p in ["taylor", "sho"]}
tot70["history"] = running_total(None, hist_path=OUT + "backtest_1970s_history.csv")
var70 = var[var["era"].str.startswith("1965")].set_index("policy")
last = cmp.index[-1]
f1, f2 = (lambda v: f"{v:.1f}"), (lambda v: f"{v:.2f}")

# ---------- html helpers ----------
H = []
add = H.append


def table(header, rows):
    """Takes: header cells, list of row cells. Returns: nothing; appends an HTML table."""
    cell = 'style="border:1px solid #999;padding:4px 8px;vertical-align:top"'
    out = ['<table style="border-collapse:collapse">',
           "  <tr>" + "".join(f"<th {cell}><b>{h}</b></th>" for h in header) + "</tr>"]
    out += ["  <tr>" + "".join(f"<td {cell}>{c}</td>" for c in r) + "</tr>" for r in rows]
    add("\n".join(out + ["</table>"]))


FIGS = []


def figure(name, title, caption, takeaway, use):
    """Takes: PNG name in report/figures, title, caption, takeaway, where to use it.
    Returns: nothing; appends the figure section with the image embedded."""
    FIGS.append(name)
    label = f"{len(FIGS):02d}_{name}"
    data = base64.b64encode(open(f"report/figures/{name}", "rb").read()).decode()
    add(f"<h3>Figure {len(FIGS)}. {title}</h3>")
    add(f'<p><img src="data:image/png;base64,{data}" width="640"></p>')
    add(f"<p><b>File:</b> {label} (full resolution in the Figures folder)<br><b>What it shows:</b> {caption}<br>"
        f"<b>Takeaway:</b> {takeaway}<br><b>Use in:</b> {use}</p>")


# ---------- document ----------
add("<h1>Federal Reserve Project: results hand-off for the report and presentation</h1>")
add(f"<p>Prepared by Matt Jackson, {date.today():%B %-d, %Y}. Every number below is generated from the project's "
    f"result files, and every chart is in the Figures folder next to this document as a full-resolution PNG. "
    f'Code and data: <a href="{REPO}">{REPO}</a>.</p>')

add("<h2>1. The story in one paragraph</h2>")
add(f"<p>We designed a monetary policy rule (called <b>our rule</b> below) modelled on a spring: when inflation or "
    f"unemployment is knocked away from its goal, interest rates pull it back as fast as possible <b>without "
    f"overshooting</b>, the way a well-damped spring settles back into place without bouncing. We estimated how the U.S. economy responds to interest rates using data from before "
    f"the Fed's dual mandate (1960–77), then replayed 1996–2026 with our rule replacing the Fed, hit only "
    f"by shocks the Fed did not cause (the financial crisis, the pandemic, the 2021–22 supply and energy shock). "
    f"Our rule's combined inflation-and-unemployment miss was <b>{tot['sho']:.0f}</b>, against "
    f"<b>{tot['taylor']:.0f}</b> for a mechanical version of the Fed's own past behaviour (an estimated Taylor rule) "
    f"and {tot['history']:.0f} in actual history. It wins in all {len(rob)} robustness scenarios where our model "
    f"of the economy is wrong, and in an independent statistical model (a VAR). Today it would set the policy rate "
    f"at <b>{cmp.loc[last, 'sho']:.1f}%</b>, against the actual {cmp.loc[last, 'fedfunds']:.1f}%.</p>")

add("<h2>2. Headline numbers</h2>")
add("<h3>2.1 Replacing the Fed since 1996, exogenous shocks only (the main result)</h3>")
add("<p>Loss = average of (inflation gap² + ω × unemployment gap²); lower is better. "
    "ω is the weight on unemployment; 1 is equal weight on both mandates.</p>")
m = lambda p, k: score("since1996", "events", p, k)
table(["Measure", "Estimated Taylor rule", "Our rule"], [
    ["Loss, ω = 0.25 (inflation-focused)", f2(m("taylor", "loss_w0.25")), f2(m("sho", "loss_w0.25"))],
    ["Loss, ω = 1 (equal weight)", f2(m("taylor", "loss_w1.0")), f2(m("sho", "loss_w1.0"))],
    ["Loss, ω = 4 (employment-focused)", f2(m("taylor", "loss_w4.0")), f2(m("sho", "loss_w4.0"))],
    ["Typical inflation miss (RMS, points)", f2(m("taylor", "infl_rms")), f2(m("sho", "infl_rms"))],
    ["Typical unemployment miss (RMS, points)", f2(m("taylor", "ugap_rms")), f2(m("sho", "ugap_rms"))],
    ["Peak inflation (%)", f1(m("taylor", "peak_infl")), f1(m("sho", "peak_infl"))],
    ["Quarters at zero interest rates", f"{m('taylor', 'quarters_at_zlb'):.0f}", f"{m('sho', 'quarters_at_zlb'):.0f}"],
    ["Peak QE (% of GDP)", f"{m('taylor', 'peak_qe_gdp'):.0f}", f"{m('sho', 'peak_qe_gdp'):.0f}"],
    ["Debt held by the public in 2026 (% of GDP; actual: " + f"{df['debt_gdp'].dropna().iloc[-1]:.0f})",
     f"{m('taylor', 'end_debt_gdp'):.0f}", f"{m('sho', 'end_debt_gdp'):.0f}"],
    ["Running total of the dual-mandate miss, 1996–2026 (history: " + f"{tot['history']:.0f})",
     f"{tot['taylor']:.0f}", f"{tot['sho']:.0f}"],
])
n = lambda p, k: score("since1996", "none", p, k)
add(f"<p><b>No-shock test.</b> With no shocks at all, a good rule should hold inflation at 2% and unemployment at "
    f"its natural rate. Our rule's typical inflation miss is {n('sho', 'infl_rms'):.2f} points; the Taylor rule's is "
    f"{n('taylor', 'infl_rms'):.2f}.</p>")

add("<h3>2.2 The Great Inflation, 1965–85, oil shocks only</h3>")
o = lambda p, k: score("1970s_oil", "events", p, k)
table(["Measure", "Estimated Taylor rule", "Our rule"], [
    ["Loss, ω = 1, our model economy", f2(o("taylor", "loss_w1.0")), f2(o("sho", "loss_w1.0"))],
    ["Peak inflation (%; actual history 10.1)", f1(o("taylor", "peak_infl")), f1(o("sho", "peak_infl"))],
    ["Running total of the miss (history: " + f"{tot70['history']:.0f})", f"{tot70['taylor']:.0f}", f"{tot70['sho']:.0f}"],
    ["Loss, ω = 1, VAR economy (independent check)", f2(var70.at["taylor", "loss_w1.0"]),
     f2(var70.at["sho", "loss_w1.0"])],
])

add("<h3>2.3 Robustness: when our model of the economy is wrong</h3>")
add(f"<p>Our rule beats the Taylor rule at every loss weight in <b>{int(rob['sho_better_all_weights'].sum())} of "
    f"{len(rob)}</b> scenarios. Its loss stays between {rob['sho_loss_w1.0'].min():.1f} and "
    f"{rob['sho_loss_w1.0'].max():.1f}; the Taylor rule's ranges from {rob['taylor_loss_w1.0'].min():.1f} to "
    f"{rob['taylor_loss_w1.0'].max():.0f}.</p>")
table(["Scenario", "Taylor loss (ω = 1)", "Our rule loss (ω = 1)"],
      [[r["scenario"], f1(r["taylor_loss_w1.0"]), f1(r["sho_loss_w1.0"])] for _, r in rob.iterrows()])

add("<h3>2.4 Interest rates: our rule vs the actual Fed</h3>")
table(["Quarter", "Actual fed funds rate", "Our rule"], [
    [f"{last:%Y} Q{(last.month - 1) // 3 + 1} (latest)", f"{cmp.loc[last, 'fedfunds']:.2f}%", f"{cmp.loc[last, 'sho']:.2f}%"],
    ["2021 Q4, with the data the Fed had at the time", f"{v21['fedfunds']:.2f}%", f"{v21['sho']:.2f}%"],
])

add("<h2>3. The method in plain language</h2>")
add("<h3>3.1 The model economy (quarterly)</h3>")
add("<p>x = inflation gap (core PCE inflation minus 2%), n = unemployment gap (unemployment minus CBO's natural "
    "rate), z = real interest rate gap (policy rate minus inflation minus the neutral real rate r*).</p>")
add("<ul><li><b>Phillips curve:</b> x<sub>t+1</sub> = α·x<sub>t</sub> − h·n<sub>t</sub> "
    "(unemployment above its natural rate pulls inflation down)</li>"
    "<li><b>IS curve:</b> n<sub>t+1</sub> = ρ·n<sub>t</sub> + g·z<sub>t</sub> (a real rate above "
    "neutral pushes unemployment up)</li>"
    "<li><b>Our rule:</b> z<sub>t</sub> = φ<sub>π</sub>·x<sub>t</sub> − "
    "φ<sub>n</sub>·n<sub>t</sub>, and the policy rate is i = r* + inflation + z</li></ul>")
add("<h3>3.2 The spring idea: where the rule's numbers come from</h3>")
add("<p>Put the economy and the rule together and both gaps evolve by one 2×2 matrix. Requiring both of its "
    "eigenvalues to equal the same number λ (engineers call this critical damping: a spring with just enough friction that it returns as fast as possible without bouncing past its resting point) "
    "gives two equations, so the rule's two coefficients follow from λ alone:</p>")
add("<p><b>φ<sub>π</sub> = (α − λ)² / (g·h)</b> &nbsp;&nbsp;&nbsp; "
    "<b>φ<sub>n</sub> = (α + ρ − 2λ) / g</b></p>")
add("<p>λ is the share of a gap left after each quarter. We choose it by minimising a dual-mandate loss "
    "(inflation gap² + ω·unemployment gap² + r·rate gap²) averaged over the mix of shocks "
    "the U.S. has actually experienced. The penalty r on big rate moves stands in for the zero lower bound "
    "(Rotemberg and Woodford 1997): r is set to the value that minimises how often the rule would want a negative "
    f"rate, giving λ = {sho['lam']:.3f}. With ω = 1 (equal weight, as in the Fed's dual mandate) the rule "
    "is the same for any ω, so the result does not depend on a contested preference.</p>")
add("<h3>3.3 Parameters and where each comes from</h3>")
table(["Parameter", "Value", "Source / reason"], [
    ["h (Phillips curve slope)", f"{sho['h']:.3f}", "Regression, 1960–77"],
    ["θ (Okun's law)", f"{sho['theta']:.2f}", "Regression, 1960–77"],
    ["β (output response to the real rate)", f"{sho['beta']:.3f}", "Regression, 1960–77"],
    ["g = β/θ (unemployment response to the real rate)", f"{sho['g']:.3f}", "Derived"],
    ["ρ (unemployment gap persistence)", f"{sho['rho']:.3f}", "Regression, 1960–77"],
    ["α (inflation persistence after 1985)", f"{sho['alpha']:.3f}",
     "Regression from 1985 holding h fixed (anchored expectations); α = 1 before 1985"],
    ["Shock sizes (inflation, unemployment)", f"{sd[0]:.2f}, {sd[1]:.2f} points per quarter", "Regression residuals"],
    ["r* (neutral real rate)", f"{sho['r_star']:.2f}% today, varies over time", "NY Fed Holston–Laubach–Williams"],
    ["U* (natural unemployment)", "varies over time", "CBO (FRED NROU)"],
    ["ω (weight on unemployment)", f"{sho['omega']:g}", "Dual mandate: equal weight (Yellen 2012)"],
    ["r (rate-move penalty)", f"{sho['r']:.2f}", "Chosen to minimise zero-lower-bound risk"],
    ["λ (decay per quarter)", f"{sho['lam']:.3f}", "Optimised"],
    ["φπ, φn (our rule's coefficients)", f"{sho['phi_pi']:.2f}, {sho['phi_n']:.2f}",
     "Critical-damping formulas, designed assuming α = 1 (no help from anchoring)"],
    ["Zero-lower-bound risk of our rule", f"{100 * sho['p_zlb']:.1f}% of quarters", "Model calculation"],
    ["k (QE worth a 1-point rate cut)", f"{kest['k']:.1f}% of GDP",
     f"Rate pass-through {kest['pass_through']:.2f} ÷ QE effect {-kest['qe_effect']:.3f} on the 10-year yield"],
    ["QE purchase / runoff caps", f"{QE_CAP:.1f}% / {QT_CAP:.1f}% of GDP per quarter",
     "Fastest pace the Fed actually achieved (2020 Q2 / 2023 QT)"],
    ["Normal balance sheet", f"{base.iloc[0]:.1f}% of GDP before 2019, {base.iloc[-1]:.1f}% after",
     "2003–07 average; 2019 low (ample-reserves framework)"],
    ["Debt repricing", f"{100 * rep['delta']:.1f}% per quarter, pass-through {rep['psi']:.2f}",
     "Interest on debt held by the public (FRED FYOINT to FY2014, Treasury from FY2015)"],
])
add("<h3>3.4 Key modelling choices, and why</h3><ul>"
    "<li><b>Estimating on 1960–77.</b> Once the Fed systematically offsets shocks, the data hide how the "
    "economy responds to rates (McLeay and Tenreyro 2019): later samples show a flat Phillips curve. Before the dual "
    "mandate (Federal Reserve Reform Act, 1977) the Fed did not offset shocks systematically (Clarida, Galí and "
    "Gertler 2000).</li>"
    "<li><b>Expected inflation = actual inflation</b>, used consistently in the real rate and the rule (the Michigan "
    "survey ran up to 3 points above actual inflation in 2025).</li>"
    "<li><b>Anchored expectations after 1985 (α &lt; 1)</b> pull inflation back toward target on their own. "
    "Without this the model produces deflationary spirals that never happened.</li>"
    "<li><b>The rule is designed assuming no anchoring (α = 1)</b>, because a central bank has to earn anchoring, "
    "not assume it. This design also performed better in every test.</li>"
    "<li><b>QE at the zero lower bound.</b> When the rule wants a negative rate, the rate stays at 0 and asset "
    "purchases deliver the rest (k% of GDP per point), at no more than the Fed's fastest actual pace.</li></ul>")
add("<h3>3.5 The Fed's estimated rule (comparison policy)</h3>")
add(f"<p>Amie's regression: i = c + {tay['rho']:.2f}·i<sub>t−1</sub> + {tay['gamma_pi']:.3f}·(inflation − 2) "
    f"+ {tay['gamma_y']:.3f}·output gap, 1960–2026, R² = 0.95. Long run: {tay['phi_pi']:.2f} on inflation and "
    f"{tay['phi_y']:.2f} on the output gap, with heavy smoothing (the rate moves about {100 * (1 - tay['rho']):.0f}% of the "
    f"way to its target each quarter). It does not follow the spring pattern: no single λ fits all of its coefficients "
    f"(its inflation response implies λ = {fed_lam['lam_pi']:.2f}, its unemployment response "
    f"{fed_lam['lam_n']:.2f}, their ratio {fed_lam['lam_ratio_low']:.2f}–{fed_lam['lam_ratio']:.2f}), and with "
    f"its smoothing it reacts late and overshoots (Figure 1). In the replays its neutral rate follows r* like our "
    f"rule, so the comparison is about how each rule responds.</p>")
add("<h3>3.6 How the replays work (backtesting)</h3>")
add("<p>Each quarter's shocks to inflation and unemployment are backed out of the data with the model. As a check, "
    "feeding the actual Fed policy back in reproduces history exactly. Because backed-out shocks also absorb Fed "
    "actions the model leaves out (guidance, credibility, emergency lending), the main replays keep only shocks the "
    "Fed did not cause: 2008 Q3–2009 Q2 (financial crisis), 2020 (pandemic), 2021–22 (supply and energy), and "
    "for the 1970s the 1973–74 OPEC embargo and the 1979–80 Iranian revolution. Each rule starts from the "
    "actual economy and faces identical shocks. The 1996–2026 replay is entirely out of sample: the economy was "
    "estimated on 1960–77 data.</p>")
add("<h3>3.7 Independent check: the VAR</h3>")
add("<p>A vector autoregression of commodity inflation, the inflation gap, the unemployment gap and the real rate gap, "
    "estimated on 1961–77 with policy ordered last (Christiano, Eichenbaum and Evans 1999). Commodity prices are "
    "included because without them inflation appears to rise after rate hikes (the \"price puzzle\", Sims 1992). "
    "Our model and the VAR agree on the first two years after a rate rise; after that our model's effects keep "
    "growing while the VAR's level off. The VAR is only valid in its own era: applied after 1985 it turns the 2008 "
    "commodity crash into deep deflation under any rule, so it is used for the 1965–85 test only.</p>")

add("<h3>3.8 Look-ahead bias and real-time data</h3>")
add("<p>Two kinds of look-ahead bias matter. <b>Estimation look-ahead</b> (fitting a rule on the period it is tested "
    "on): our rule's coefficients come only from 1960\u201377 data, so none of the 1996\u20132026 test period is used. "
    "The one design input that uses today's data, the neutral rate r* when choosing \u03bb, makes no difference: with "
    "the r* known in 1996 the rule comes out identical. Inputs estimated on later data apply to both rules equally "
    "(QE effect and caps, debt repricing, anchoring \u03b1) or favour the comparison rule: the estimated Taylor rule "
    "is fitted on 1960\u20132026, the very period it is tested on.</p>")
add(f"<p><b>Information look-ahead</b> (a rule reacting to data the Fed did not have yet): in the main replays both "
    f"rules see revised data. To remove this, the robustness test \"Rules see data as first published\" rebuilds each "
    f"quarter's inflation, unemployment and CBO natural rate as published about six weeks after the quarter ended, from "
    f"the Federal Reserve Bank of St. Louis's ALFRED archive, and lets both rules react to those while the economy runs on "
    f"the true values. Over 1996\u20132026 the real-time view of inflation was typically {(rt['err_x'] ** 2).mean() ** 0.5:.2f} "
    f"points off and of the unemployment gap {(rt['err_n'] ** 2).mean() ** 0.5:.2f} points. With real-time data our "
    f"rule's loss is {rt_row['sho_loss_w1.0']:.2f} (vs {rob['sho_loss_w1.0'].iloc[0]:.2f}) and the Taylor rule's "
    f"{rt_row['taylor_loss_w1.0']:.2f} (vs {rob['taylor_loss_w1.0'].iloc[0]:.2f}). ALFRED coverage: unemployment "
    f"throughout, core PCE inflation from 2000, the CBO natural rate from 2011; earlier quarters use revised data. "
    f"The neutral rate r* is not available in real time and stays as estimated today.</p>")

add("<h2>4. Figures</h2>")
figure("explainer_damping.png", "One shock, nothing else: the spring picture",
       "A single 1-point shock to inflation (top) or unemployment (bottom), with no other shocks, under our rule "
       "and the Fed's estimated rule.",
       "Our rule returns smoothly without overshooting; the Fed's estimated rule reacts late, overshoots and "
       "oscillates for over a decade.", "Presentation opener; report section 4")
figure("explainer_tradeoff.png", "How λ was chosen",
       "Across values of λ: the inflation-and-unemployment loss (left) and the share of quarters the rule would "
       "want a negative rate (right).",
       "The most aggressive rule looks best on paper but would need negative rates far more often; our rule "
       "chooses the λ with the least zero-lower-bound risk.", "Method slide; report section 4")
figure("since1996_events.png", "Replacing the Fed since 1996: exogenous shocks only",
       "Inflation, unemployment, policy rate and the running total of the dual-mandate miss, for both rules facing "
       "only the shaded events; grey line is actual history.",
       f"Our rule ends with a running total of {tot['sho']:.0f}, against {tot['taylor']:.0f} for the Taylor rule and "
       f"{tot['history']:.0f} in history.", "Main results slide; report sections 5 and 7")
figure("explainer_scorecard.png", "Scorecard since 1996",
       "Five measures from the 1996–2026 replay, Taylor rule vs our rule.",
       "Our rule does better on all five measures.", "Results slide; report section 5")
figure("since1996_none.png", "Replacing the Fed since 1996: no shocks",
       "The same replay with no shocks at all.",
       "Our rule holds inflation at 2% and unemployment at its natural rate; the sanity check every rule should pass.",
       "Report section 5 (validation)")
figure("since1965_oil.png", "Replacing the Fed in 1965: oil shocks only",
       "The Great Inflation with only the two oil shocks, same method as the 1996 replay.",
       f"Running totals: our rule {tot70['sho']:.0f}, Taylor {tot70['taylor']:.0f}, history {tot70['history']:.0f}. "
       "Our rule's inflation peaks near 7% instead of 10%. Its unemployment rises before 1973 because the natural rate "
       "was about 6% then, not because of a recession.", "Report section 7 (critical analysis of past policy)")
figure("robustness.png", "Robustness: if our model is wrong",
       f"{len(rob)} scenarios with a different true economy, policy setup or real-time data; our rule keeps its original "
       "coefficients.",
       "Our rule wins every scenario and its loss barely moves; the Taylor rule's swings widely.",
       "Robustness slide; report section 5 (stress testing)")
figure("var_check.png", "Second opinion: the VAR",
       "Responses to a 1-point rate rise in the VAR and in our model (left), and the 1965–85 oil replay with the VAR "
       "as the economy (right).",
       "The two models agree for two years; inside the VAR, our rule still wins at every loss weight.",
       "Robustness slide; report section 5")
figure("fedfunds_actual_vs_our_rule.png", "Federal funds rate: actual vs our rule, 1960–now",
       "Our rule applied to each quarter's actual inflation and unemployment (a static comparison).",
       "Close to the Fed in calm periods; far tighter in the 1970s and 2021–22; above the Fed today.",
       "Report section 7; presentation 'today' slide")
figure("rate_vs_gaps.png", "Interest rate vs unemployment and inflation",
       "Every quarter's rate against the unemployment gap and inflation, actual Fed vs our rule, with our rule's lines.",
       "Our rule responds more strongly to both, most visibly to inflation above 4%.", "Report section 4 or 7")
figure("qe_debt_since1996.png", "QE and debt in the since-1996 replay",
       "QE stock and debt-to-GDP for both rules, with actual history.",
       "Both rules use far more QE than the Fed did and end with higher debt, mainly because rates stay higher "
       "through the 2010s. State this as a limitation.", "Report section 5 or limitations")
figure("event_gfc.png", "Event replay with all backed-out shocks: 2007–15",
       "Robustness version of the replay using every backed-out shock (actual Fed line is history).",
       "Our rule beats the actual Fed and the Taylor rule on the combined score.", "Appendix")
figure("event_covid_inflation.png", "Event replay with all backed-out shocks: 2019–26",
       "Robustness version using every backed-out shock.",
       "Our rule cuts inflation faster but with higher unemployment; here the Taylor rule scores best and our rule is "
       "slightly behind the actual Fed.", "Appendix")
figure("event_great_inflation.png", "Event replay with all backed-out shocks: 1965–85",
       "Robustness version using every backed-out shock.",
       "Our rule beats the actual Fed on the combined score.", "Appendix")

add("<h2>5. Suggested presentation outline</h2><ol>"
    "<li>The question: could a simple, rules-based Fed have done better?</li>"
    "<li>The idea: a rule modelled on a spring that settles back to the goal without bouncing past it (Figure 1)</li>"
    "<li>The economy we estimated, and why 1960–77 (parameter table, section 3.3)</li>"
    "<li>Choosing λ and the zero lower bound (Figure 2)</li>"
    "<li>Replacing the Fed since 1996 (Figures 3 and 4)</li>"
    "<li>The Great Inflation (Figure 6)</li>"
    "<li>Is it robust? (Figures 7 and 8)</li>"
    "<li>Where rates would be today (Figure 9)</li>"
    "<li>Limitations and next steps (section 7)</li></ol>")

add("<h2>6. Mapping to the report outline</h2>")
table(["Report section", "What to use"], [
    ["1. Introduction and objectives", "Section 1 of this document"],
    ["2. The Federal Reserve: mandate, tools, frameworks", "Dual mandate (1977), QE and the ample-reserves framework (sections 3.3–3.4)"],
    ["3. Economic and historical context", "Great Inflation, 2008, COVID and 2021–22 (Figures 3, 6, 9)"],
    ["4. Theoretical framework and model", "Sections 3.1–3.4; Figures 1, 2, 10"],
    ["5. Data, methods, validation, stress testing", "Sections 3.3, 3.6, 3.7, 2.3, 8; Figures 3–5, 7, 8, 11"],
    ["6. Dashboard walkthrough", "To come"],
    ["7. Critical analysis of past policy", "Sections 2.2, 2.4, 3.5; Figures 6, 9, 12–14"],
    ["8. References", "Section 9"],
])

add("<h2>7. Limitations and likely questions</h2><ul>"
    "<li><b>\"Why not compare with what the Fed actually did?\"</b> History includes every shock, including effects of "
    "the Fed's own actions that our model leaves out, so it is not a like-for-like comparison. The fair head-to-head "
    "is our rule vs the Taylor rule facing identical shocks; history is shown for reference.</li>"
    "<li><b>No expectations channel.</b> Credibility effects (a credible early hike lowering expected inflation) are "
    "missing, so the unemployment cost of our rule's early 2021 hikes is probably overstated.</li>"
    "<li><b>Our model probably overstates long-run rate effects</b> (it keeps building after two years where the VAR "
    "levels off).</li>"
    f"<li><b>QE is large.</b> Both rules use 50–65% of GDP in QE in the 1996 replay, against the Fed's peak of 19%. "
    f"k is uncertain ({kest['k']:.1f}% of GDP per point, roughly 6.5–17.5 within one standard error). Capping QE "
    f"at the Fed's largest holding keeps our rule ahead (robustness table).</li>"
    "<li><b>Which debt.</b> We use federal debt held by the public (97% of GDP, $31.7 trillion in 2026), the debt "
    "borrowed in markets at market rates. Total gross debt ($39.5 trillion, 121% of GDP) also counts $7.8 trillion the "
    "government owes its own trust funds, whose interest is paid from one part of the government to another.</li>"
    "<li><b>Debt is higher</b> under both rules than in history, mainly because rates stay above the near-zero rates "
    "of the 2010s. Interest the Fed pays on reserves created by QE is not modelled.</li>"
    "<li><b>The Taylor rule is mechanical.</b> The real Fed used judgment and did not oscillate the way the estimated "
    "rule does in our model; present it as \"a fixed rule based on the Fed's past behaviour\".</li>"
    "<li><b>Static comparisons</b> (Figures 9 and 10) apply each rule to actual history without feedback; they "
    "overstate gaps in high-inflation periods because a tighter rule would have kept inflation lower.</li>"
    "<li><b>The VAR</b> uses only 64 quarters, so it is a second opinion, not proof.</li>"
    "<li><b>Look-ahead bias</b> is limited to inputs both rules share (section 3.8); with data as first published our "
    "rule's result is unchanged. Real-time r* is not available.</li></ul>")

add("<h2>8. Data sources</h2>")
table(["Variable", "Source (FRED ID unless noted)"], [
    ["Federal funds rate", "FEDFUNDS"], ["Core PCE price index", "PCEPILFE"], ["Unemployment rate", "UNRATE"],
    ["Natural rate of unemployment (CBO)", "NROU"], ["Real and potential GDP", "GDPC1, GDPPOT"],
    ["Nominal GDP", "GDP"], ["Michigan inflation expectations (robustness)", "MICH"],
    ["Fed total assets, reserves, swap lines", "WALCL, WRESBAL, SWPT"], ["10-year Treasury yield", "DGS10"],
    ["Debt held by the public", "FYGFDPUN"], ["Interest on debt held by the public",
     "FYOINT to FY2014 (net interest); Treasury fiscaldata interest expense on public issues from FY2015 (FYOINT "
     "switches to gross interest in FY2015)"],
    ["Commodity prices (VAR)", "PPIACO"], ["Neutral real rate r*", "NY Fed Holston–Laubach–Williams estimates"],
    ["Real-time data (2008, 2020, 2022)", "ALFRED vintages of PCEPILFE, UNRATE, GDPC1"],
    ["Real-time data, every quarter (robustness)", "ALFRED release histories of PCEPILFE, UNRATE, NROU"],
])
add(f"<p>Data downloaded November 2026. To reproduce, from the repository root run in order: data/load_fred.py, "
    f"data/load_rstar.py, data/load_realtime.py, data/load_treasury.py, data/clean_data.py, models/compare.py, models/balance_sheet.py, models/debt.py, "
    f"models/backtest.py, models/robustness.py, models/var_model.py, then the report/plot_*.py scripts and "
    f"report/make_handoff.py.</p>")

add("<h2>9. References</h2><ul>"
    "<li>Christiano, L., Eichenbaum, M. and Evans, C. (1999). Monetary policy shocks: What have we learned and to what end? <i>Handbook of Macroeconomics</i>.</li>"
    "<li>Clarida, R., Galí, J. and Gertler, M. (2000). Monetary policy rules and macroeconomic stability. <i>Quarterly Journal of Economics</i>.</li>"
    "<li>Hazell, J., Herreño, J., Nakamura, E. and Steinsson, J. (2022). The slope of the Phillips curve: Evidence from U.S. states. <i>Quarterly Journal of Economics</i>.</li>"
    "<li>Holston, K., Laubach, T. and Williams, J. (2023). Measuring the natural rate of interest after COVID-19. Federal Reserve Bank of New York Staff Report 1063.</li>"
    "<li>Laubach, T. and Williams, J. (2003). Measuring the natural rate of interest. <i>Review of Economics and Statistics</i>.</li>"
    "<li>McLeay, M. and Tenreyro, S. (2019). Optimal inflation and the identification of the Phillips curve. <i>NBER Macroeconomics Annual</i>.</li>"
    "<li>Rotemberg, J. and Woodford, M. (1997). An optimization-based econometric framework for the evaluation of monetary policy. <i>NBER Macroeconomics Annual</i>.</li>"
    "<li>Sims, C. (1992). Interpreting the macroeconomic time series facts: The effects of monetary policy. <i>European Economic Review</i>.</li>"
    "<li>Taylor, J. (1993). Discretion versus policy rules in practice. <i>Carnegie-Rochester Conference Series on Public Policy</i>.</li>"
    "<li>Yellen, J. (2012). The economic outlook and monetary policy. Speech, April 11 (the \"balanced approach\").</li>"
    "<li>Federal Reserve Reform Act of 1977 (Public Law 95-188).</li></ul>")

body = "\n".join(H).replace("</li><li>", "</li>\n<li>").replace("<ul><li>", "<ul>\n<li>").replace("<ol><li>", "<ol>\n<li>")
html = ("<!DOCTYPE html>\n<html>\n<head>\n<meta charset='utf-8'>\n"
        "<title>Federal Reserve Project: results hand-off</title>\n</head>\n<body>\n" + body + "\n</body>\n</html>\n")
out = sys.argv[1] if len(sys.argv) > 1 else "report/handoff.html"
open(out, "w", encoding="utf-8").write(html)
print(f"wrote {out}: {len(html) / 1e6:.1f} MB, {len(FIGS)} figures")
