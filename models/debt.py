#Debt-to-GDP and interest cost under a different policy rate path
#Static counterfactual: same deficits (before interest) and same GDP as history; only the
#interest rate the Treasury pays changes. Debt reprices gradually as it matures:
#    gap_t = (1 - delta)*gap_{t-1} + delta*psi*(policy_t - fedfunds_t)
#gap is the change in the average interest rate on the debt, delta the share repriced per
#quarter and psi the long-run pass-through, both estimated from budget interest data.
#Extra debt E builds up from the extra interest, and itself pays interest:
#    E_t = E_{t-1}*(1 + (eff_t + gap_t)/400) + D_{t-1}*gap_t/400
#Run from the repo root after balance_sheet.py: python models/debt.py

import pandas as pd
import statsmodels.formula.api as smf

STARTS = ["1970-01-01", "2008-07-01", "2021-01-01"]   # full history and the two recent episodes


def effective_rate(df):
    """Average interest rate the Treasury pays on debt held by the public, percent per year.

    Takes: clean quarterly DataFrame. Returns: Series (fiscal-year interest over average debt).
    """
    return 100 * df["interest_outlays"] / df["debt_public"].rolling(4).mean()


def estimate_repricing(df, start="1972"):
    """How fast the average rate on the debt follows the fed funds rate, from fiscal-year data.

    Takes: clean quarterly DataFrame, start of the sample.
    Returns: dict with delta (share of the debt repriced per quarter), psi (long-run pass-through
             from fed funds to the average rate), avg_maturity_years (1/delta), r2.
    """
    fy = pd.DataFrame({"eff": effective_rate(df), "ff": df["fedfunds"].rolling(4).mean()})
    fy = fy[fy.index.month == 7].loc[start:].dropna()     # Q3 closes the fiscal year
    fy["eff_lag"] = fy["eff"].shift(1)
    m = smf.ols("eff ~ eff_lag + ff", fy).fit()
    b, c = m.params["eff_lag"], m.params["ff"]
    delta = 1 - b ** 0.25
    return {"delta": delta, "psi": c / (1 - b), "avg_maturity_years": 1 / delta / 4,
            "r2": m.rsquared, "nobs": int(m.nobs)}


def counterfactual(df, policy, delta, psi, start):
    """Debt and interest paths if the policy rate had been `policy` from `start` on.

    Takes: clean quarterly DataFrame, Series of policy rates (percent), delta, psi, start date.
    Returns: DataFrame with eff_gap (change in the average rate on the debt), extra_debt_bn,
             debt_gdp and interest_gdp under the alternative path.
    """
    d = df.assign(eff=effective_rate(df)).loc[start:]
    d = d.dropna(subset=["debt_public", "gdp_nominal", "interest_gdp", "eff"])
    eff = d["eff"]
    gap, E, D_prev, rows = 0.0, 0.0, None, []
    for t in d.index:
        gap = (1 - delta) * gap + delta * psi * (policy[t] - d.at[t, "fedfunds"])
        extra = 0.0 if D_prev is None else E * (eff[t] + gap) / 100 + D_prev * gap / 100
        E += extra / 4
        D_prev = d.at[t, "debt_public"]
        rows.append({"date": t, "eff_gap": gap, "extra_debt_bn": E,
                     "debt_gdp": 100 * (D_prev + E) / d.at[t, "gdp_nominal"],
                     "interest_gdp": d.at[t, "interest_gdp"] + 100 * extra / d.at[t, "gdp_nominal"]})
    return pd.DataFrame(rows).set_index("date")


if __name__ == "__main__":
    df = pd.read_csv("data/clean/quarterly.csv", index_col=0, parse_dates=True)
    bs = pd.read_csv("data/output/balance_sheet.csv", index_col=0, parse_dates=True)
    rep = estimate_repricing(df)
    out = df[["fedfunds", "debt_gdp", "interest_gdp"]].loc["1970":].copy()
    out["effective_rate"] = effective_rate(df)
    out["sho_rate"] = bs["sho_rate"]
    for start in STARTS:
        cf = counterfactual(df, bs["sho_rate"], rep["delta"], rep["psi"], start)
        tag = start[:4]
        out[f"debt_gdp_sho_{tag}"] = cf["debt_gdp"]
        out[f"interest_gdp_sho_{tag}"] = cf["interest_gdp"]
    out.index.name = "date"
    out.to_csv("data/output/debt.csv")
    print(f"repricing: delta = {rep['delta']:.3f}/quarter (avg maturity {rep['avg_maturity_years']:.1f} yrs), "
          f"psi = {rep['psi']:.2f}, R2 = {rep['r2']:.3f}, n = {rep['nobs']}")
