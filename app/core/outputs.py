"""Every number the dashboard shows, read from the files the models write to data/output/.

One function per step of the walkthrough, in order:

    today()          step 1  today's rate: our rule, the estimated Taylor rule and the Fed
    spring()         step 2  one shock, nothing else (slides 8 and 13)
    simulate()       step 3  a shock of your choice, both rules     <- models/scenario.py
    track_record()   step 4  1996-2026 and the Great Inflation      <- models/backtest.py (slides 10-11)
    stress_tests()   step 5  13 robustness checks                   <- models/robustness.py (slide 14)
    tradeoffs()      step 6  QE and debt costs                      <- models/backtest.py (slide 15)

The slide deck uses the same files, so the dashboard and the slides show the same numbers.
"""

from __future__ import annotations

import contextlib
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "output"
CLEAN = ROOT / "data" / "clean" / "quarterly.csv"
sys.path.insert(0, str(ROOT / "models"))

import scenario as sc  # noqa: E402  (models/ is on the path from here on)

PI_STAR = 2.0


def _csv(name: str, **kw) -> pd.DataFrame:
    """Takes a file name in data/output/ and read_csv options. Returns the frame."""
    return pd.read_csv(OUTPUT_DIR / name, **kw)


def _loss(x: pd.Series, n: pd.Series) -> pd.Series:
    """Takes inflation and unemployment gaps. Returns the running total of the dual-mandate miss x² + n²."""
    return (x ** 2 + n ** 2).cumsum()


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

def today() -> dict:
    """Today's rate under our rule, built up in the deck's formula i = r* + π + φπ·x − φn·n.

    Takes nothing. Returns dict: as_of, infl, unrate, u_star, fed, ours, taylor (estimated rule, next
    quarter: it closes 10% of the gap each quarter), parts [(label, value, why)] that add up to ours,
    and above_since (first quarter of the current run of inflation above 2%).
    """
    cal, p = calibration(), rule()
    q = quarterly()
    infl, x, n = PI_STAR + cal["x"], cal["x"], cal["n"]
    push_infl = p["ours"]["phi_pi"] * x
    push_jobs = -p["ours"]["phi_n"] * n
    t = p["taylor"]
    y_gap = float(q["y_gap"].dropna().loc[:cal["quarter"]].iloc[-1])
    taylor = t["intercept"] + t["rho"] * cal["rate"] + t["gamma_pi"] * x + t["gamma_y"] * y_gap
    unrate = cal["u_star"] + n
    hist = q["infl"].dropna().loc[:cal["quarter"]]
    at_or_below = hist[hist <= PI_STAR]
    above_since = hist[hist.index > at_or_below.index[-1]].index[0] if len(at_or_below) else hist.index[0]
    parts = [
        ("Neutral rate", cal["rstar"], "where rates sit when the economy is balanced"),
        ("Inflation now", infl, "keeps the real rate from falling as prices rise"),
        ("Inflation too high" if x >= 0 else "Inflation too low", push_infl,
         f"{abs(x):.1f} pts {'above' if x >= 0 else 'below'} the 2% target"),
        ("Jobs market tight" if n < 0 else "Jobs market weak", push_jobs,
         f"unemployment {abs(n):.1f} pts {'below' if n < 0 else 'above'} its natural rate"),
    ]
    return {"as_of": cal["quarter"], "infl": infl, "unrate": unrate, "u_star": cal["u_star"],
            "fed": cal["rate"], "ours": sum(v for _, v, _ in parts), "taylor": max(0.0, taylor),
            "parts": parts, "above_since": above_since}


# ---- Step 2: one shock, nothing else ---------------------------------------------------------------

SPRING_QUARTERS = 60


def spring(shock: str) -> dict[str, pd.DataFrame]:
    """One 1-point shock and nothing else, in the model economy (the deck's slides 8 and 13).

    Takes "inflation" (inflation starts 1 point above target) or "unemployment" (1 point above its
    natural rate). Returns {"ours", "taylor"}: frames by quarter with x, n and i (rate vs neutral).
    Same recursion as report/plot_explainer.py.
    """
    p = rule()
    o, t = p["ours"], p["taylor"]
    out = {}
    for name in ("ours", "taylor"):
        x, n = (1.0, 0.0) if shock == "inflation" else (0.0, 1.0)
        prev, rows = 0.0, []
        for _ in range(SPRING_QUARTERS + 1):
            if name == "taylor":
                i = t["rho"] * prev + t["gamma_pi"] * x - t["gamma_y"] * o["theta"] * n
            else:
                i = x + o["phi_pi"] * x - o["phi_n"] * n
            rows.append({"x": x, "n": n, "i": i})
            x, n, prev = o["design_alpha"] * x - o["h"] * n, o["rho"] * n + o["g"] * (i - x), i
        out[name] = pd.DataFrame(rows)
    return out


# ---- Step 3: shock simulator ---------------------------------------------------------------------------

