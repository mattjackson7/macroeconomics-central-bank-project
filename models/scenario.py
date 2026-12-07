#Forward scenarios from today's economy: the engine behind the dashboard's Shock lab.
#Same economy and rules as backtest.py, run forward from the latest quarter instead of replaying history:
#    x_{t+1} = alpha*x_t - h*n_t + ex_{t+1}                   (inflation gap, anchored alpha from 1985)
#    n_{t+1} = rho*n_t + g*(z_t + tp_t/pass_through) + en_{t+1}   (unemployment gap)
#    z_t = stance_t - pi_t - r*,  stance = policy rate - QE stock/k
#Shocks are named events (demand collapse, energy spike, tariff, financial panic, Treasury buyers'
#strike). Each adds a total push of `size` to the inflation or unemployment gap, spread over the
#quarters it lasts, plus any effect on the term premium and the dollar's safe-haven premium.
#A term-premium shock tightens the economy like a policy rate rise of tp/pass_through, the same
#exchange rate between long yields and the policy rate that the QE rule uses (balance_sheet.estimate_k).
#Financial-market and fiscal layer, all driven by the simulated policy rate path:
#    10-year yield  = average expected policy rate over the next 10 years + term premium
#    dollar         = uncovered interest parity: % deviation = sum of expected future rate gaps / 4,
#                     plus the safe-haven premium; markets learn of a shock only when it hits;
#                     before any shock they are assumed to price the estimated
#                     Taylor rule (the Fed's past behaviour), so a different rule moves the
#                     dollar and the 10-year on day one
#    debt/GDP       b_t = b_{t-1} * (1 + eff_t/400) / G_t - primary balance/4
#                   eff reprices toward the policy rate (debt.estimate_repricing: delta, psi)
#The policy can move gradually: hikes of at most `max_move` points per quarter (two FOMC meetings),
#cuts of at most twice that, and no bond purchases until the rate is at the floor.
#Run from the repo root for a quick check: python models/scenario.py

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from backtest import PI_STAR, setup
from balance_sheet import QT_CAP, estimate_k, qe_step
from debt import effective_rate
from sho_rule import gains, implied_lambda, optimal_lambda

HORIZON = 24            # quarters shown (6 years)
TAIL = 40               # extra quarters simulated so the 10-year yield sees a full 10-year path
MEETINGS_PER_QUARTER = 2
CBO_PRIMARY_BALANCE = -2.9   # % of GDP, FY2026: deficit ~$1.9T less net interest ~$1.0T (CBO)

# name: label, what `size` measures, slider max, default size and duration (quarters),
# push to x and n per unit of size, term premium (pts) and safe-haven dollar premium (%) per unit
SHOCKS = {
    "demand": dict(label="Demand collapse", unit="pts of unemployment", max=5.0, size=2.0, quarters=4,
                   x=0.0, n=1.0, tp=0.0, usd=0.0,
                   blurb="Households and firms stop spending. Unemployment rises; inflation follows it down."),
    "energy": dict(label="Energy price spike", unit="pts of inflation", max=4.0, size=1.5, quarters=3,
                   x=1.0, n=0.25, tp=0.0, usd=0.0,
                   blurb="Oil and gas prices jump. Inflation rises while output is squeezed."),
    "tariff": dict(label="Tariff", unit="pts of inflation", max=3.0, size=1.0, quarters=6,
                   x=1.0, n=0.2, tp=0.0, usd=1.5,
                   blurb="Import taxes raise prices over several quarters and strengthen the dollar."),
    # per unit of severity (2008 = 3, VIX up ~45 points): dollar and 10-year from the open-economy VAR's
    # stress shock (models/open_economy.py: VIX +10 -> dollar +1.4%, 10-year -0.3 at peak)
    "financial": dict(label="Financial panic", unit="severity (2008 = 3)", max=4.0, size=2.0, quarters=3,
                      x=-0.1, n=0.8, tp=-0.45, usd=2.2,
                      blurb="Credit freezes. Investors flee to Treasuries and the dollar (safe haven)."),
    "treasury": dict(label="Treasury buyers' strike", unit="pts of term premium", max=2.0, size=0.75,
                     quarters=8, x=0.0, n=0.0, tp=1.0, usd=-2.0,
                     blurb="Buyers demand more to hold US debt. Long rates rise and the dollar weakens."),
}

