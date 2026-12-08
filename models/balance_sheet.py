#QE/QT rule: deliver the SHO rule's stance with the balance sheet when the rate is at zero.
#Stock view of QE: the stimulus comes from the assets held (as % of GDP), and k percent of GDP
#in extra assets is worth a 1-point cut in the policy rate. The rule keeps
#    i - (A - base)/k = s        (s = the SHO rule's shadow rate)
#  QE: when s < 0, i = 0 and A rises toward base + k*(-s), by at most qe_cap per quarter
#  QT: when s rises, A falls back toward base by at most qt_cap per quarter; while extra assets
#      remain, i is set higher to offset their stimulus
#Run from the repo root after compare.py: python models/balance_sheet.py

from pathlib import Path
import pandas as pd
import statsmodels.formula.api as smf


def max_qe_pace(df):
    """Takes: clean quarterly DataFrame. Returns: the Fed's fastest quarterly rise in assets, % of GDP."""
    return float(df["fed_assets_gdp"].diff().max())


# Max purchases, % of GDP per quarter: the fastest pace the Fed has actually achieved (2020 Q2),
# so the rule never buys faster than the real Fed did
QE_CAP = max_qe_pace(pd.read_csv(Path(__file__).resolve().parents[1] / "data/clean/quarterly.csv",
                                 index_col=0, parse_dates=True))
QT_CAP = 1.0    # max balance sheet runoff, % of GDP per quarter (~ the Fed's 2022 caps)
AMPLE_FROM = "2019-01-01"   # Fed adopts the ample-reserves framework (Jan 2019 FOMC statement)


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


def base_assets(df, scarce_years=("2003", "2007"), ample_from=AMPLE_FROM):
    """Balance sheet the Fed needs with no QE, % of GDP, quarter by quarter.

    Takes: clean quarterly DataFrame, pre-QE window, start of the ample-reserves framework.
    Returns: Series. Before ample_from: the 2003-07 average (scarce reserves). From ample_from:
             the 2019 low, where runoff had to stop once reserves ran short (Sept 2019 repo stress).
    """
    base = pd.Series(df.loc[scarce_years[0]:scarce_years[1], "fed_assets_gdp"].mean(), index=df.index)
    base[df.index >= ample_from] = df.loc[ample_from[:4], "fed_assets_gdp"].min()
    return base


def qe_path(shadow, k, base, qe_cap=QE_CAP, qt_cap=QT_CAP):
    """Policy rate and balance sheet that deliver a shadow-rate path.

    Takes: Series of shadow rates (percent), k (% of GDP per point), base (Series from
           base_assets(), % of GDP), qe_cap and qt_cap (max purchases and runoff, % of GDP per
           quarter; they apply to the QE stock, not to changes in the base).
    Returns: DataFrame with rate (policy rate), assets_gdp, qe_gdp (assets above base), and
             stance (rate - qe_gdp/k; equals the shadow rate except while purchases are capped).
    """
    rows, Q = [], 0.0
    for t, s in shadow.items():
        rate, Q = qe_step(s, Q, k, qe_cap, qt_cap)
        rows.append({"date": t, "rate": rate, "assets_gdp": base[t] + Q, "qe_gdp": Q,
                     "stance": rate - Q / k})
    return pd.DataFrame(rows).set_index("date")


def qe_step(shadow, Q, k, qe_cap=QE_CAP, qt_cap=QT_CAP, stock_cap=None):
    """One quarter of the QE/QT rule.

    Takes: this quarter's shadow rate, last quarter's QE stock Q (% of GDP above base), k, caps
           on purchases and runoff per quarter, optional cap on the QE stock itself.
    Returns: (policy rate, new QE stock).
    """
    target = k * max(0.0, -shadow)
    if stock_cap is not None:
        target = min(target, stock_cap)
    Q = min(target, Q + qe_cap) if target >= Q else max(target, Q - qt_cap)
    return max(0.0, shadow + Q / k), Q


def k_sensitivity(shadow, base, est, ks=(5.0, 7.5, 12.5, 15.0)):
    """How the QE/QT path changes with k.

    Takes: shadow-rate Series, base Series, estimate_k() dict, extra k values to try.
    Returns: DataFrame with one row per k: peak QE stock, average QE 2009-14 and 2020-21
             (% of GDP), largest rate offset (policy rate above the floored shadow rate), and the
             largest stance shortfall while purchases are capped.
    """
    pt, qe, se = est["pass_through"], est["qe_effect"], est["qe_effect_se"]
    cases = [("estimate", est["k"]), ("QE effect +1 se (stronger QE)", pt / -(qe - se)),
             ("QE effect -1 se (weaker QE)", pt / -(qe + se))] + [(f"k = {k}", k) for k in ks]
    rows = []
    for label, k in cases:
        p = qe_path(shadow, k, base)
        rows.append({"case": label, "k": k, "peak_qe_gdp": p["qe_gdp"].max(),
                     "avg_qe_2009_14": p.loc["2009":"2014", "qe_gdp"].mean(),
                     "avg_qe_2020_21": p.loc["2020":"2021", "qe_gdp"].mean(),
                     "max_rate_offset": (p["rate"] - shadow.clip(lower=0)).max(),
                     "max_stance_shortfall": (p["stance"] - shadow).max()})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = pd.read_csv("data/clean/quarterly.csv", index_col=0, parse_dates=True)
    cmp = pd.read_csv("data/output/comparison.csv", index_col=0, parse_dates=True)
    est = estimate_k(df)
    base = base_assets(df)
    shadow = cmp["sho_shadow"].dropna()
    path = qe_path(shadow, est["k"], base)

    out = pd.DataFrame({
        "fedfunds": df["fedfunds"],
        "fed_assets_gdp": df["fed_assets_gdp"],
        "base_assets_gdp": base,
        "sho_shadow": cmp["sho_shadow"],
        "sho_rate": path["rate"],
        "sho_assets_gdp": path["assets_gdp"],
        "sho_qe_gdp": path["qe_gdp"],
        "sho_assets_bn": path["assets_gdp"] * df["gdp_nominal"] / 100,
        "sho_stance": path["stance"],
    })
    out.index.name = "date"
    out.to_csv("data/output/balance_sheet.csv")
    sens = k_sensitivity(shadow, base, est)
    sens.to_csv("data/output/qe_k_sensitivity.csv", index=False)

    print(f"pass-through {est['pass_through']:.3f} (se {est['pass_through_se']:.3f}), "
          f"QE effect {est['qe_effect']:.3f} (se {est['qe_effect_se']:.3f}) -> k = {est['k']:.1f}% of GDP"
          f" per point; base = {base.iloc[0]:.1f}% of GDP, {base.iloc[-1]:.1f}% from {AMPLE_FROM}")
    print(sens.round(2).to_string(index=False))
