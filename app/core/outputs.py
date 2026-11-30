"""The contract between the models in models/ and the dashboard.

Each function below is the single place where one model's output enters the dashboard.
They all return None (or an empty list) until that model is ready. To connect a model,
make its function return the matching dataclass; the dashboard will render it with no
other changes. Never return placeholder numbers: None is what produces the empty states.

    recommendation()     <- models/sho_rule.py       (proposed rate rule)
                         <- models/balance_sheet.py  (QE/QT stance)
    benchmarks()         <- models/taylor.py         (Taylor rule benchmark)
    rule_paths()         <- sho_rule.py / taylor.py  (historical counterfactual rate paths)
    outlook()            <- models/var_model.py      (4-quarter-ahead forecasts)

Fiscal analysis (models/debt.py) and shock simulations get their own functions here,
following the same pattern, when the Research and Scenarios pages are built.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd

from core import series

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "models"))

BalanceSheetStance = Literal["expand", "maintain", "reduce"]


@dataclass(frozen=True)
class PolicyRecommendation:
    """The model's policy call for the next decision.

    policy_rate:  recommended federal funds rate, % (midpoint if the model gives a range)
    balance_sheet: direction for the Fed's securities holdings
    balance_sheet_detail: one short line, e.g. "Runoff cap $25B/month on Treasuries"
    reasoning:    two to four short sentences, most important first
    as_of:        date of the latest data the model used
    model:        name shown as the source, e.g. "SHO rule"
    """

    policy_rate: float
    balance_sheet: BalanceSheetStance
    reasoning: tuple[str, ...]
    as_of: pd.Timestamp
    model: str
    balance_sheet_detail: str | None = None


@dataclass(frozen=True)
class RateBenchmark:
    """A rate prescribed by a reference rule, for comparison with the recommendation."""

    name: str
    policy_rate: float
    as_of: pd.Timestamp


@dataclass(frozen=True)
class RulePath:
    """A historical policy-rate path implied by a rule, drawn on the Overview chart as a dashed line."""

    name: str
    path: pd.Series  # % indexed by month


@dataclass(frozen=True)
class Forecast:
    """A point forecast for one variable at a fixed horizon."""

    value: float
    target_date: pd.Timestamp  # the period being forecast
    as_of: pd.Timestamp        # last data used
    model: str
    lower: float | None = None  # optional interval bounds
    upper: float | None = None


@dataclass(frozen=True)
class Outlook:
    """Forecasts keyed by variable: 'core_pce', 'unrate', 'gdp_growth', 'policy_rate'."""

    horizon: str  # e.g. "4 quarters ahead"
    forecasts: dict[str, Forecast] = field(default_factory=dict)


# ---- Connections to the models -------------------------------------------------------------
# The models write their results to data/output/ (run models/compare.py and models/balance_sheet.py);
# these functions only read those files and the FRED snapshot, so the dashboard never re-estimates.

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "data" / "output"
CLEAN = ROOT / "data" / "clean" / "quarterly.csv"
MODEL_NAME = "Our rule"


@lru_cache(maxsize=None)
def _rule() -> dict:
    """Takes nothing. Returns our rule's parameters (data/output/sho_params.json, key "sho")."""
    return json.loads((OUTPUT_DIR / "sho_params.json").read_text())["sho"]


@lru_cache(maxsize=None)
def _quarterly() -> pd.DataFrame:
    """Takes nothing. Returns the clean quarterly dataset (r*, output gap, nominal GDP)."""
    return pd.read_csv(CLEAN, index_col=0, parse_dates=True)


def _inputs() -> dict:
    """Latest readings the rules use.

    Takes nothing. Returns dict with infl (core PCE, 12-month %), infl_date, unrate, u_star,
    u_date, rstar (latest NY Fed estimate), y_gap and y_date (latest quarterly output gap).
    """
    infl = series.latest_of(series.core_pce_yoy(), series.CORE_PCE_YOY)
    un = series.latest("UNRATE")
    q = _quarterly()
    y = q["y_gap"].dropna()
    return {"infl": infl.value, "infl_date": infl.date, "unrate": un.value, "u_date": un.date,
            "u_star": series.value_at("NROU", un.date).value, "rstar": float(q["rstar"].dropna().iloc[-1]),
            "y_gap": float(y.iloc[-1]), "y_date": y.index[-1]}