PRESETS = {
    "2008-like": {"financial": (3.0, 4), "demand": (1.5, 6)},
    "2020-like": {"demand": (4.5, 1)},
    "2022-like": {"energy": (2.0, 4), "tariff": (1.0, 6)},
    "Fiscal scare": {"treasury": (1.0, 8)},
}

PREFERENCES = {"Inflation hawk": 0.25, "Balanced": 1.0, "Jobs first": 4.0}


@dataclass(frozen=True)
class Shock:
    """One shock: kind (key of SHOCKS), size (in SHOCKS[kind]['unit']), quarters it lasts, start quarter."""

    kind: str
    size: float
    quarters: int = 4
    start: int = 1


@dataclass(frozen=True)
class Settings:
    """Everything a scenario depends on besides the shocks.

    rule: "ours" or "taylor"; omega: weight on unemployment (sets our rule's lambda, unless lam is given);
    gradual: move at most max_move points a quarter; from_today: start from the latest data (else from
    target, to isolate the shocks); primary_balance: % of GDP a year, surplus positive.
    """

    rule: str = "ours"
    omega: float = 1.0
    lam: float | None = None
    gradual: bool = True
    max_move: float = 1.0
    from_today: bool = True
    primary_balance: float = CBO_PRIMARY_BALANCE
    shocks: tuple[Shock, ...] = field(default_factory=tuple)
    horizon: int = HORIZON


# ---- Calibration, computed once ----------------------------------------------------------------

def calibrate(s=None, at=None):
    """Everything the forward simulation needs, from backtest.setup().

    Takes: setup() dict (built if None), at (start quarter; default the latest with data). Returns: dict with the economy (h, g, rho, alpha, theta, k),
    our rule's design (r, beta_d, Sigma, design_alpha, lam, phi_pi, phi_n), the Taylor coefficients,
    debt repricing, the 10y pass-through, today's state (x, n, rate, Q, rstar, u_star, ten, dollar,
    debt, eff, quarter) and potential growth.
    """
    s = setup() if s is None else s
    df, p = s["df"], s["sho"]
    last = df["infl"].dropna().index[-1] if at is None else pd.Timestamp(at)
    debt_last = df["debt_gdp"].dropna().loc[:last].index[-1]
    eff = effective_rate(df).dropna().loc[:last]
    pot = df["gdp_pot"].dropna()
    return {
        "h": p["h"], "g": p["g"], "rho": p["rho"], "alpha": p["alpha"], "theta": p["theta"], "k": s["k"],
        "r": p["r"], "beta_d": p["beta_d"], "Sigma": p["Sigma"], "design_alpha": p["design_alpha"],
        "lam": p["lam"], "phi_pi": p["phi_pi"], "phi_n": p["phi_n"], "omega": p["omega"],
        "taylor": s["taylor"], "repricing": s["repricing"],
        "pass_through": float(estimate_k(df)["pass_through"]),
        "x": float(df.at[last, "infl_gap"]), "n": float(df.at[last, "u_gap"]),
        "rate": float(df.at[last, "fedfunds"]), "Q": float(s["qe_act"][last]),
        "rate_prev": float(df["fedfunds"].shift(1)[last]),
        "rstar": float(df["rstar"].dropna().loc[:last].iloc[-1]), "u_star": float(df.at[last, "u_star"]),
        "ten": float(df.at[last, "ten_year"]), "dollar": float(df.at[last, "dollar"]),
        "debt": float(df.at[debt_last, "debt_gdp"]), "eff": float(eff.iloc[-1]),
        "base_assets": float(s["base"][last]),
        "pot_growth": float(100 * ((pot.iloc[-1] / pot.iloc[-9]) ** 0.5 - 1)),
        "quarter": last,
    }


def lam_for(cal, omega):
    """Takes: calibrate() dict, weight on unemployment. Returns: our rule's loss-minimizing lambda."""
    return optimal_lambda(cal["h"], cal["g"], omega, cal["r"], cal["beta_d"], rho=cal["rho"],
                          Sigma=cal["Sigma"], alpha=cal["design_alpha"])["lam"]


