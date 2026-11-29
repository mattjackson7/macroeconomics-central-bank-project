#Compare the actual fed funds rate with policy rules, quarter by quarter.
#Static counterfactual: each rule is given the actual historical gaps (rates do not feed back
#into the economy; the VAR is for that). Run from the repo root: python models/compare.py
#Writes to data/output/:
#  comparison.csv                 revised data, 1960 to now
#  comparison_vintage_<ep>.csv    real-time data for each validation episode
#  sho_params.json                the estimates and coefficients for each SHO rule
#  zlb_grid.csv                   ZLB risk and outcomes for each (omega, r) combination
#  zlb_min_r.csv                  for each omega, the r that minimizes ZLB risk
#
#Adding a rule: any function that takes a clean quarterly DataFrame (data/clean/*.csv) and
#returns a Series of recommended nominal rates (percent, same index). Add it to rules() below.

import glob
import json
import os
import numpy as np
import pandas as pd
from estimate import STRUCTURAL_SAMPLE, load, estimate_all
from scipy.optimize import minimize_scalar
from sho_rule import optimal_lambda, rate_stats

# Preference parameters
OMEGA = 1.0     # weight on the unemployment gap: equal to inflation, as in the dual mandate
R = None        # aversion to large real-rate moves; None = the r that minimizes ZLB risk for
                # this omega (r ~ 0.56 + 0.09*omega; the resulting rule is the same for any omega)
BETA_D = 0.99   # quarterly discount factor
DESIGN_ALPHA = 1.0  # inflation persistence the rule is designed for: 1 = no help from anchored
                    # expectations, which a rule has to earn rather than assume
ZLB_FLOOR = 0.0


def sho_params(df, omega=OMEGA, r=R, beta_d=BETA_D, start=STRUCTURAL_SAMPLE[0],
               end=STRUCTURAL_SAMPLE[1], design_alpha=DESIGN_ALPHA):
    """Estimate the economy and choose the SHO rule once, for the whole comparison.

    Takes: df from estimate.load(), preference parameters (r=None picks the r that minimizes
           ZLB risk), estimation window, inflation persistence to design the rule for.
    Returns: dict with h, theta, beta, g, rho, alpha (the economy's, from 1985), design_alpha,
             Sigma (as nested list), omega, r, beta_d, r_star, lam, phi_pi, phi_n, at_boundary,
             and the rate_stats() outcomes at design_alpha (sd_x, sd_n, sd_i, p_zlb).
    """
    e = estimate_all(df, start, end)
    design = dict(e, alpha=design_alpha)
    r_star = float(df["rstar"].dropna().iloc[-1])
    if r is None:
        r = float(zlb_min_r(design, r_star, [omega])["r"].iloc[0])
    p = {k: float(v) for k, v in e.items() if k != "Sigma"}
    p.update(Sigma=e["Sigma"].tolist(), estimation_sample=f"{start}-{end or 'now'}", beta_d=beta_d,
             design_alpha=design_alpha, **zlb_point(design, omega, r, r_star, beta_d))
    return p


def sho_rate(df, params):
    """SHO recommended nominal rate: i = r* + pi + phi_pi*x - phi_n*n (Fisher step, pi^e = pi).

    Takes: clean quarterly DataFrame, dict from sho_params(). Returns: Series of rates (percent).
    """
    z = params["phi_pi"] * df["infl_gap"] - params["phi_n"] * df["u_gap"]
    return df["rstar"] + df["infl"] + z


def rules(params, params_unconstrained):
    """Takes: dicts from sho_params() for the baseline and the r = 0 rule.
    Returns: dict of rule name -> function(df) -> rate Series.
    """
    return {
        "sho": lambda d: sho_rate(d, params),
        "sho_unconstrained": lambda d: sho_rate(d, params_unconstrained),
        # "fed_rule": taylor.fed_rule_rate,   # Amie: estimated Taylor rule goes here
    }


