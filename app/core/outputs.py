"""Every number the dashboard shows, read from the files the models write to data/output/.

One function per step of the walkthrough, in order:

    today()          step 1  today's rate (or any what-if inputs): our rule, the Taylor rule, the Fed
    spring()         step 2  one shock, nothing else, at any speed of return     (slides 8 and 13)
    simulate()       step 3  any mix of shocks, both rules                        <- models/scenario.py
    replay()         step 4  1996-2026 and the Great Inflation                    <- models/backtest.py
    stress_tests()   step 5  13 robustness checks                                 <- models/robustness.py
    costs()          step 6  QE and debt paths                                    <- models/backtest.py

The slide deck uses the same files, so at the default settings the dashboard shows the slides' numbers.
"""

from __future__ import annotations

import contextlib
import json
import sys
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "output"
CLEAN = ROOT / "data" / "clean" / "quarterly.csv"
sys.path.insert(0, str(ROOT / "models"))

import scenario as sc  # noqa: E402  (models/ is on the path from here on)
from sho_rule import gains, lam_max  # noqa: E402

PI_STAR = 2.0
# How much the score counts unemployment misses relative to inflation misses (omega), as in the backtests
PRIORITIES = {"Inflation first": 0.25, "Balanced": 1.0, "Jobs first": 4.0}


def _csv(name: str, **kw) -> pd.DataFrame:
    """Takes a file name in data/output/ and read_csv options. Returns the frame."""
    return pd.read_csv(OUTPUT_DIR / name, **kw)


def _loss(x: pd.Series, n: pd.Series, omega: float = 1.0) -> pd.Series:
    """Takes inflation and unemployment gaps and omega. Returns the running total of x² + omega·n²."""
    return (x ** 2 + omega * n ** 2).cumsum()


@lru_cache(maxsize=None)
def quarterly() -> pd.DataFrame:
    """Takes nothing. Returns the clean quarterly dataset."""
    return pd.read_csv(CLEAN, index_col=0, parse_dates=True)


@lru_cache(maxsize=1)
def calibration() -> dict:
    """Takes nothing. Returns scenario.calibrate(): the economy, both rules and today's state (cached)."""
    with contextlib.chdir(ROOT):
        return sc.calibrate()


@lru_cache(maxsize=1)
def rule() -> dict:
    """Takes nothing. Returns our rule's parameters (sho_params.json) and the estimated Taylor rule's."""
    ours = json.loads((OUTPUT_DIR / "sho_params.json").read_text())["sho"]
    taylor = _csv("taylor_rule_long_run_coefficients.csv", index_col=0)["value"].to_dict()
    return {"ours": ours, "taylor": taylor}


# ---- Step 1: today -------------------------------------------------------------------------------

def today(infl: float | None = None, unrate: float | None = None) -> dict:
    """Our rule's rate, built up in the deck's formula i = r* + π + φπ·x − φn·n.

    Takes inflation and unemployment (%); None means the latest data. Returns dict: as_of, infl, unrate,
    u_star, fed, ours, taylor (estimated rule, next quarter; it closes 10% of the gap each quarter), parts
    [(label, value, why)] that add up to ours, above_since (first quarter of the current run of
    inflation above 2%) and data (the latest inflation and unemployment).
    """
    cal, p = calibration(), rule()
    q = quarterly()
    data_infl, data_un = PI_STAR + cal["x"], cal["u_star"] + cal["n"]
    infl = data_infl if infl is None else infl
    unrate = data_un if unrate is None else unrate
    x, n = infl - PI_STAR, unrate - cal["u_star"]
    t, o = p["taylor"], p["ours"]
    # Okun's law moves the output gap with unemployment, so what-if inputs move the Taylor rule too
    y_gap = float(q["y_gap"].dropna().loc[:cal["quarter"]].iloc[-1]) - o["theta"] * (n - cal["n"])
    taylor = t["intercept"] + t["rho"] * cal["rate"] + t["gamma_pi"] * x + t["gamma_y"] * y_gap
    hist = q["infl"].dropna().loc[:cal["quarter"]]
    at_or_below = hist[hist <= PI_STAR]
    above_since = hist[hist.index > at_or_below.index[-1]].index[0] if len(at_or_below) else hist.index[0]
    parts = [
        ("Neutral rate", cal["rstar"], "where rates sit when the economy is balanced"),
        ("Inflation", infl, "keeps the real rate steady as prices rise"),
        ("Inflation gap", o["phi_pi"] * x, f"0.90 × {x:+.1f} pts vs the 2% target"),
        ("Jobs gap", -o["phi_n"] * n, f"−2.33 × {n:+.1f} pts vs the natural rate"),
    ]
    return {"as_of": cal["quarter"], "infl": infl, "unrate": unrate, "u_star": cal["u_star"],
            "fed": cal["rate"], "ours": sum(v for _, v, _ in parts), "taylor": max(0.0, taylor),
            "parts": parts, "above_since": above_since, "data": (data_infl, data_un)}