def fed_implied_lambda(cal):
    """The damping the Fed's estimated rule implies, read as one of our rules.

    Takes: calibrate() dict. Returns: implied_lambda() dict (lam_ratio, lam_pi, lam_n, ...).
    """
    t = cal["taylor"]
    return implied_lambda(t["phi_pi"] - 1, t["phi_y"] * cal["theta"], cal["h"], cal["g"], cal["rho"],
                          cal["design_alpha"])


# ---- Simulation ---------------------------------------------------------------------------------

def _forcing(shocks, periods):
    """Shock paths by quarter.

    Takes: tuple of Shock, number of quarters. Returns: dict of arrays ex, en, tp (term premium level,
    pts), usd (safe-haven premium level, %). ex and en are the pushes added each quarter; each shock's
    pushes add up to its size. tp and usd jump on impact, hold while the shock lasts, then halve every 2 quarters.
    """
    out = {k: np.zeros(periods) for k in ("ex", "en", "tp", "usd")}
    for sh in shocks:
        spec, q = SHOCKS[sh.kind], max(1, int(sh.quarters))
        on = np.zeros(periods)
        on[sh.start:sh.start + q] = 1.0 / q
        out["ex"] += sh.size * spec["x"] * on
        out["en"] += sh.size * spec["n"] * on
        level = np.zeros(periods)
        for t in range(sh.start, periods):
            level[t] = 0.5 ** (max(0, t - sh.start - q + 1) / 2)    # full on impact, fades after
        out["tp"] += sh.size * spec["tp"] * level
        out["usd"] += sh.size * spec["usd"] * level
    return out


def _path(cal, rule, settings, lam, periods, shocks):
    """Inflation gap, unemployment gap and policy for `periods` quarters under one rule.

    Takes: calibrate() dict, "ours" or "taylor", Settings, our rule's lambda, periods, shocks.
    Returns: dict of arrays x, n, rate, shadow, target (rate the rule wants before gradualism), Q, tp, usd.
    """
    f = _forcing(shocks, periods)
    phi_pi, phi_n = gains(lam, cal["h"], cal["g"], cal["rho"], cal["design_alpha"])
    t_c, k, rstar = cal["taylor"], cal["k"], cal["rstar"]
    x, n = (cal["x"], cal["n"]) if settings.from_today else (0.0, 0.0)
    prev = cal["rate"] if settings.from_today else rstar + PI_STAR
    Q = cal["Q"] if settings.from_today else 0.0
    mem_shadow = cal["rate_prev"] if settings.from_today else prev
    cols = {c: np.zeros(periods) for c in ("x", "n", "rate", "shadow", "target", "Q")}
    for t in range(periods):
        x += f["ex"][t]
        n += f["en"][t]
        if rule == "ours":
            shadow = rstar + PI_STAR + x + phi_pi * x - phi_n * n
        else:
            shadow = (t_c["rho"] * mem_shadow + (1 - t_c["rho"]) * (rstar + PI_STAR)
                      + t_c["gamma_pi"] * x + t_c["gamma_y"] * (-cal["theta"] * n))
            mem_shadow = shadow
        target, Q_want = qe_step(shadow, Q, k)
        rate = target
        if settings.gradual:
            # cuts may go twice as fast as hikes (as in 2008 and 2020); bond purchases wait until
            # the rate has actually reached the floor
            rate = max(0.0, prev + float(np.clip(target - prev, -2 * settings.max_move, settings.max_move)))
            if Q_want > Q and rate > 0.0:
                Q_want = Q
        Q = Q_want
        stance = rate - Q / k
        z = stance - (PI_STAR + x) - rstar
        for c, v in (("x", x), ("n", n), ("rate", rate), ("shadow", shadow), ("target", target), ("Q", Q)):
            cols[c][t] = v
        x, n = cal["alpha"] * x - cal["h"] * n, cal["rho"] * n + cal["g"] * (z + f["tp"][t] / cal["pass_through"])
        prev = rate
    cols.update(tp=f["tp"], usd=f["usd"])
    return cols


def _markets(cal, rate, tp, usd, anchor):
    """10-year yield and dollar along a rate path.

    Takes: calibrate() dict, arrays of the policy rate, term-premium shock and safe-haven premium,
    anchor dict (tp0, usd0) fixed on the market's expected path. Returns: (ten, dollar) arrays.
    """
    neutral = cal["rstar"] + PI_STAR
    ext = np.concatenate([rate, np.full(40, neutral)])
    avg = np.array([ext[t:t + 40].mean() for t in range(len(rate))])
    gap_sum = np.array([(ext[t:] - neutral).sum() / 4 for t in range(len(rate))])
    ten = avg + anchor["tp0"] + tp
    dollar = cal["dollar"] * (1 + (gap_sum - anchor["usd0"] + usd) / 100)
    return ten, dollar


