"""The contract between the models in models/ and the dashboard.

Every number the dashboard shows comes through a function here, and every sentence it writes is
built from those numbers: nothing is hard-coded. The functions read the files the models write to
data/output/ and, for forward scenarios, call models/scenario.py directly (it runs in milliseconds
once calibrated).

    calibration(), lab()        <- models/scenario.py   (today's state, forward scenarios)
    decision()                  <- scenario.py + taylor.py (today's call, its parts, the statement)
    episode(), scorecard()      <- models/backtest.py   (history replays)
    realtime_episodes()         <- models/compare.py    (ALFRED vintages)
    open_economy()              <- models/open_economy.py (dollar and 10-year VAR)
"""

from __future__ import annotations

import contextlib
import json
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from core import series

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "output"
CLEAN = ROOT / "data" / "clean" / "quarterly.csv"
sys.path.insert(0, str(ROOT / "models"))

import scenario as sc  # noqa: E402  (models/ is on the path from here on)


def _csv(name: str, **kw) -> pd.DataFrame | None:
    """Takes a file name in data/output/ and read_csv options. Returns the frame, or None if missing."""
    path = OUTPUT_DIR / name
    return pd.read_csv(path, **kw) if path.exists() else None


@lru_cache(maxsize=None)
def quarterly() -> pd.DataFrame:
    """Takes nothing. Returns the clean quarterly dataset."""
    return pd.read_csv(CLEAN, index_col=0, parse_dates=True)


# ---- Forward scenarios ----------------------------------------------------------------------

@lru_cache(maxsize=1)
def calibration() -> dict:
    """Takes nothing. Returns scenario.calibrate(): the economy, both rules and today's state (cached)."""
    with contextlib.chdir(ROOT):
        return sc.calibrate()


def lab(settings: sc.Settings) -> dict:
    """One Shock-lab run: both rules, same shocks.

    Takes: scenario.Settings. Returns: {"ours", "taylor"}: frames from scenario.run(), and
    {"log_ours", "log_taylor"}: plain-language decision lines.
    """
    cal = calibration()
    frames = sc.compare(cal, settings)
    return {**frames, "log_ours": sc.decision_log(frames["ours"]), "log_taylor": sc.decision_log(frames["taylor"])}


# ---- Today's decision -----------------------------------------------------------------------

@dataclass(frozen=True)
class Decision:
    """Today's call and everything needed to explain it.

    current: fed funds now; target: where our rule wants the rate; next_rate: after the next meeting
    (moves of at most 50bp a meeting); pieces: (label, points) parts that add up to target;
    path/taylor_path: next 8 quarters with no new shocks; stance: QE/QT direction and detail;
    gaps and readings; statement: paragraphs; benchmarks: (name, rate) pairs.
    """

    current: float
    target: float
    next_rate: float
    pieces: list[tuple[str, float, str]]
    path: pd.DataFrame
    taylor_path: pd.DataFrame
    stance: str
    stance_detail: str
    x: float
    n: float
    infl: float
    unrate: float
    u_star: float
    rstar: float
    as_of: pd.Timestamp
    statement: list[str]
    benchmarks: list[tuple[str, float]]
    returns_to_target: pd.Timestamp | None
    peak: tuple[float, pd.Timestamp]


def _range(rate: float) -> str:
    """Takes a rate. Returns the 25bp FOMC-style target range that contains it, e.g. '4.00–4.25%'."""
    lo = np.floor(rate / 0.25 + 1e-9) * 0.25
    return f"{lo:.2f}–{lo + 0.25:.2f}%"


def _q(ts: pd.Timestamp) -> str:
    """Takes a date. Returns e.g. 'Q3 2027'."""
    return f"Q{ts.quarter} {ts.year}"