# ---- Step 2: one shock, nothing else ---------------------------------------------------------------

SPRING_QUARTERS = 60


def our_lambda() -> float:
    """Takes nothing. Returns our rule's chosen speed: the share of a gap left after each quarter."""
    return rule()["ours"]["lam"]


def max_lambda() -> float:
    """Takes nothing. Returns the slowest speed the rule's design allows."""
    o = rule()["ours"]
    return lam_max(o["rho"], o["design_alpha"])


def spring(shock: str, lam: float | None = None) -> dict:
    """One 1-point shock and nothing else, in the model economy (the deck's slides 8 and 13).

    Takes "inflation" (inflation starts 1 point above target) or "unemployment" (1 point above its
    natural rate), and our rule's speed lam (None: the chosen one). Returns {"ours", "taylor"}: frames
    by quarter with x, n and i (rate vs neutral), plus "gains" (phi_pi, phi_n). Same recursion as
    report/plot_explainer.py.
    """
    p = rule()
    o, t = p["ours"], p["taylor"]
    lam = o["lam"] if lam is None else lam
    phi_pi, phi_n = gains(lam, o["h"], o["g"], o["rho"], o["design_alpha"])
    out = {"gains": (phi_pi, phi_n)}
    for name in ("ours", "taylor"):
        x, n = (1.0, 0.0) if shock == "inflation" else (0.0, 1.0)
        prev, rows = 0.0, []
        for _ in range(SPRING_QUARTERS + 1):
            if name == "taylor":
                i = t["rho"] * prev + t["gamma_pi"] * x - t["gamma_y"] * o["theta"] * n
            else:
                i = x + phi_pi * x - phi_n * n
            rows.append({"x": x, "n": n, "i": i})
            x, n, prev = o["design_alpha"] * x - o["h"] * n, o["rho"] * n + o["g"] * (i - x), i
        out[name] = pd.DataFrame(rows)
    return out


# ---- Step 3: shock simulator ---------------------------------------------------------------------------

SIM_QUARTERS = 40
# key in scenario.SHOCKS: (button label, one plain sentence, what the size slider measures)
SHOCKS = {
    "energy": ("Oil price spike", "Energy prices jump: inflation rises while the economy slows.",
               "Inflation push (pts)"),
    "demand": ("Recession", "People and firms stop spending: unemployment rises, inflation falls.",
               "Unemployment push (pts)"),
    "financial": ("Financial panic", "Credit freezes and investors rush to the dollar. 2008 was a 3.",
                  "Severity (2008 = 3)"),
    "tariff": ("Tariffs", "Import taxes push prices up and strengthen the dollar.", "Inflation push (pts)"),
    "treasury": ("Bond market scare", "Investors demand more to hold U.S. debt; long-term rates jump.",
                 "Extra yield demanded (pts)"),
}
# Crises to replay: {shock: (size, quarters)}, as in scenario.PRESETS
CRISES = {"2008 crisis": "2008-like", "2020 pandemic": "2020-like", "2022 inflation": "2022-like"}


@lru_cache(maxsize=256)
def simulate(shocks: tuple[tuple[str, float, int, int], ...], start: str = "calm",
             gradual: bool = False) -> dict[str, pd.DataFrame]:
    """Any mix of shocks, under both rules.

    Takes shocks ((kind, size, quarters it lasts, quarter it starts), ...), start ("calm": inflation at
    2% and unemployment at its natural rate; "today": the latest data) and gradual (rates move at most
    50bp per meeting; off, as in the backtests behind the deck). Returns {"ours", "taylor"}:
    scenario.run() frames over SIM_QUARTERS.
    """
    s = sc.Settings(gradual=gradual, from_today=start == "today", horizon=SIM_QUARTERS,
                    shocks=tuple(sc.Shock(k, size, q, st) for k, size, q, st in shocks if size > 0))
    return sc.compare(calibration(), s)


def crisis(name: str) -> list[tuple[str, float, int, int]]:
    """Takes a key of CRISES. Returns its shocks as [(kind, size, quarters, start)]."""
    return [(k, size, q, 1) for k, (size, q) in sc.PRESETS[CRISES[name]].items()]


# ---- Step 4: track record --------------------------------------------------------------------------------

PERIODS = {
    "1996–2026": dict(rules="backtest_since1996_events.csv", history="backtest_since1996_history.csv",
                      shades=[("2008-07-01", "2009-04-01", "2008–09 crisis"),
                              ("2020-01-01", "2022-10-01", "Pandemic and supply shock")]),
    "Great Inflation, 1965–85": dict(rules="backtest_1970s_oil.csv", history="backtest_1970s_history.csv",
                                     shades=[("1973-10-01", "1974-10-01", "OPEC embargo"),
                                             ("1979-04-01", "1980-04-01", "Iranian revolution")]),
}