def recommendation() -> PolicyRecommendation | None:
    """Our rule applied to the latest data.

    Takes nothing. Returns a PolicyRecommendation: rate = r* + inflation + phi_pi*(inflation gap)
    - phi_n*(unemployment gap), floored at 0, with the QE/QT stance from models/balance_sheet.py.
    Returns None if the model outputs have not been generated.
    """
    if not (OUTPUT_DIR / "sho_params.json").exists():
        return None
    p, d = _rule(), _inputs()
    x, n = d["infl"] - 2.0, d["unrate"] - d["u_star"]
    z = p["phi_pi"] * x - p["phi_n"] * n
    rate = max(0.0, d["rstar"] + d["infl"] + z)

    assets = series.latest("WALCL")                                   # millions of dollars
    gdp = float(_quarterly()["gdp_nominal"].dropna().iloc[-1])        # billions, annual rate
    assets_gdp = 100 * assets.value / 1000 / gdp
    base = float(pd.read_csv(OUTPUT_DIR / "balance_sheet.csv", index_col=0)["base_assets_gdp"].dropna().iloc[-1])
    if d["rstar"] + d["infl"] + z < 0:
        stance, detail = "expand", "Buy assets to deliver the stimulus a negative rate would give"
    elif assets_gdp > base + 0.5:
        stance = "reduce"
        detail = f"Shrink toward {base:.1f}% of GDP (now {assets_gdp:.1f}%) at the Fed's fastest past runoff pace"
    else:
        stance, detail = "maintain", f"Hold near the {base:.1f}%-of-GDP ample-reserves level"

    reasoning = (
        f"Core inflation is {d['infl']:.1f}%, {x:+.1f} points from the 2% goal; unemployment is "
        f"{d['unrate']:.1f}%, {n:+.1f} points from its natural rate.",
        f"Like a well-damped spring, the rule sets the real rate {z:+.1f} points from neutral "
        f"(r* {d['rstar']:.1f}%) to close about {100 * (1 - p['lam']):.0f}% of both gaps each quarter "
        "without overshooting.",
        f"In our replay of 1996–2026 this rule's combined inflation and unemployment miss was well below "
        "the estimated Taylor rule's and below actual history.",
    )
    return PolicyRecommendation(policy_rate=round(rate, 2), balance_sheet=stance, reasoning=reasoning,
                                as_of=min(d["infl_date"], d["u_date"]), model=MODEL_NAME,
                                balance_sheet_detail=detail)


def benchmarks() -> list[RateBenchmark]:
    """Reference rules on the same latest data.

    Takes nothing. Returns [estimated Taylor rule (models/taylor.py, next quarter with its smoothing),
    Taylor (1993): r* + inflation + 0.5*(inflation gap) + 0.5*(output gap)], or [] if unavailable.
    """
    try:
        import taylor
    except ImportError:
        return []
    fit = taylor.estimate_taylor_rule(taylor.load_taylor_data())
    last = fit["data"].iloc[-1]
    d = _inputs()
    estimated = taylor.taylor_rate(d["infl"], d["y_gap"], float(last["fedfunds"]), fit["coefficients"])
    classic = d["rstar"] + d["infl"] + 0.5 * (d["infl"] - 2.0) + 0.5 * d["y_gap"]
    as_of = min(d["infl_date"], d["y_date"] + pd.offsets.QuarterEnd(0))
    return [RateBenchmark("Estimated Taylor rule", round(max(0.0, estimated), 2), as_of),
            RateBenchmark("Taylor (1993)", round(max(0.0, classic), 2), as_of)]


