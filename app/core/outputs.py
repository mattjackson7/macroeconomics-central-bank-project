"""Every number the dashboard shows, read from the files the models write to data/output/.

One function per step of the walkthrough, in order:

    today()          step 1  today's rate (or any what-if inputs): our rule, the Taylor rule, the Fed
    story()          step 2  one shock, nothing else, told in five moments         (slides 8 and 13)
    simulate()       step 3  any mix of shocks, both rules                        <- models/scenario.py
    replay()         step 4  1996-2026 and the Great Inflation                    <- models/backtest.py
    stress_tests()   step 5  13 robustness checks                                 <- models/robustness.py
    costs()          step 5  QE and debt paths                                    <- models/backtest.py

The slide deck uses the same files, so at the default settings the dashboard shows the slides' numbers.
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
from sho_rule import gains  # noqa: E402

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

def _signed(v: float) -> str:
    """Takes a number. Returns it with one decimal, a sign and a true minus (+1.1, −0.3)."""
    return f"{v:+.1f}".replace("-", "−")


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
        ("Inflation gap", o["phi_pi"] * x, f"0.90 × ({_signed(x)}) inflation vs 2% target"),
        ("Jobs gap", -o["phi_n"] * n, f"−2.33 × ({_signed(n)}) unemployment vs natural"),
    ]
    return {"as_of": cal["quarter"], "infl": infl, "unrate": unrate, "u_star": cal["u_star"],
            "fed": cal["rate"], "ours": sum(v for _, v, _ in parts), "taylor": max(0.0, taylor),
            "parts": parts, "above_since": above_since, "data": (data_infl, data_un)}


MEETING_STEP = 0.5   # the most a careful central bank moves at one meeting (points)


def decision(target: float, current: float, step: float = MEETING_STEP) -> dict:
    """What a rule tells the next policy meeting to do.

    Takes the rule's rate, the current policy rate (both %) and the largest move per meeting. Returns
    dict: action ("Raise", "Cut" or "Hold": within an eighth of a point), move (points, in quarter-point
    steps, at most step), next (the rate after the meeting), gap (target − current) and meetings (how many
    meetings at that pace to reach the target).
    """
    target = max(target, 0.0)
    gap = target - current
    if abs(gap) < 0.125:
        return {"action": "Hold", "move": 0.0, "next": current, "gap": gap, "meetings": 0}
    move = float(np.sign(gap)) * min(step, round(abs(gap) * 4) / 4)
    return {"action": "Raise" if gap > 0 else "Cut", "move": move, "next": current + move, "gap": gap,
            "meetings": int(np.ceil(abs(gap) / step - 1e-9))}


# ---- Step 2: why it wins (one shock, nothing else) -----------------------------------------------------

STORY_QUARTERS = 60
# key: (button label, starting inflation gap, starting unemployment gap)
STORY_SHOCKS = {
    "infl_up": ("Inflation too high", 1.0, 0.0),
    "infl_down": ("Inflation too low", -1.0, 0.0),
    "unemp_up": ("Unemployment too high", 0.0, 1.0),
    "unemp_down": ("Unemployment too low", 0.0, -1.0),
}


def our_lambda() -> float:
    """Takes nothing. Returns our rule's chosen speed: the share of a gap left after each quarter."""
    return rule()["ours"]["lam"]


def spring(shock: str, lam: float | None = None) -> dict:
    """One 1-point shock and nothing else, in the model economy (the deck's slides 8 and 13).

    Takes a key of STORY_SHOCKS and our rule's speed lam (None: the chosen one). Returns {"ours",
    "taylor"}: frames by quarter with x, n, i (rate vs neutral) and loss (x² + n² that quarter), plus
    "gains" (phi_pi, phi_n). Same recursion as report/plot_explainer.py.
    """
    p = rule()
    o, t = p["ours"], p["taylor"]
    lam = o["lam"] if lam is None else lam
    phi_pi, phi_n = gains(lam, o["h"], o["g"], o["rho"], o["design_alpha"])
    out = {"gains": (phi_pi, phi_n)}
    for name in ("ours", "taylor"):
        _, x, n = STORY_SHOCKS[shock]
        prev, rows = 0.0, []
        for _ in range(STORY_QUARTERS + 1):
            if name == "taylor":
                i = t["rho"] * prev + t["gamma_pi"] * x - t["gamma_y"] * o["theta"] * n
            else:
                i = x + phi_pi * x - phi_n * n
            rows.append({"x": x, "n": n, "i": i, "loss": x * x + n * n})
            x, n, prev = o["design_alpha"] * x - o["h"] * n, o["rho"] * n + o["g"] * (i - x), i
        out[name] = pd.DataFrame(rows)
    return out


def settled(f: pd.DataFrame, tol: float = 0.1) -> int | None:
    """Takes a spring() frame. Returns the first quarter after which both gaps stay within tol, or None."""
    outside = f.index[(f["x"].abs() >= tol) | (f["n"].abs() >= tol)]
    q = 0 if len(outside) == 0 else int(outside[-1]) + 1
    return q if q < len(f) else None