SIM_QUARTERS = 40
SIZES = {"Small": 0.5, "Medium": 1.0, "Large": 2.0}
# key in scenario.SHOCKS: button label, one plain sentence
SHOCKS = {
    "energy": ("Oil price spike", "Energy prices jump. Inflation rises and the economy slows at the same time."),
    "demand": ("Recession", "People and firms stop spending. Unemployment rises and inflation falls."),
    "financial": ("Financial panic", "Credit freezes, as in 2008. Firms lay off workers; investors rush to the dollar."),
    "tariff": ("Tariffs", "Import taxes push prices up for over a year."),
    "treasury": ("Bond market scare", "Investors demand more to hold U.S. debt, so long-term borrowing costs jump."),
}


def simulate(kind: str, size: str) -> dict[str, pd.DataFrame]:
    """One shock hitting a calm economy (inflation at 2%, unemployment at its natural rate).

    Takes a key of SHOCKS and a key of SIZES. Returns {"ours", "taylor"}: scenario.run() frames over
    SIM_QUARTERS, with the rule moving in one step each quarter, as in the backtests behind the deck.
    """
    spec = sc.SHOCKS[kind]
    shock = sc.Shock(kind, spec["size"] * SIZES[size], spec["quarters"], 1)
    s = sc.Settings(gradual=False, from_today=False, horizon=SIM_QUARTERS, shocks=(shock,))
    return sc.compare(calibration(), s)


# ---- Step 4: track record --------------------------------------------------------------------------------

def track_record() -> pd.DataFrame:
    """1996-2026 replay facing the same shocks (deck slide 10).

    Takes nothing. Returns DataFrame by date: running total miss for ours, taylor and history.
    """
    e = _csv("backtest_since1996_events.csv", parse_dates=["date"])
    h = _csv("backtest_since1996_history.csv", parse_dates=["date"]).set_index("date")
    out = {name: _loss(g["x"], g["n"]).set_axis(g["date"]) for name, g in e.groupby("policy")}
    out["history"] = _loss(h["infl"] - PI_STAR, h["unrate"] - h["u_star"])
    return pd.DataFrame({"ours": out["sho"], "taylor": out["taylor"], "history": out["history"]})


def great_inflation() -> dict:
    """1965-85 facing only the two oil shocks (deck slide 11).

    Takes nothing. Returns dict: infl (DataFrame by date: ours, taylor, history), miss {name: total},
    peak {name: peak inflation}.
    """
    o = _csv("backtest_1970s_oil.csv", parse_dates=["date"])
    h = _csv("backtest_1970s_history.csv", parse_dates=["date"]).set_index("date")
    rules = {name: g.set_index("date") for name, g in o.groupby("policy")}
    infl = pd.DataFrame({"ours": rules["sho"]["infl"], "taylor": rules["taylor"]["infl"], "history": h["infl"]})
    miss = {"ours": _loss(rules["sho"]["x"], rules["sho"]["n"]).iloc[-1],
            "taylor": _loss(rules["taylor"]["x"], rules["taylor"]["n"]).iloc[-1],
            "history": _loss(h["infl"] - PI_STAR, h["unrate"] - h["u_star"]).iloc[-1]}
    return {"infl": infl, "miss": miss, "peak": infl.max().to_dict()}


def since1996_stats() -> pd.DataFrame:
    """Takes nothing. Returns the deck's slide-10 table: rows of (label, taylor, ours)."""
    s = _csv("backtest_scores.csv").query("event == 'since1996' and shocks == 'events'").set_index("policy")
    rows = [("Average loss (equal weights)", "loss_w1.0", "{:.2f}"),
            ("Typical inflation miss (pts)", "infl_rms", "{:.2f}"),
            ("Typical unemployment miss (pts)", "ugap_rms", "{:.2f}"),
            ("Quarters stuck at zero rates", "quarters_at_zlb", "{:.0f}")]
    return pd.DataFrame([(label, fmt.format(s.at["taylor", col]), fmt.format(s.at["sho", col]))
                         for label, col, fmt in rows], columns=["label", "taylor", "ours"])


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


def stress_tests() -> pd.DataFrame:
    """Takes nothing. Returns DataFrame: label, taylor, ours (equal-weight loss), wins, on_slide."""
    r = _csv("robustness.csv")
    return pd.DataFrame({
        "label": r["scenario"].map(DECK_ROWS).fillna(r["scenario"]),
        "taylor": r["taylor_loss_w1.0"], "ours": r["sho_loss_w1.0"],
        "wins": r["sho_better_all_weights"], "on_slide": r["scenario"].isin(DECK_ROWS),
    })


# ---- Step 6: trade-offs ----------------------------------------------------------------------------------

def tradeoffs() -> dict:
    """Takes nothing. Returns dict: peak QE stock and 2026 debt (% of GDP): ours, Taylor (debt) and history (deck slide 15)."""
    s = _csv("backtest_scores.csv").set_index(["event", "shocks", "policy"])
    ours = s.loc[("since1996", "events", "sho")]
    return {"qe_ours": ours["peak_qe_gdp"], "qe_history": s.loc[("gfc", "all", "actual"), "peak_qe_gdp"],
            "debt_ours": ours["end_debt_gdp"], "debt_taylor": s.loc[("since1996", "events", "taylor"), "end_debt_gdp"],
            "debt_history": s.loc[("covid_inflation", "all", "actual"), "end_debt_gdp"]}