def _anchor(cal, settings):
    """Market pricing at the start: the estimated Taylor rule's no-shock path from the same start.

    Takes: calibrate() dict, Settings. Returns: dict tp0 (term premium that matches today's 10-year)
    and usd0 (expected rate-gap sum already in today's dollar).
    """
    n = settings.horizon + TAIL
    base = _path(cal, "taylor", settings, cal["lam"], n, ())
    neutral = cal["rstar"] + PI_STAR
    ext = np.concatenate([base["rate"], np.full(40, neutral)])
    ten0 = cal["ten"] if settings.from_today else neutral + 1.0
    return {"tp0": ten0 - ext[:40].mean(), "usd0": (ext - neutral).sum() / 4}


def _debt(cal, settings, x, n, rate, tp):
    """Debt held by the public and net interest, % of GDP.

    Takes: calibrate() dict, Settings, arrays x, n, rate, term-premium shock.
    Returns: (debt, interest, eff) arrays; eff is the average rate on the debt.
    """
    rep = cal["repricing"]
    delta, psi = rep["delta"], rep["psi"]
    b, eff = cal["debt"], cal["eff"]
    c = eff - psi * rate[0]     # so the average rate stays put if the policy rate does
    y = -cal["theta"] * n
    debt, interest, effs = (np.zeros(len(x)) for _ in range(3))
    for t in range(len(x)):
        eff = (1 - delta) * eff + delta * (c + psi * rate[t] + tp[t])
        growth = (1 + (PI_STAR + x[t]) / 400) * (1 + cal["pot_growth"] / 400)
        if t:
            growth *= (1 + y[t] / 100) / (1 + y[t - 1] / 100)
            b = b * (1 + eff / 400) / growth - settings.primary_balance / 4
        debt[t], interest[t], effs[t] = b, eff * b / 100, eff
    return debt, interest, effs


def run(cal, settings: Settings) -> pd.DataFrame:
    """One scenario under settings.rule.

    Takes: calibrate() dict, Settings. Returns: DataFrame by quarter (0 = latest data) with date, x, n,
    infl, unrate, rate, target, shadow, qe_gdp, stance (rate - QE/k), dq (change in QE), assets_gdp, ten, dollar, debt_gdp, interest_gdp, eff,
    loss (cumulative x^2 + omega*n^2), action ("Raise"/"Cut"/"Hold") and move (points).
    """
    lam = settings.lam if settings.lam is not None else lam_for(cal, settings.omega)
    periods = settings.horizon + TAIL
    p = _path(cal, settings.rule, settings, lam, periods, settings.shocks)
    # Markets see a shock only once it has hit: in quarter t they price the path that follows from
    # the shocks started by t. The model is deterministic, so one run per information set is enough.
    anchor = _anchor(cal, settings)
    ten, dollar = np.zeros(periods), np.zeros(periods)
    known_runs = {}
    for t in range(periods):
        known = tuple(sh for sh in settings.shocks if sh.start <= t)
        if known not in known_runs:
            q = p if len(known) == len(settings.shocks) else _path(cal, settings.rule, settings, lam, periods, known)
            known_runs[known] = _markets(cal, q["rate"], p["tp"], p["usd"], anchor)
        ten[t], dollar[t] = known_runs[known][0][t], known_runs[known][1][t]
    sl = slice(0, settings.horizon)
    x, n, rate = p["x"][sl], p["n"][sl], p["rate"][sl]
    debt, interest, eff = _debt(cal, settings, x, n, rate, p["tp"][sl])
    prev = np.concatenate([[cal["rate"] if settings.from_today else cal["rstar"] + PI_STAR], rate[:-1]])
    move = rate - prev
    out = pd.DataFrame({
        "date": pd.date_range(cal["quarter"], periods=settings.horizon, freq="QS"),
        "x": x, "n": n, "infl": PI_STAR + x, "unrate": cal["u_star"] + n,
        "rate": rate, "target": p["target"][sl], "shadow": p["shadow"][sl],
        "qe_gdp": p["Q"][sl], "stance": rate - p["Q"][sl] / cal["k"], "assets_gdp": cal["base_assets"] + p["Q"][sl],
        "ten": ten[sl], "dollar": dollar[sl], "debt_gdp": debt, "interest_gdp": interest, "eff": eff,
        "tp": p["tp"][sl], "usd_premium": p["usd"][sl],
        "loss": np.cumsum(x ** 2 + settings.omega * n ** 2), "move": move,
    })
    q_prev = np.concatenate([[cal["Q"] if settings.from_today else 0.0], p["Q"][sl][:-1]])
    out["dq"] = out["qe_gdp"] - q_prev
    out["action"] = np.where(move > 0.124, "Raise", np.where(move < -0.124, "Cut", "Hold"))
    out.index.name = "quarter"
    return out