def _pts(v: float) -> str:
    """Takes a gap. Returns it as '+1.4', '−0.2' or '0.0' (no sign on zero)."""
    return "0.0" if abs(v) < 0.05 else f"{v:+.1f}".replace("-", "−")


def _gaps(row) -> str:
    """Takes a spring() row. Returns 'inflation is +1.4 and unemployment −0.2 pts from target'."""
    return f"inflation is {_pts(row['x'])} and unemployment {_pts(row['n'])} pts from target"


def story(shock: str) -> list[dict]:
    """The five moments of the guided story, every number computed from spring().

    Takes a key of STORY_SHOCKS. Returns [{title, text, q (quarter to reveal up to)}].
    """
    paths = spring(shock)
    ours, tay = paths["ours"], paths["taylor"]
    label, x0, n0 = STORY_SHOCKS[shock]
    var = "Inflation" if x0 else "Unemployment"
    where = "above" if (x0 or n0) > 0 else "below"
    target = "the 2% target" if x0 else "its natural rate"
    move = lambda v: "raises" if v > 0 else "cuts"  # noqa: E731
    # Taylor's worst quarter; then, once that gap has crossed zero, its worst quarter on the other side
    q1 = int(tay["loss"].iloc[1:].idxmax())
    var2 = "x" if abs(tay.at[q1, "x"]) >= abs(tay.at[q1, "n"]) else "n"
    name2 = "inflation" if var2 == "x" else "unemployment"
    crossed = tay.index[(tay.index > q1) & (tay[var2] * tay.at[q1, var2] < 0)]
    swung = len(crossed) > 0
    q2 = int(tay["loss"].loc[crossed[0]:].idxmax()) if swung else int(tay["loss"].iloc[q1 + 8:].idxmax())
    s_ours = settled(ours)
    ours_past = max(0.0, -min(ours["x"].min() * (1 if x0 >= 0 else -1), 0) if x0 else 0.0,
                    -min(ours["n"].min() * (1 if n0 >= 0 else -1), 0) if n0 else 0.0)
    total = {k: paths[k]["loss"].sum() for k in ("ours", "taylor")}
    return [
        {"title": "The shock hits",
         "text": f"{var} {'jumps' if where == 'above' else 'falls'} 1 point {where} {target}. Nothing else happens. Both rules see exactly the same "
                 "thing; watch what each one does about it.", "q": 0},
        {"title": "The first move",
         "text": f"Our rule {move(ours.at[0, 'i'])} rates by <b>{abs(ours.at[0, 'i']):.1f} points</b> at once. "
                 f"The Taylor rule {move(tay.at[0, 'i'])} by just {abs(tay.at[0, 'i']):.1f}: it closes only about 10% "
                 "of the gap to its target each quarter.", "q": 1},
        {"title": "Falling behind",
         "text": f"Interest rates work with a delay, so a slow start lets the problem grow. By quarter {q1}, under the "
                 f"Taylor rule {_gaps(tay.loc[q1])}. Under our rule {_gaps(ours.loc[q1])}.", "q": q1},
        {"title": "Overcorrecting",
         "text": (f"Having fallen behind, the Taylor rule now pushes too hard for too long. By quarter {q2}, {name2} "
                  f"has swung {abs(tay.at[q2, var2]):.1f} points past target the other way." if swung else
                  f"The Taylor rule is still {abs(tay.at[q2, var2]):.1f} points off target on {name2} by quarter {q2}.")
                 + (f" Our rule was back on target by quarter {s_ours}" if s_ours is not None else "")
                 + (f", never swinging more than {ours_past:.2f} points past it." if ours_past >= 0.05 else
                    ", without swinging past it." if s_ours is not None else ""),
         "q": q2},
        {"title": "The score",
         "text": f"Add up every quarter's miss, (inflation gap)² + (unemployment gap)²: <b>{total['ours']:.0f} for our "
                 f"rule vs {total['taylor']:.0f} for the Taylor rule</b>, {1 - total['ours'] / total['taylor']:.0%} "
                 "smaller. The difference is timing: act early and firmly, then ease off as the gaps close.",
         "q": STORY_QUARTERS},
    ]


# ---- Step 3: shock simulator ---------------------------------------------------------------------------

SIM_QUARTERS = 40
# key in scenario.SHOCKS: (slider label, what + means, what - means, lowest allowed size)
SHOCKS = {
    "energy": ("Oil prices", "spike: inflation up, economy slows", "drop: inflation down, economy picks up", True),
    "demand": ("Spending", "slump: people and firms stop spending", "boom: spending surges, jobs plentiful", True),
    "tariff": ("Tariffs", "new tariffs push prices up", "tariff cuts bring prices down", True),
    "financial": ("Financial panic", "credit freezes, investors flee to the dollar (2008 = 3)", "", False),
    "treasury": ("Bond market scare", "investors demand more to hold U.S. debt", "", False),
}
# One-click scenarios: {shock: (size, quarters)}
SCENARIOS = {
    "Oil spike": {"energy": (1.5, 3)},
    "Recession": {"demand": (2.0, 4)},
    "Boom": {"demand": (-1.5, 4)},
    "2008 crisis": sc.PRESETS["2008-like"],
    "2020 pandemic": sc.PRESETS["2020-like"],
    "2022 inflation": sc.PRESETS["2022-like"],
    "Bond scare": {"treasury": (1.0, 8)},
}