def rule_paths() -> list[RulePath]:
    """Takes nothing. Returns our rule's historical rate path (data/output/comparison.csv), monthly."""
    path = OUTPUT_DIR / "comparison.csv"
    if not path.exists():
        return []
    s = pd.read_csv(path, index_col=0, parse_dates=True)["sho"].dropna()
    months = pd.date_range(s.index[0], s.index[-1] + pd.offsets.MonthBegin(2), freq="MS")
    return [RulePath(MODEL_NAME, s.reindex(months).ffill())]


def outlook() -> Outlook | None:
    """Takes nothing. Returns the 4-quarter VAR forecasts (data/output/var_forecast.csv), or None."""
    path = OUTPUT_DIR / "var_forecast.csv"
    if not path.exists():
        return None
    f = pd.read_csv(path, index_col=0, parse_dates=["target_date", "as_of"])
    model = "VAR, 1985\u20132019"
    return Outlook("4 quarters ahead", {k: Forecast(float(r["value"]), r["target_date"], r["as_of"], model,
                                                    float(r["lower"]), float(r["upper"])) for k, r in f.iterrows()})


# ---- Data for the Policy, Scenarios, Research and Forecasts pages ---------------------------

def _csv(name: str, **kw) -> pd.DataFrame | None:
    """Takes a file name in data/output/ and read_csv options. Returns the frame, or None if missing."""
    path = OUTPUT_DIR / name
    return pd.read_csv(path, **kw) if path.exists() else None


def rule_settings() -> dict | None:
    """Takes nothing. Returns our rule's parameters (sho_params.json "sho"), or None if missing."""
    return _rule() if (OUTPUT_DIR / "sho_params.json").exists() else None


def policy_history() -> pd.DataFrame | None:
    """Policy rate each quarter: actual, our rule, and the estimated Taylor rule (long run, no smoothing).

    Takes nothing. Returns DataFrame by quarter with columns actual, our_rule, taylor (% , floored at 0),
    or None if the model outputs are missing.
    """
    c = _csv("comparison.csv", index_col=0, parse_dates=True)
    lr = _csv("taylor_rule_long_run_coefficients.csv", index_col=0)
    if c is None or lr is None:
        return None
    lr = lr["value"]
    y = _quarterly()["y_gap"].reindex(c.index)
    taylor = lr["steady_rate_at_target"] + lr["phi_pi"] * (c["infl"] - 2.0) + lr["phi_y"] * y
    return pd.DataFrame({"actual": c["fedfunds"], "our_rule": c["sho"], "taylor": taylor.clip(lower=0)}).dropna(how="all")


def one_shock(quarters: int = 60) -> dict[str, pd.DataFrame] | None:
    """Response to a single 1-point inflation shock with no other shocks, our rule vs the estimated Taylor rule.

    Takes: number of quarters. Returns {"our_rule": frame, "taylor": frame}, each with columns
    x (inflation gap), n (unemployment gap) and i (policy rate vs neutral) by quarter; or None.
    """
    p, lr = rule_settings(), _csv("taylor_rule_long_run_coefficients.csv", index_col=0)
    if p is None or lr is None:
        return None
    lr, a = lr["value"], p["design_alpha"]
    out = {}
    for name in ("our_rule", "taylor"):
        x, n, prev, rows = 1.0, 0.0, 0.0, []
        for _ in range(quarters + 1):
            if name == "taylor":
                i = lr["rho"] * prev + lr["gamma_pi"] * x - lr["gamma_y"] * p["theta"] * n
            else:
                i = x + p["phi_pi"] * x - p["phi_n"] * n
            rows.append({"x": x, "n": n, "i": i})
            x, n, prev = a * x - p["h"] * n, p["rho"] * n + p["g"] * (i - x), i
        out[name] = pd.DataFrame(rows)
    return out