@lru_cache(maxsize=1)
def decision() -> Decision:
    """Our rule on the latest data, decomposed, with its path and a plain-language statement.

    Takes nothing. Returns a Decision.
    """
    cal = calibration()
    p = cal
    phi_pi, phi_n = p["phi_pi"], p["phi_n"]
    x, n = p["x"], p["n"]
    infl = 2.0 + x
    from balance_sheet import QT_CAP, qe_step
    shadow = p["rstar"] + infl + phi_pi * x - phi_n * n
    target, q_new = qe_step(shadow, p["Q"], p["k"])
    pieces = [
        ("Neutral real rate (r*)", p["rstar"], "NY Fed Holston–Laubach–Williams"),
        ("Inflation now", infl, "core PCE, 12 months; stands in for expected inflation"),
        ("Inflation above target", phi_pi * x, f"{phi_pi:.2f} × {x:+.2f} pts"),
        ("Unemployment gap", -phi_n * n, f"−{phi_n:.2f} × {n:+.2f} pts"),
        ("Bond runoff offset", target - shadow, f"QE stock {q_new:.1f}% of GDP ÷ k {p['k']:.1f}"),
    ]
    runs = sc.compare(cal, sc.Settings(max_move=1.0))
    ours, tay = runs["ours"].iloc[:9], runs["taylor"].iloc[:9]
    next_rate = p["rate"] + float(np.clip(target - p["rate"], -0.5, 0.5))
    hit = ours.index[(ours["x"].abs() < 0.25) & (ours.index > 0)]
    full = runs["ours"]
    hit = full.index[(full["x"].abs() < 0.25)]
    back = full.at[hit[0], "date"] if len(hit) else None
    pk = int(full["rate"].iloc[:12].idxmax())
    peak = (float(full.at[pk, "rate"]), full.at[pk, "date"])

    assets_gdp = p["base_assets"] + p["Q"]
    if shadow < 0:
        stance, detail = "Expand", "Buy bonds to deliver the stimulus a negative rate would give"
    elif p["Q"] > 0.05:
        stance = "Reduce"
        detail = (f"Assets {assets_gdp:.1f}% of GDP vs {p['base_assets']:.1f}% ample-reserves level: "
                  f"run off up to {QT_CAP:.0f}% of GDP a quarter")
    else:
        stance, detail = "Maintain", f"Hold near the {p['base_assets']:.1f}%-of-GDP ample-reserves level"

    bench = benchmarks()
    taylor_now = next((r for name, r in bench if name.startswith("Estimated")), None)
    st = _statement(p, x, n, infl, target, next_rate, peak, back, stance, assets_gdp, taylor_now)
    return Decision(current=p["rate"], target=round(target, 2), next_rate=next_rate, pieces=pieces, path=ours,
                    taylor_path=tay, stance=stance, stance_detail=detail, x=x, n=n, infl=infl,
                    unrate=p["u_star"] + n, u_star=p["u_star"], rstar=p["rstar"], as_of=p["quarter"],
                    statement=st, benchmarks=bench, returns_to_target=back, peak=peak)


