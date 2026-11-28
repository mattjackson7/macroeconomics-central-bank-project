#QE/QT rule: deliver the SHO rule's stance with the balance sheet when the rate is at zero.
#Stock view of QE: the stimulus comes from the assets held (as % of GDP), and k percent of GDP
#in extra assets is worth a 1-point cut in the policy rate. The rule keeps
#    i - (A - base)/k = s        (s = the SHO rule's shadow rate)
#  QE: when s < 0, i = 0 and A rises toward base + k*(-s), by at most qe_cap per quarter
#  QT: when s rises, A falls back toward base by at most qt_cap per quarter; while extra assets
#      remain, i is set higher to offset their stimulus
#Run from the repo root after compare.py: python models/balance_sheet.py

import pandas as pd
import statsmodels.formula.api as smf

QE_CAP = 3.0    # max purchases, % of GDP per quarter (~ QE1's average pace); stops a one-quarter
                # spike in the shadow rate (2020 Q2) from buying a stock that takes years to unwind
QT_CAP = 1.0    # max balance sheet runoff, % of GDP per quarter (~ the Fed's 2022 caps)


def estimate_k(df, pass_through_sample=("1985", "2008")):
    """Percent of GDP in asset purchases equivalent to a 1-point policy rate cut.

    Takes: clean quarterly DataFrame, sample for the rate pass-through (before the ZLB).
    Returns: dict with pass_through (10y yield change per point of fed funds), qe_effect
             (10y change per 1% of GDP in Fed assets, ZLB quarters), their se, and
             k = pass_through / -qe_effect.
    """
    d = df.copy()
    d["d10"] = d["ten_year"].diff()
    d["dff"] = d["fedfunds"].diff()
    d["dA"] = d["fed_assets_gdp"].diff()
    hac = {"cov_type": "HAC", "cov_kwds": {"maxlags": 2}}
    pt = smf.ols("d10 ~ dff", d.loc[pass_through_sample[0]:pass_through_sample[1]]).fit(**hac)
    qe = smf.ols("d10 ~ dA", d[d["zlb"]]).fit(**hac)
    return {"pass_through": pt.params["dff"], "pass_through_se": pt.bse["dff"],
            "qe_effect": qe.params["dA"], "qe_effect_se": qe.bse["dA"],
            "k": pt.params["dff"] / -qe.params["dA"]}


def base_assets(df, years=("2003", "2007")):
    """Takes: clean quarterly DataFrame, pre-QE window. Returns: average Fed assets, % of GDP."""
    return float(df.loc[years[0]:years[1], "fed_assets_gdp"].mean())


def qe_path(shadow, k, base, qe_cap=QE_CAP, qt_cap=QT_CAP):
    """Policy rate and balance sheet that deliver a shadow-rate path.

    Takes: Series of shadow rates (percent), k (% of GDP per point), base (% of GDP),
           qe_cap and qt_cap (max purchases and runoff, % of GDP per quarter).
    Returns: DataFrame with rate (policy rate), assets_gdp, qe_gdp (assets above base), and
             stance (rate - qe_gdp/k; equals the shadow rate except while purchases are capped).
    """
    rows, A = [], base
    for t, s in shadow.items():
        target = base + k * max(0.0, -s)
        A = min(target, A + qe_cap) if target >= A else max(target, A - qt_cap)
        rate = max(0.0, s + (A - base) / k)
        rows.append({"date": t, "rate": rate, "assets_gdp": A, "qe_gdp": A - base,
                     "stance": rate - (A - base) / k})
    return pd.DataFrame(rows).set_index("date")


if __name__ == "__main__":
    df = pd.read_csv("data/clean/quarterly.csv", index_col=0, parse_dates=True)
    cmp = pd.read_csv("data/output/comparison.csv", index_col=0, parse_dates=True)
    est = estimate_k(df)
    base = base_assets(df)
    path = qe_path(cmp["sho_shadow"].dropna(), est["k"], base)

    out = pd.DataFrame({
        "fedfunds": df["fedfunds"],
        "fed_assets_gdp": df["fed_assets_gdp"],
        "sho_shadow": cmp["sho_shadow"],
        "sho_rate": path["rate"],
        "sho_assets_gdp": path["assets_gdp"],
        "sho_qe_gdp": path["qe_gdp"],
        "sho_assets_bn": path["assets_gdp"] * df["gdp_nominal"] / 100,
        "sho_stance": path["stance"],
    })
    out.index.name = "date"
    out.to_csv("data/output/balance_sheet.csv")

    print(f"pass-through {est['pass_through']:.3f} (se {est['pass_through_se']:.3f}), "
          f"QE effect {est['qe_effect']:.3f} (se {est['qe_effect_se']:.3f}) -> k = {est['k']:.1f}% of GDP"
          f" per point; base = {base:.1f}% of GDP")