SCENARIOS = {
    "since1996_events": ("1996\u20132026 \u00b7 exogenous shocks", "backtest_since1996_events.csv",
                         "backtest_since1996_history.csv",
                         [("2008-07-01", "2009-04-01"), ("2020-01-01", "2020-10-01"), ("2021-01-01", "2022-10-01")]),
    "since1996_none": ("1996\u20132026 \u00b7 no shocks", "backtest_since1996_none.csv",
                       "backtest_since1996_history.csv", []),
    "1970s_oil": ("1965\u201385 \u00b7 oil shocks", "backtest_1970s_oil.csv", "backtest_1970s_history.csv",
                  [("1973-10-01", "1974-10-01"), ("1979-04-01", "1980-04-01")]),
}


def scenario(key: str) -> dict | None:
    """One replay: our rule and the estimated Taylor rule replacing the Fed, against actual history.

    Takes: a key of SCENARIOS. Returns dict with label, paths ({"our_rule", "taylor", "history"}: frames
    by quarter with infl, unrate, rate, x, n and, for the rules, qe_gdp and debt_gdp), windows (shaded
    shock periods), and scores ({name: {"miss", "infl_rms", "ugap_rms", "zlb", "peak_qe"}}); or None.
    """
    label, sims_file, hist_file, windows = SCENARIOS[key]
    sims = _csv(sims_file, parse_dates=["date"])
    hist = _csv(hist_file, index_col=0, parse_dates=True)
    if sims is None or hist is None:
        return None
    hist = hist.rename(columns={"fedfunds": "rate"}).assign(x=lambda d: d["infl"] - 2.0,
                                                           n=lambda d: d["unrate"] - d["u_star"])
    paths = {"our_rule": sims[sims["policy"] == "sho"].set_index("date"),
             "taylor": sims[sims["policy"] == "taylor"].set_index("date"), "history": hist}
    scores = {}
    for name, d in paths.items():
        scores[name] = {"miss": float((d["x"] ** 2 + d["n"] ** 2).sum()),
                        "infl_rms": float((d["x"] ** 2).mean() ** 0.5), "ugap_rms": float((d["n"] ** 2).mean() ** 0.5),
                        "zlb": int((d["rate"] < 0.25).sum()),
                        "peak_qe": float(d["qe_gdp"].max()) if "qe_gdp" in d else None}
    return {"label": label, "paths": paths, "windows": windows, "scores": scores}


def robustness() -> pd.DataFrame | None:
    """Takes nothing. Returns the robustness table (data/output/robustness.csv), or None."""
    return _csv("robustness.csv")


def realtime_episodes() -> list[dict]:
    """What our rule would have set with the data available at the time.

    Takes nothing. Returns one dict per episode (label, quarter, actual, realtime, revised), or [].
    """
    c = _csv("comparison.csv", index_col=0, parse_dates=True)
    if c is None:
        return []
    rows = []
    for key, label in [("2008_gfc", "Financial crisis"), ("2020_covid", "Pandemic"), ("2022_liftoff", "Inflation surge")]:
        v = _csv(f"comparison_vintage_{key}.csv", index_col=0, parse_dates=True)
        if v is None:
            continue
        q = v.index[-1]
        rows.append({"label": label, "quarter": q, "actual": float(v.at[q, "fedfunds"]),
                     "realtime": float(v.at[q, "sho"]), "revised": float(c.at[q, "sho"])})
    return rows


def debt_paths() -> dict[str, pd.Series] | None:
    """Federal debt held by the public, % of GDP: history and both rules in the since-1996 replay.

    Takes nothing. Returns {"history", "our_rule", "taylor"} series by quarter, or None.
    """
    s = scenario("since1996_events")
    if s is None:
        return None
    return {"history": _quarterly()["debt_gdp"].loc["1996":].dropna(),
            "our_rule": s["paths"]["our_rule"]["debt_gdp"], "taylor": s["paths"]["taylor"]["debt_gdp"]}


def impulse_responses() -> pd.DataFrame | None:
    """Takes nothing. Returns responses to a 1-point rate rise, VAR vs our model (data/output/var_irf.csv)."""
    return _csv("var_irf.csv", index_col=0)