def compare(cal, settings: Settings) -> dict[str, pd.DataFrame]:
    """Takes: calibrate() dict, Settings. Returns: {"ours": frame, "taylor": frame}, same shocks and start."""
    return {r: run(cal, Settings(**{**settings.__dict__, "rule": r})) for r in ("ours", "taylor")}


def stabilizing_balance(debt, eff, growth_nominal):
    """Primary balance that holds debt/GDP constant: b*(i - g)/(1 + g).

    Takes: debt (% of GDP), eff (average rate on the debt, %), growth_nominal (%). Returns: % of GDP.
    """
    return debt * (eff - growth_nominal) / (100 + growth_nominal)


# ---- Plain language -----------------------------------------------------------------------------

def _q(ts):
    """Takes a date. Returns e.g. '2027 Q1'."""
    return f"{ts.year} Q{ts.quarter}"


def decision_log(frame: pd.DataFrame) -> list[str]:
    """One plain-language line per quarter (two FOMC meetings) for the scenario.

    Takes: run() frame. Returns: list of strings, one per row.
    """
    lines = []
    for _, r in frame.iterrows():
        bp = round(r["move"] * 100 / 25) * 25
        verb = {"Raise": f"raise {abs(bp):.0f}bp to", "Cut": f"cut {abs(bp):.0f}bp to", "Hold": "hold at"}[r["action"]]
        why = []
        if abs(r["x"]) >= 0.25:
            why.append(f"inflation {r['infl']:.1f}%, {abs(r['x']):.1f} {'above' if r['x'] > 0 else 'below'} target")
        else:
            why.append(f"inflation on target at {r['infl']:.1f}%")
        if abs(r["n"]) >= 0.25:
            why.append(f"unemployment {r['unrate']:.1f}%, {abs(r['n']):.1f} {'above' if r['n'] > 0 else 'below'} its natural rate")
        bs = ""
        if r["dq"] > 0.05:
            bs = f" Rate at the floor, so buying bonds (QE): holdings {r['qe_gdp']:.1f}% of GDP above normal."
        elif r["dq"] < -0.05:
            bs = " Letting bonds run off (QT)."
        elif r["qe_gdp"] > 0.05:
            bs = " Holding the bond portfolio steady."
        lag = "" if abs(r["target"] - r["rate"]) < 0.13 else f" Heading for {r['target']:.2f}% step by step."
        if r["qe_gdp"] > 0.05 and r["rate"] - r["stance"] > 0.1:
            bs += f" Counting bond holdings, the overall stance is {r['stance']:.2f}%."
        lines.append(f"{_q(r['date'])}: {verb} {r['rate']:.2f}%. {why[0].capitalize()}"
                     + (f"; {why[1]}" if len(why) > 1 else "") + "." + lag + bs)
    return lines


if __name__ == "__main__":
    cal = calibrate()
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in cal.items() if not isinstance(v, (dict, list))})
    for om in PREFERENCES.values():
        print("omega", om, "lam", round(lam_for(cal, om), 4))
    print("Fed implied lambda", fed_implied_lambda(cal))
    base = compare(cal, Settings())
    for r, f in base.items():
        print(r, f[["infl", "unrate", "rate", "target", "ten", "dollar", "debt_gdp", "interest_gdp"]].iloc[[0, 1, 2, 4, 8, 23]].round(2).to_string())
    print("\n".join(decision_log(base["ours"])[:6]))