def zlb_point(e, omega, r, r_star, beta_d=BETA_D):
    """Takes: estimate_all() dict, omega, r, neutral rate. Returns: dict of SHO rule and rate_stats."""
    opt = optimal_lambda(e["h"], e["g"], omega, r, beta_d, rho=e["rho"], Sigma=e["Sigma"],
                         alpha=e["alpha"])
    st = rate_stats(opt["lam"], e["h"], e["g"], e["Sigma"], r_star, rho=e["rho"], alpha=e["alpha"])
    return {"omega": omega, "r": r, "r_star": r_star, "lam": opt["lam"], "phi_pi": opt["phi_pi"],
            "phi_n": opt["phi_n"], "at_boundary": opt["at_boundary"], **st}


def zlb_grid(e, r_star, omegas, rs):
    """Takes: estimate_all() dict, neutral rate, lists of omega and r. Returns: one row per pair."""
    return pd.DataFrame([zlb_point(e, om, r, r_star) for om in omegas for r in rs])


def zlb_min_r(e, r_star, omegas, r_bounds=(0.0, 5.0)):
    """For each omega, the r that minimizes the share of quarters at the ZLB.

    Takes: estimate_all() dict, neutral rate, list of omega, search range for r.
    Returns: DataFrame with one row per omega (same columns as zlb_grid).
    """
    rows = []
    for om in omegas:
        res = minimize_scalar(lambda r: zlb_point(e, om, r, r_star)["p_zlb"],
                              bounds=r_bounds, method="bounded", options={"xatol": 1e-3})
        rows.append(zlb_point(e, om, float(res.x), r_star))
    return pd.DataFrame(rows)


def build(df, rule_fns):
    """Table of the actual rate, each rule's rate, and the gaps between them.

    Takes: clean quarterly DataFrame, dict from rules().
    Returns: DataFrame with the inputs, fedfunds, and for each rule <name> (floored at the
             zero lower bound), <name>_shadow (unfloored; below zero it is the stimulus the
             balance sheet has to supply) and <name>_minus_actual.
    """
    out = df[["fedfunds", "infl", "infl_gap", "unrate", "u_star", "u_gap", "rstar", "zlb"]].copy()
    for name, fn in rule_fns.items():
        out[f"{name}_shadow"] = fn(df)
        out[name] = out[f"{name}_shadow"].clip(lower=ZLB_FLOOR)
        out[f"{name}_minus_actual"] = out[name] - out["fedfunds"]
    return out


if __name__ == "__main__":
    os.makedirs("data/output", exist_ok=True)
    df = load()
    params = sho_params(df)
    params_unc = sho_params(df, r=0.0)
    e = dict(estimate_all(df), alpha=DESIGN_ALPHA)
    fns = rules(params, params_unc)

    with open("data/output/sho_params.json", "w") as f:
        json.dump({"sho": params, "sho_unconstrained": params_unc}, f, indent=2)

    cmp = build(df, fns)
    cmp.to_csv("data/output/comparison.csv")
    for name, p in [("sho", params), ("sho_unconstrained", params_unc)]:
        print(f"{name}: omega={p['omega']} r={p['r']:.3f} lam={p['lam']:.3f} phi_pi={p['phi_pi']:.2f}"
              f" phi_n={p['phi_n']:.2f} ZLB risk={p['p_zlb']:.1%}")
    print(cmp[["fedfunds", "sho", "sho_shadow", "sho_unconstrained"]].tail(4).round(2).to_string())

    r_star = float(df["rstar"].dropna().iloc[-1])
    omegas = [0.0, 0.25, 0.5, 1.0, 2.0, 5.0]
    grid = zlb_grid(e, r_star, omegas, [0.0, 0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0])
    grid.to_csv("data/output/zlb_grid.csv", index=False)
    best = zlb_min_r(e, r_star, omegas)
    best.to_csv("data/output/zlb_min_r.csv", index=False)

    for path in sorted(glob.glob("data/clean/vintage_*.csv")):
        episode = os.path.basename(path)[len("vintage_"):-len(".csv")]
        v = pd.read_csv(path, index_col=0, parse_dates=True)
        vc = build(v, fns)
        vc.to_csv(f"data/output/comparison_vintage_{episode}.csv")
        last = vc.index[-1]
        print(f"{episode}: {last.date()} real-time SHO {vc.loc[last, "sho"]:.2f}"
              f" vs revised {cmp.loc[last, "sho"]:.2f}, actual {vc.loc[last, 'fedfunds']:.2f}")
