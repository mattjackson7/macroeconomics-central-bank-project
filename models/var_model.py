#VAR: an independent statistical model of the economy, to check the SHO results outside our own model
#Variables (quarterly, percentage points): c = commodity price inflation (relative to its 1961-77
#average), x = inflation gap, n = unemployment gap, z = real policy rate gap (fed funds - inflation
#- r*). Estimated on 1961-1977, before the dual mandate, like the structural slopes; no constants,
#since zero gaps are the steady state.
#Identification (Christiano, Eichenbaum and Evans 1999): ordering c, x, n, z, so the economy does
#not react to policy within the quarter. Commodity prices come first because without them a small
#VAR shows inflation rising after rate hikes (the "price puzzle", Sims 1992): the Fed raised rates
#when it saw commodity prices rising. The c, x and n equations are the economy; the z equation is the
#Fed's old reaction function, which each rule replaces in the replay.
#The replay that counts is 1965-85 with the oil shocks only (backtest.OIL_EVENTS), the VAR's own era.
#After 1985 commodity prices pass far less into core inflation (anchored expectations), so a VAR
#estimated on 1961-77 turns the 2008 commodity crash into deep deflation under any rule; the
#since-1996 run is written for reference only (era "1996-2026, out of era").
#Writes data/output/var_irf.csv, var_replay_1970s.csv, var_replay_since1996.csv and var_scores.csv.
#Separately, forecast() fits a forecasting VAR on the modern economy (1985-2019, before COVID) for the
#dashboard's 4-quarter outlook and writes data/output/var_forecast.csv. That VAR describes the economy
#under the Fed's past behaviour; it is not used for the policy comparisons.
#Run from the repo root after backtest.py: python models/var_model.py

import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR
from backtest import (OIL_END, OIL_EVENTS, OIL_START, PI_STAR, REPLAY_END, REPLAY_START, _debt, _policy,
                      score, setup, variant)
from estimate import STRUCTURAL_SAMPLE

VARS = ["c", "x", "n", "z"]
FORECAST_VARS = {"core_pce": "infl", "unrate": "unrate", "gdp_growth": "gdp_growth", "policy_rate": "fedfunds"}
FORECAST_SAMPLE = ("1985", "2019")
FORECAST_HORIZON = 4          # quarters
FORECAST_BAND = 0.68          # coverage of the reported interval
MAX_LAGS = 4


def var_data(s):
    """Takes: backtest setup() dict. Returns: DataFrame of c, x, n, z (QE counts toward the stance)."""
    df = s["df"]
    c = df["commodity_infl"] - df["commodity_infl"].loc[STRUCTURAL_SAMPLE[0]:STRUCTURAL_SAMPLE[1]].mean()
    z = df["fedfunds"] - s["qe_act"] / s["k"] - df["infl"] - df["rstar"]
    return pd.DataFrame({"c": c, "x": df["infl_gap"], "n": df["u_gap"], "z": z}).dropna()


def fit(s, start=STRUCTURAL_SAMPLE[0], end=STRUCTURAL_SAMPLE[1]):
    """Takes: setup() dict, sample window. Returns: fitted statsmodels VAR results (lags by AIC)."""
    return VAR(var_data(s).loc[start:end]).fit(maxlags=MAX_LAGS, ic="aic", trend="n")


def irf_comparison(s, res, horizon=20):
    """Response to a 1-point policy shock: the VAR vs the SHO model fed the same rate path.

    Takes: setup() dict, fitted VAR, number of quarters.
    Returns: DataFrame by quarter with z (VAR rate path), x_var, n_var, x_model, n_model.
    """
    irf = res.irf(horizon).orth_irfs[:, :, VARS.index("z")]
    irf = irf / irf[0, VARS.index("z")]                   # scale to a 1-point rise in z on impact
    out = pd.DataFrame(irf, columns=[f"{v}_var" for v in VARS]).rename(columns={"z_var": "z"})
    out = out.drop(columns="c_var")
    x = n = 0.0
    xm, nm = [], []
    for z in out["z"]:
        xm.append(x)
        nm.append(n)
        x, n = x - s["h"] * n, s["rho"] * n + s["g"] * z   # alpha = 1, as in the estimation era
    out["x_model"], out["n_model"] = xm, nm
    out.index.name = "quarter"
    return out