def replay(period: str, omega: float = 1.0) -> dict:
    """History replayed with each rule in charge, facing only shocks the Fed did not cause.

    Takes a key of PERIODS and omega. Returns dict of DataFrames by date with columns ours, taylor,
    history: "miss" (running total of x² + omega·n²), "infl", "unrate", "rate"; and "shades".
    """
    spec = PERIODS[period]
    r = _csv(spec["rules"], parse_dates=["date"])
    h = _csv(spec["history"], parse_dates=["date"]).set_index("date")
    rules = {name: g.set_index("date") for name, g in r.groupby("policy")}
    ours, taylor = rules["sho"], rules["taylor"]
    out = {
        "miss": pd.DataFrame({"ours": _loss(ours["x"], ours["n"], omega), "taylor": _loss(taylor["x"], taylor["n"], omega),
                              "history": _loss(h["infl"] - PI_STAR, h["unrate"] - h["u_star"], omega)}),
        "infl": pd.DataFrame({"ours": ours["infl"], "taylor": taylor["infl"], "history": h["infl"]}),
        "unrate": pd.DataFrame({"ours": ours["unrate"], "taylor": taylor["unrate"], "history": h["unrate"]}),
        "rate": pd.DataFrame({"ours": ours["rate"], "taylor": taylor["rate"], "history": h["fedfunds"]}),
        "u_star": h["u_star"],
        "shades": [(pd.Timestamp(a), pd.Timestamp(b), label) for a, b, label in spec["shades"]],
    }
    return out


# ---- Step 5: stress tests ----------------------------------------------------------------------------------

# rows the deck shows on slide 14, by the scenario name in robustness.csv
DECK_ROWS = {
    "Estimated economy": "Baseline economy",
    "Phillips curve twice as steep (h × 2)": "Phillips curve twice as steep",
    "Rates half as powerful (g × 0.5)": "Interest rates half as powerful",
    "No anchoring after 1985 (α = 1)": "No inflation anchoring",
    "QE size capped at the Fed's largest (19% of GDP)": "QE capped at 19% of GDP",
    "Rules see data as first published (ALFRED)": "Real-time economic data",
}


def stress_tests(omega: float = 1.0) -> pd.DataFrame:
    """Takes omega (0.25, 1 or 4). Returns DataFrame: label, taylor, ours (average loss), wins (at every
    omega), on_slide, zlb_taylor, zlb_ours (quarters at zero rates)."""
    r = _csv("robustness.csv")
    w = {0.25: "0.25", 1.0: "1.0", 4.0: "4.0"}[omega]
    return pd.DataFrame({
        "label": r["scenario"].map(DECK_ROWS).fillna(r["scenario"]),
        "taylor": r[f"taylor_loss_w{w}"], "ours": r[f"sho_loss_w{w}"],
        "wins": r["sho_better_all_weights"], "on_slide": r["scenario"].isin(DECK_ROWS),
        "zlb_taylor": r["taylor_quarters_at_zlb"], "zlb_ours": r["sho_quarters_at_zlb"],
    })


# ---- Step 6: costs -----------------------------------------------------------------------------------------

def costs() -> dict:
    """1996-2026 replay: bond holdings (QE) and public debt, % of GDP.

    Takes nothing. Returns dict: "qe" and "debt" (DataFrames by date: ours, taylor, history) and the
    deck's slide-15 numbers: qe_ours, qe_history (the Fed's actual peak), debt_ours, debt_taylor,
    debt_history (actual, latest).
    """
    e = _csv("backtest_since1996_events.csv", parse_dates=["date"])
    rules = {name: g.set_index("date") for name, g in e.groupby("policy")}
    full = _csv("backtest_full.csv", parse_dates=["date"])
    actual = full[(full["policy"] == "actual") & (full["date"] >= e["date"].min())].set_index("date")
    s = _csv("backtest_scores.csv").set_index(["event", "shocks", "policy"])
    ours = s.loc[("since1996", "events", "sho")]
    frame = lambda col: pd.DataFrame({"ours": rules["sho"][col], "taylor": rules["taylor"][col],  # noqa: E731
                                      "history": actual[col]})
    return {"qe": frame("qe_gdp"), "debt": frame("debt_gdp"),
            "qe_ours": ours["peak_qe_gdp"], "qe_history": s.loc[("gfc", "all", "actual"), "peak_qe_gdp"],
            "debt_ours": ours["end_debt_gdp"], "debt_taylor": s.loc[("since1996", "events", "taylor"), "end_debt_gdp"],
            "debt_history": s.loc[("covid_inflation", "all", "actual"), "end_debt_gdp"]}