def _statement(p, x, n, infl, target, next_rate, peak, back, stance, assets_gdp, taylor_now) -> list[str]:
    """Plain-language statement, every clause computed. Takes the pieces of decision(). Returns paragraphs."""
    move = next_rate - p["rate"]
    verb = "raise" if move > 0.124 else ("lower" if move < -0.124 else "hold")
    lab_side = ("so the labour market gives no reason to hold back" if n < -0.1 else
                "so the labour market is weakening and argues for caution" if n > 0.1 else
                "close to balance")
    paras = [
        f"Core inflation is <b>{infl:.1f}%</b>, {abs(x):.1f} points {'above' if x > 0 else 'below'} our 2% goal. "
        f"Unemployment is <b>{p['u_star'] + n:.1f}%</b>, {abs(n):.1f} points {'below' if n < 0 else 'above'} "
        f"CBO's estimate of its natural rate, {lab_side}.",
        f"Our rule puts the rate the economy needs at <b>{target:.2f}%</b>, a real rate "
        f"{target - infl - p['rstar']:+.1f} points from neutral. "
        + (f"We would {verb} by {abs(move) * 100:.0f}bp at the next meeting, to <b>{_range(next_rate)}</b>, "
           f"and keep moving in steps of up to 50bp. " if verb != "hold" else
           f"We would hold at the next meeting. ")
        + f"With no new shocks the model has the rate peaking near {peak[0]:.1f}% in {_q(peak[1])}"
        + (f" and inflation back within a quarter point of 2% by {_q(back)}." if back is not None else "."),
    ]
    if stance == "Reduce":
        paras.append(f"The balance sheet is {assets_gdp:.1f}% of GDP, above the level needed for ample reserves, "
                     "so bond runoff continues; while it lasts it tightens a little, and the rate is set "
                     "slightly higher to account for it.")
    if taylor_now is not None:
        paras.append(f"For comparison, the estimated Taylor rule, which describes how the Fed has actually "
                     f"behaved, calls for <b>{taylor_now:.2f}%</b>; the Fed's rate is {p['rate']:.2f}%. "
                     "Our rule responds faster and harder to inflation above target.")
    sc_ = scorecard()
    if sc_ is not None:
        row = sc_[sc_["key"] == "covid_inflation"]
        if len(row):
            r = row.iloc[0]
            if r["ours"] > r["actual"]:
                paras.append(f"That speed has a cost we should be honest about: replayed through 2019–26, our rule "
                             f"would have pushed rates to {r['ours_peak_rate']:.1f}% and ended with a larger "
                             f"dual-mandate miss than the Fed ({r['ours']:.0f} vs {r['actual']:.0f}).")
    return paras


def benchmarks() -> list[tuple[str, float]]:
    """Reference rules on the latest data.

    Takes nothing. Returns [(name, rate)]: estimated Taylor rule (models/taylor.py, next quarter with
    its smoothing) and Taylor (1993): r* + inflation + 0.5*(inflation gap) + 0.5*(output gap).
    """
    import taylor
    with contextlib.chdir(ROOT):
        fit = taylor.estimate_taylor_rule(taylor.load_taylor_data())
    last = fit["data"].iloc[-1]
    q = quarterly()
    infl = float(q["infl"].dropna().iloc[-1])
    y = float(q["y_gap"].dropna().iloc[-1])
    rstar = float(q["rstar"].dropna().iloc[-1])
    est = taylor.taylor_rate(infl, y, float(last["fedfunds"]), fit["coefficients"])
    classic = rstar + infl + 0.5 * (infl - 2.0) + 0.5 * y
    return [("Estimated Taylor rule", round(max(0.0, est), 2)), ("Taylor (1993)", round(max(0.0, classic), 2))]


def outlook() -> pd.DataFrame | None:
    """Takes nothing. Returns the 4-quarter VAR forecasts (value, lower, upper by variable), or None."""
    f = _csv("var_forecast.csv", index_col=0, parse_dates=["target_date", "as_of"])
    return f


# ---- History ---------------------------------------------------------------------------------

EPISODES = {
    "gfc": {"label": "2008 financial crisis", "file": "backtest_gfc.csv", "span": "2007–2015",
            "marks": [("2008-09-15", "Lehman fails"), ("2008-12-16", "Rate hits zero"), ("2013-05-22", "Taper tantrum")]},
    "covid_inflation": {"label": "COVID & the inflation surge", "file": "backtest_covid_inflation.csv",
                        "span": "2019–2026",
                        "marks": [("2020-03-15", "COVID: rate to zero"), ("2022-03-16", "Fed's first hike"),
                                  ("2024-09-18", "First cut")]},
    "great_inflation": {"label": "The Great Inflation", "file": "backtest_great_inflation.csv", "span": "1965–1985",
                        "marks": [("1973-10-15", "OPEC embargo"), ("1979-10-06", "Volcker shock")]},
}
POLICY_NAMES = {"actual": "Actual Fed", "taylor": "Estimated Taylor rule", "sho": "Our rule"}