def replay(s, res, policy, start=REPLAY_START, end=REPLAY_END, shocks="events"):
    """Replay start..end with the VAR as the economy and `policy` setting the rate.

    Takes: setup() dict, fitted VAR, policy name ("actual", "taylor", "sho"), window, shock set
           ("all" reproduces history under the actual policy; "events" keeps only s["events"]).
    Returns: frame in the same format as backtest.simulate().
    """
    df, data = s["df"], var_data(s)
    p, A = res.k_ar, res.coefs                           # A[j] multiplies y_{t-1-j}
    resid = data - sum(data.shift(j + 1).values @ A[j].T for j in range(p))
    keep = pd.Series(shocks == "all", index=data.index)
    if shocks == "events":
        for a, b in s["events"].values():
            keep.loc[a:b] = True
    idx = data.loc[start:end].index
    hist = [data.loc[:idx[0]].iloc[-1 - j - 1].values for j in range(p)]   # y_{t-1}, y_{t-2}, ...
    rule = _policy(policy, s)
    mem = {} if policy == "actual" else {"Q": s["qe_act"][idx[0]]}
    rows = []
    for t in idx:
        pred = sum(A[j] @ hist[j] for j in range(p))
        c, x, n = pred[:3] + (resid.loc[t, ["c", "x", "n"]].values if keep[t] else 0.0)
        rate, Q = rule(t, x, n, mem)
        mem.update(rate=rate, Q=Q)
        stance = rate - Q / s["k"]
        z = stance - (PI_STAR + x) - df.at[t, "rstar"]
        hist = [np.array([c, x, n, z])] + hist[:-1]
        rows.append({"date": t, "x": x, "n": n, "infl": PI_STAR + x, "unrate": df.at[t, "u_star"] + n,
                     "rate": rate, "qe_gdp": Q, "stance": stance, "z": z, "y_gap": -s["theta"] * n})
    sim = pd.DataFrame(rows).set_index("date")
    sim["debt_gdp"] = _debt(s, sim)
    return sim


def forecast(df, sample=FORECAST_SAMPLE, horizon=FORECAST_HORIZON, band=FORECAST_BAND):
    """Forecast inflation, unemployment, GDP growth and the policy rate with a modern VAR.

    Takes: clean quarterly DataFrame, estimation window, horizon in quarters, interval coverage.
    Returns: DataFrame indexed by variable (core_pce, unrate, gdp_growth, policy_rate) with value,
             lower, upper, target_date (quarter forecast, as its last day), as_of (last quarter used)
             and lags.
    """
    data = df[list(FORECAST_VARS.values())].dropna()
    res = VAR(data.loc[sample[0]:sample[1]]).fit(maxlags=MAX_LAGS, ic="aic", trend="c")
    last = data.iloc[-res.k_ar:].values
    point, lo, hi = res.forecast_interval(last, steps=horizon, alpha=1 - band)
    end = data.index[-1]
    target = end + pd.DateOffset(months=3 * horizon) + pd.offsets.QuarterEnd(0)
    rows = {key: {"value": point[-1, i], "lower": lo[-1, i], "upper": hi[-1, i], "target_date": target,
                  "as_of": end + pd.offsets.QuarterEnd(0), "lags": res.k_ar}
            for i, key in enumerate(FORECAST_VARS)}
    return pd.DataFrame(rows).T


if __name__ == "__main__":
    s = setup()
    res = fit(s)
    roots = np.abs(res.roots).min()
    print(f"VAR({res.k_ar}) on {res.nobs} quarters; stable: {res.is_stable()} (smallest root modulus {roots:.3f})")

    check = replay(s, res, "actual", shocks="all")
    err = (check[["x", "n"]] - var_data(s).loc[check.index, ["x", "n"]]).abs().max().max()
    print(f"check: actual policy with all VAR shocks reproduces history, max error {err:.1e}")

    irf = irf_comparison(s, res)
    irf.to_csv("data/output/var_irf.csv")
    print(irf.iloc[[0, 1, 2, 4, 8, 12, 16, 20]].round(3).to_string())

    rows = []
    oil = variant(s, events=OIL_EVENTS)
    for era, v, start, end, path in [("1965-85, oil shocks", oil, OIL_START, OIL_END, "var_replay_1970s"),
                                     ("1996-2026, out of era", s, REPLAY_START, REPLAY_END, "var_replay_since1996")]:
        sims = {p: replay(v, res, p, start, end) for p in ["taylor", "sho"]}
        pd.concat(sims, names=["policy"]).reset_index().to_csv(f"data/output/{path}.csv", index=False)
        rows += [{"model": "VAR", "era": era, "policy": p, **score(sim)} for p, sim in sims.items()]
    scores = pd.DataFrame(rows)
    scores.to_csv("data/output/var_scores.csv", index=False)

    fc = forecast(s["df"])
    fc.to_csv("data/output/var_forecast.csv", index_label="variable")
    print(f"forecast VAR({int(fc['lags'].iloc[0])}) on {FORECAST_SAMPLE[0]}-{FORECAST_SAMPLE[1]}, "
          f"{FORECAST_HORIZON} quarters ahead of {fc['as_of'].iloc[0].date()}:")
    print(fc[["value", "lower", "upper"]].astype(float).round(2).to_string())
    print(scores[["era", "policy", "loss_w0.25", "loss_w1.0", "loss_w4.0", "infl_rms", "ugap_rms", "peak_infl",
                  "peak_ugap", "quarters_at_zlb"]].round(2).to_string(index=False))