@lru_cache(maxsize=256)
def simulate(shocks: tuple[tuple[str, float, int, int], ...], start: str = "calm",
             gradual: bool = False) -> dict[str, pd.DataFrame]:
    """Any mix of shocks, in either direction, under both rules.

    Takes shocks ((kind, size, quarters it lasts, quarter it starts), ...; negative size = the opposite
    shock), start ("calm": inflation at 2% and unemployment at its natural rate; "today": the latest data)
    and gradual (rates move at most 50bp per meeting; off, as in the backtests behind the deck).
    Returns {"ours", "taylor"}: scenario.run() frames over SIM_QUARTERS.
    """
    s = sc.Settings(gradual=gradual, from_today=start == "today", horizon=SIM_QUARTERS,
                    shocks=tuple(sc.Shock(k, size, q, st) for k, size, q, st in shocks if size != 0))
    return sc.compare(calibration(), s)


def head_to_head(runs: dict[str, pd.DataFrame], u_star: float) -> list[tuple[str, str, str, str]]:
    """Why one rule did better: the same few measures for both.

    Takes simulate() output (whole or cut to a shorter time frame) and the natural rate.
    Returns [(measure, ours, taylor, winner)] with winner "ours", "taylor" or "" (a tie).
    """
    def first_year_move(f):
        d = f["rate"].iloc[:4] - f["rate"].iloc[0] + f["move"].iloc[0]
        return float(d.iloc[d.abs().argmax()])

    def back(f, tol=0.25):
        out = f.index[((f["infl"] - PI_STAR).abs() >= tol) | ((f["unrate"] - u_star).abs() >= tol)]
        q = 0 if len(out) == 0 else int(out[-1]) + 1
        return q if q < len(f) else None

    rows = []
    o, t = runs["ours"], runs["taylor"]
    for label, fn, fmt, low in [
        ("Biggest inflation miss", lambda f: (f["infl"] - PI_STAR).abs().max(), "{:.2f} pts", True),
        ("Biggest unemployment miss", lambda f: (f["unrate"] - u_star).abs().max(), "{:.2f} pts", True),
        ("Back on target (within ¼ pt)", back, None, True),
        ("Rate change in the first year", first_year_move, "{:+.1f} pts", None),
    ]:
        a, b = fn(o), fn(t)
        if fmt is None:
            never = f"{len(o) / 4:g}+ {'year' if len(o) == 4 else 'years'}"   # not back within the frames shown
            sa = f"{a / 4:.1f} years" if a is not None else never
            sb = f"{b / 4:.1f} years" if b is not None else never
            a, b = (99 if a is None else a), (99 if b is None else b)
        else:
            sa, sb = fmt.format(a), fmt.format(b)
        win = "" if low is None or abs(a - b) < 0.01 else ("ours" if a < b else "taylor")
        rows.append((label, sa, sb, win))
    return rows


def decision_log(runs: dict[str, pd.DataFrame], quarters: int = 8) -> dict[str, list[tuple[str, float, float]]]:
    """Each rule's rate decisions, quarter by quarter: the opening of a simulation as a log.

    Takes simulate() output and how many quarters to list. Returns {"ours"/"taylor": [(action, move,
    rate)]}, action "Raise", "Cut" or "Hold" (a move under 0.05 points), move and rate in %.
    """
    out = {}
    for key in ("ours", "taylor"):
        f = runs[key].iloc[:quarters]
        out[key] = [("Raise" if m >= 0.05 else "Cut" if m <= -0.05 else "Hold", float(m), float(r))
                    for m, r in zip(f["move"], f["rate"])]
    return out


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


def replay_facts(period: str) -> list[tuple[str, str, str, str, str]]:
    """Where the difference comes from, over the whole period (the deck's slide-10 measures).

    Takes a key of PERIODS. Returns [(measure, ours, taylor, history, best)] with best the key of the
    lowest value, or "" for rows with no better or worse.
    """
    r = replay(period)
    u_star = r["u_star"]
    x = r["infl"] - PI_STAR
    n = r["unrate"].sub(u_star, axis=0)
    rate = r["rate"]
    rows = [
        ("Typical inflation miss (pts)", (x ** 2).mean() ** 0.5, "{:.2f}", True),
        ("Typical unemployment miss (pts)", (n ** 2).mean() ** 0.5, "{:.2f}", True),
        ("Biggest unemployment miss (pts)", n.abs().max(), "{:.1f}", True),
        ("Quarters stuck at zero rates", (rate < 0.15).sum(), "{:.0f}", True),
        ("Highest interest rate", rate.max(), "{:.1f}%", False),
    ]
    out = []
    for label, v, fmt, scored in rows:
        best = str(v.idxmin()) if scored and (v.max() - v.min()) > 1e-9 else ""
        out.append((label, *(fmt.format(v[k]) for k in ("ours", "taylor", "history")), best))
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