def episode(key: str) -> dict[str, pd.DataFrame] | None:
    """One history replay with every backed-out shock: the actual Fed, the Taylor rule and our rule.

    Takes: a key of EPISODES. Returns {"actual", "taylor", "sho"}: frames by quarter with infl, unrate,
    rate, qe_gdp, x, n, debt_gdp and loss (running total of x^2 + n^2); or None.
    """
    d = _csv(EPISODES[key]["file"], parse_dates=["date"])
    if d is None:
        return None
    out = {}
    for pol, g in d.groupby("policy"):
        g = g.set_index("date").sort_index()
        out[pol] = g.assign(loss=(g["x"] ** 2 + g["n"] ** 2).cumsum())
    return out


@lru_cache(maxsize=1)
def scorecard() -> pd.DataFrame | None:
    """Total dual-mandate miss in each history replay, by policy.

    Takes nothing. Returns DataFrame with key, label, span, actual, taylor, ours (sum of x^2 + n^2 over the
    episode), ours_peak_rate and winner; or None.
    """
    rows = []
    for key, meta in EPISODES.items():
        e = episode(key)
        if e is None:
            continue
        tot = {p: float(f["loss"].iloc[-1]) for p, f in e.items()}
        rows.append({"key": key, "label": meta["label"], "span": meta["span"], "actual": tot["actual"],
                     "taylor": tot["taylor"], "ours": tot["sho"], "ours_peak_rate": float(e["sho"]["rate"].max()),
                     "winner": min(("actual", "taylor", "sho"), key=lambda p: tot[p])})
    return pd.DataFrame(rows) if rows else None


SCENARIOS = {
    "since1996_events": ("1996–2026, only shocks the Fed did not cause", "backtest_since1996_events.csv",
                         "backtest_since1996_history.csv",
                         [("2008-07-01", "2009-04-01"), ("2020-01-01", "2020-10-01"), ("2021-01-01", "2022-10-01")]),
    "1970s_oil": ("1965–85, oil shocks only", "backtest_1970s_oil.csv", "backtest_1970s_history.csv",
                  [("1973-10-01", "1974-10-01"), ("1979-04-01", "1980-04-01")]),
}


def replay(key: str) -> dict | None:
    """Rules replacing the Fed for decades, hit only by shocks the Fed did not cause.

    Takes: a key of SCENARIOS. Returns dict with label, windows, paths {"sho", "taylor", "history"} and
    totals {policy: sum of x^2 + n^2}; or None.
    """
    label, sims_file, hist_file, windows = SCENARIOS[key]
    sims, hist = _csv(sims_file, parse_dates=["date"]), _csv(hist_file, index_col=0, parse_dates=True)
    if sims is None or hist is None:
        return None
    hist = hist.rename(columns={"fedfunds": "rate"}).assign(x=lambda d: d["infl"] - 2.0,
                                                           n=lambda d: d["unrate"] - d["u_star"])
    paths = {"sho": sims[sims["policy"] == "sho"].set_index("date"),
             "taylor": sims[sims["policy"] == "taylor"].set_index("date"), "history": hist}
    totals = {k: float((v["x"] ** 2 + v["n"] ** 2).sum()) for k, v in paths.items()}
    return {"label": label, "windows": windows, "paths": paths, "totals": totals}


def realtime_episodes() -> list[dict]:
    """What our rule would have set with the data available at the time (ALFRED vintages).

    Takes nothing. Returns one dict per episode (label, quarter, actual, realtime, revised).
    """
    c = _csv("comparison.csv", index_col=0, parse_dates=True)
    if c is None:
        return []
    rows = []
    for key, label in [("2008_gfc", "Dec 2008 · financial crisis"), ("2020_covid", "Mar 2020 · pandemic"),
                       ("2022_liftoff", "Mar 2022 · inflation surge")]:
        v = _csv(f"comparison_vintage_{key}.csv", index_col=0, parse_dates=True)
        if v is None:
            continue
        q = v.index[-1]
        rows.append({"label": label, "quarter": q, "actual": float(v.at[q, "fedfunds"]),
                     "realtime": float(v.at[q, "sho"]), "revised": float(c.at[q, "sho"])})
    return rows


def robustness() -> pd.DataFrame | None:
    """Takes nothing. Returns the robustness table (data/output/robustness.csv), or None."""
    return _csv("robustness.csv")


