#Estimate the SHO model's structural slopes from data/clean/quarterly.csv
#Quarterly time step. HAC (Newey-West, 4 lags) standard errors throughout.
#  h:     accelerationist Phillips curve   pi_{t+1} - pi_t = c - h*u_gap_t
#  theta: Okun's law (gap form)            y_gap_t = c - theta*u_gap_t
#  beta:  IS curve                         y_gap_{t+1} = c + rho*y_gap_t - beta*r_gap_t
#  g = beta/theta maps the IS curve into unemployment-gap units, since n = -y_gap/theta.
#  Sigma: covariance of the regression residuals, i.e. the shocks to (x, n) each quarter.
#  alpha: inflation persistence once expectations are anchored (from 1985), holding h at its
#         structural value: x_{t+1} = alpha*x_t - h*u_gap_t. Before 1985 alpha = 1.

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

COVID = ("2020-01-01", "2021-12-31")
# Default window for the structural slopes: before the dual mandate (Federal Reserve Reform Act,
# Nov 1977) the Fed did not systematically offset shocks (Clarida, Gali and Gertler 2000), so the
# data still show how the economy responds. Later samples understate h and g because policy hides
# the relationship (McLeay and Tenreyro 2019), including at the zero lower bound, where the Fed
# still moved markets through guidance and the balance sheet.
STRUCTURAL_SAMPLE = ("1960", "1977")
ANCHORED_FROM = "1985-01-01"    # inflation expectations anchored after the Volcker disinflation


def load(path="data/clean/quarterly.csv"):
    """Takes: path to the clean quarterly CSV. Returns: DataFrame with lead/derived columns added."""
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df["d_infl_lead"] = df["infl"].shift(-1) - df["infl"]
    df["y_gap_lead"] = df["y_gap"].shift(-1)
    df["covid"] = (df.index >= COVID[0]) & (df.index <= COVID[1])
    return df


def _sample(df, start, end, exclude_covid, exclude_zlb=False):
    """Takes: df, date window, exclusion flags. Returns: the filtered rows."""
    s = df.loc[start:end]
    if exclude_covid:
        s = s[~s["covid"]]
    if exclude_zlb:
        s = s[~s["zlb"]]
    return s


def _ols(formula, data):
    """Takes: a statsmodels formula and data. Returns: fitted OLS with HAC standard errors."""
    return smf.ols(formula, data).fit(cov_type="HAC", cov_kwds={"maxlags": 4})


def estimate_h(df, start="1960", end=None, exclude_covid=True):
    """Phillips curve slope h.

    Takes: df from load(), sample window, whether to drop 2020-21.
    Returns: dict with h, se, const, r2, nobs, resid (inflation shocks).
    """
    m = _ols("d_infl_lead ~ u_gap", _sample(df, start, end, exclude_covid))
    return {"h": -m.params["u_gap"], "se": m.bse["u_gap"], "const": m.params["Intercept"],
            "r2": m.rsquared, "nobs": int(m.nobs), "resid": m.resid}


def estimate_theta(df, start="1960", end=None, exclude_covid=True):
    """Okun coefficient theta (percent output gap per point of unemployment gap).

    Takes: df from load(), sample window, whether to drop 2020-21.
    Returns: dict with theta, se, r2, nobs.
    """
    m = _ols("y_gap ~ u_gap", _sample(df, start, end, exclude_covid))
    return {"theta": -m.params["u_gap"], "se": m.bse["u_gap"], "r2": m.rsquared,
            "nobs": int(m.nobs)}


def estimate_beta(df, start="1960", end=None, exclude_covid=True, exclude_zlb=True,
                  rstar="time_varying"):
    """IS curve: response of next quarter's output gap to the real-rate gap.

    Takes: df from load(), sample window, exclusion flags,
           rstar ("time_varying" uses each quarter's HLW r*, "constant" uses its sample mean).
    Returns: dict with beta, se, rho (output gap persistence), rho_se, r2, nobs,
             resid (output gap shocks).
    """
    s = _sample(df, start, end, exclude_covid, exclude_zlb).copy()
    if rstar == "constant":
        s["real_rate_gap"] = s["real_rate"] - s["rstar"].mean()
    m = _ols("y_gap_lead ~ y_gap + real_rate_gap", s)
    return {"beta": -m.params["real_rate_gap"], "se": m.bse["real_rate_gap"],
            "rho": m.params["y_gap"], "rho_se": m.bse["y_gap"], "r2": m.rsquared,
            "nobs": int(m.nobs), "resid": m.resid}


def shock_cov(h_fit, theta_fit, beta_fit):
    """Covariance of the quarterly shocks to the inflation gap x and unemployment gap n.

    Takes: the dicts returned by estimate_h, estimate_theta and estimate_beta.
    Returns: 2x2 numpy array Sigma; output gap shocks are converted to unemployment units
             with n = -y_gap/theta, and only quarters in both samples are used.
    """
    e = pd.concat([h_fit["resid"], -beta_fit["resid"] / theta_fit["theta"]], axis=1).dropna()
    return np.cov(e.values.T)


def estimate_alpha(df, h, start=ANCHORED_FROM, end=None, exclude_covid=True):
    """Inflation persistence with anchored expectations, given the structural Phillips slope.

    Takes: df from load(), h, sample window, whether to drop 2020-21.
    Returns: dict with alpha, se, nobs.
    """
    s = _sample(df, start, end, exclude_covid).copy()
    s["x_next_plus_hn"] = s["infl_gap"].shift(-1) + h * s["u_gap"]
    m = _ols("x_next_plus_hn ~ infl_gap - 1", s)
    return {"alpha": m.params["infl_gap"], "se": m.bse["infl_gap"], "nobs": int(m.nobs)}


def alpha_path(index, alpha, anchored_from=ANCHORED_FROM):
    """Takes: a DatetimeIndex, anchored alpha. Returns: Series, 1 before anchored_from, alpha after."""
    return pd.Series(np.where(index >= anchored_from, alpha, 1.0), index=index)


def estimate_all(df, start=STRUCTURAL_SAMPLE[0], end=STRUCTURAL_SAMPLE[1], rstar="time_varying"):
    """All slopes on one sample, plus anchored inflation persistence.

    Takes: df from load(), sample window, r* treatment.
    Returns: dict with h, theta, beta, g (= beta/theta), rho, alpha (from ANCHORED_FROM on),
             Sigma (shock covariance).
    """
    h = estimate_h(df, start, end)
    theta = estimate_theta(df, start, end)
    beta = estimate_beta(df, start, end, rstar=rstar)
    return {"h": h["h"], "theta": theta["theta"], "beta": beta["beta"],
            "g": beta["beta"] / theta["theta"], "rho": beta["rho"],
            "alpha": estimate_alpha(df, h["h"])["alpha"], "Sigma": shock_cov(h, theta, beta)}


if __name__ == "__main__":
    df = load()
    rows = []
    for start, end in [("1960", None), ("1960", "1984"), ("1985", None), ("2000", None)]:
        h, t = estimate_h(df, start, end), estimate_theta(df, start, end)
        for rs in ["time_varying", "constant"]:
            b = estimate_beta(df, start, end, rstar=rs)
            rows.append({"sample": f"{start}-{end or 'now'}", "rstar": rs,
                         "h": h["h"], "h_se": h["se"], "theta": t["theta"],
                         "beta": b["beta"], "beta_se": b["se"], "rho": b["rho"],
                         "g": b["beta"] / t["theta"]})
    print(pd.DataFrame(rows).round(3).to_string(index=False))