def policy_history() -> pd.DataFrame | None:
    """Policy rate each quarter applied to actual data (no feedback): actual, our rule, Taylor long-run.

    Takes nothing. Returns DataFrame by quarter with actual, our_rule, taylor; or None.
    """
    c = _csv("comparison.csv", index_col=0, parse_dates=True)
    lr = _csv("taylor_rule_long_run_coefficients.csv", index_col=0)
    if c is None or lr is None:
        return None
    lr = lr["value"]
    y = quarterly()["y_gap"].reindex(c.index)
    taylor = lr["steady_rate_at_target"] + lr["phi_pi"] * (c["infl"] - 2.0) + lr["phi_y"] * y
    return pd.DataFrame({"actual": c["fedfunds"], "our_rule": c["sho"], "taylor": taylor.clip(lower=0)}).dropna(how="all")


# ---- Model internals -------------------------------------------------------------------------

def rule_settings() -> dict:
    """Takes nothing. Returns our rule's parameters (data/output/sho_params.json, key "sho")."""
    return json.loads((OUTPUT_DIR / "sho_params.json").read_text())["sho"]


def lambda_check() -> dict:
    """Our rule's damping against the damping the Fed's estimated rule implies.

    Takes nothing. Returns dict ours (lambda), fed (implied_lambda() dict), by_omega {omega: lambda}.
    """
    cal = calibration()
    return {"ours": cal["lam"], "fed": sc.fed_implied_lambda(cal),
            "by_omega": {name: sc.lam_for(cal, w) for name, w in sc.PREFERENCES.items()}}


def damping(lam: float, quarters: int = 40) -> dict[str, pd.DataFrame]:
    """Response to inflation 1 point above target with no other shocks: our rule at `lam` vs the Taylor rule.

    Takes: our rule's lambda, quarters. Returns {"ours", "taylor"}: frames with x, n, i (rate vs neutral).
    """
    from sho_rule import gains
    p = rule_settings()
    lr = _csv("taylor_rule_long_run_coefficients.csv", index_col=0)["value"]
    phi_pi, phi_n = gains(lam, p["h"], p["g"], p["rho"], p["design_alpha"])
    out = {}
    for name in ("ours", "taylor"):
        x, n, prev, rows = 1.0, 0.0, 0.0, []
        for _ in range(quarters + 1):
            i = (lr["rho"] * prev + lr["gamma_pi"] * x - lr["gamma_y"] * p["theta"] * n if name == "taylor"
                 else x + phi_pi * x - phi_n * n)
            rows.append({"x": x, "n": n, "i": i, "loss": x * x + n * n})
            x, n, prev = p["design_alpha"] * x - p["h"] * n, p["rho"] * n + p["g"] * (i - x), i
        f = pd.DataFrame(rows)
        f["loss"] = f["loss"].cumsum()
        out[name] = f
    return out


def impulse_responses() -> pd.DataFrame | None:
    """Takes nothing. Returns responses to a 1-point rate rise, VAR vs our model (data/output/var_irf.csv)."""
    return _csv("var_irf.csv", index_col=0)


def open_economy() -> dict | None:
    """Dollar and 10-year responses from models/open_economy.py.

    Takes nothing. Returns {"irf": frame by month (policy shock and safe-haven shock responses),
    "meta": dict}; or None if the VAR has not been run.
    """
    irf = _csv("open_economy_irf.csv", index_col=0)
    meta = OUTPUT_DIR / "open_economy_meta.json"
    if irf is None or not meta.exists():
        return None
    return {"irf": irf, "meta": json.loads(meta.read_text())}


def debt_paths() -> dict[str, pd.Series] | None:
    """Debt held by the public, % of GDP: history and both rules in the 1996–2026 replay.

    Takes nothing. Returns {"history", "sho", "taylor"} series by quarter, or None.
    """
    r = replay("since1996_events")
    if r is None:
        return None
    return {"history": quarterly()["debt_gdp"].loc["1996":].dropna(),
            "sho": r["paths"]["sho"]["debt_gdp"], "taylor": r["paths"]["taylor"]["debt_gdp"]}
