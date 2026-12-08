#Build aligned quarterly datasets from data/raw/ and save them to data/clean/
#  quarterly.csv            latest (revised) data, used for estimation
#  vintage_<episode>.csv    real-time data as the Fed saw it on each episode date (data/raw/vintages/)
#Run after load_fred.py and load_rstar.py. All rates and gaps are in percentage points.

import os
import numpy as np
import pandas as pd

PI_STAR = 2.0     # inflation target, core PCE
ZLB = 0.25        # fed funds below this counts as the zero lower bound

RAW = {
    "fedfunds": "FEDFUNDS",
    "core_pce": "PCEPILFE",
    "unrate": "UNRATE",
    "u_star": "NROU",
    "gdp_real": "GDPC1",
    "gdp_pot": "GDPPOT",
    "gdp_nominal": "GDP",
    "infl_exp": "MICH",
    "breakeven_10y": "T10YIE",
    "fed_assets": "WALCL",
    "reserves": "WRESBAL",
    "swap_lines": "SWPT",
    "m2": "M2SL",
    "debt_public": "FYGFDPUN",
    "net_interest": "A091RC1Q027SBEA",
    "interest_outlays": "FYOINT",
    "ten_year": "DGS10",
    "dollar": "DTWEXBGS",
    "vix": "VIXCLS",
    "nfci": "NFCI",
    "ppi_commodities": "PPIACO",
    "rstar": "RSTAR_HLW",
}

# Episode name -> vintage date, matching the files written by load_fred.py
VINTAGES = {
    "2008_gfc": "2008-12-16",
    "2020_covid": "2020-03-15",
    "2022_liftoff": "2022-03-16",
}
VINTAGE_SERIES = {"core_pce": "PCEPILFE", "unrate": "UNRATE", "gdp_real": "GDPC1"}


def read_raw(sid):
    """Takes: a file name in data/raw/ (without .csv). Returns: its first column as a Series."""
    df = pd.read_csv(f"data/raw/{sid}.csv", index_col=0, parse_dates=True)
    return df.iloc[:, 0]


def to_quarterly(s):
    """Quarterly average of a series of any frequency.

    Takes: a Series with a DatetimeIndex. Returns: a Series indexed by quarter start, with
    quarters the series does not fully cover (e.g. the current partial quarter) set to NaN.
    """
    s = s.dropna()
    step = s.index.to_series().diff().median()
    q = s.resample("QS").mean()
    quarter_end = q.index + pd.offsets.QuarterEnd(0)
    q[s.index[-1] + step < quarter_end] = np.nan
    return q


NET_INTEREST_UNTIL_FY = 2014   # FRED FYOINT is net interest through FY2014 and gross interest from FY2015


def net_interest(fyoint):
    """Federal interest on debt held by the public, by fiscal year, in millions of dollars.

    Takes: FRED FYOINT (fiscal-year values dated at the year end). Returns: the same series with every
    fiscal year after NET_INTEREST_UNTIL_FY replaced by the Treasury's interest expense on public issues
    (data/raw/TREASURY_interest_expense.csv, complete fiscal years only), so the whole series measures
    interest on debt held by the public rather than switching to gross interest in FY2015.
    """
    t = pd.read_csv("data/raw/TREASURY_interest_expense.csv", parse_dates=["record_date"])
    t = t[t["expense_catg_desc"] == "INTEREST EXPENSE ON PUBLIC ISSUES"]
    t = t.assign(fy=t["record_date"].dt.year + (t["record_date"].dt.month >= 10),
                 amt=pd.to_numeric(t["month_expense_amt"], errors="coerce"))
    months = t.groupby("fy")["record_date"].nunique()
    public = t.groupby("fy")["amt"].sum()[months == 12] / 1e6
    out = fyoint[fyoint.index.year <= NET_INTEREST_UNTIL_FY].copy()
    later = public[public.index > NET_INTEREST_UNTIL_FY]
    later.index = pd.to_datetime([f"{y}-09-30" for y in later.index])
    return pd.concat([out, later]).sort_index()


def build(episode=None):
    """Takes: None for the latest data, or an episode name from VINTAGES for real-time data.

    Real-time data swaps in the vintage core PCE, unemployment and real GDP, and cuts every
    other series off at the vintage date. The vintage real GDP is in an older base year than
    today's potential GDP, so y_gap is left empty for vintages (growth rates are still valid).
    Returns: the cleaned quarterly DataFrame.
    """
    raw = {name: read_raw(sid) for name, sid in RAW.items()}
    raw["rstar_lw"] = read_raw("RSTAR_LW")
    raw["interest_outlays"] = net_interest(raw["interest_outlays"])
    if episode is not None:
        vdate = pd.Timestamp(VINTAGES[episode])
        raw = {name: s[s.index <= vdate] for name, s in raw.items()}
        for name, sid in VINTAGE_SERIES.items():
            raw[name] = read_raw(f"vintages/{sid}_{episode}_{VINTAGES[episode]}")
    raw["unrate"] = raw["unrate"].interpolate(limit_area="inside")  # Oct 2025 not published
    df = pd.DataFrame({name: to_quarterly(s) for name, s in raw.items()})

    # r* is published with a lag; carry the latest estimate forward at most two quarters
    df["rstar"] = df["rstar"].ffill(limit=2)

    # Budget interest is a fiscal-year total dated at the year end (Sep 30); spread it over the
    # four quarters of that fiscal year
    df["interest_outlays"] = df["interest_outlays"].bfill(limit=3)

    # Millions to billions of dollars
    for col in ["fed_assets", "reserves", "swap_lines", "debt_public", "interest_outlays"]:
        df[col] = df[col] / 1000

    p = df["core_pce"]
    df["infl"] = 100 * (p / p.shift(4) - 1)                # year over year
    df["infl_qoq"] = 100 * ((p / p.shift(1)) ** 4 - 1)     # annualized quarter over quarter
    df["infl_gap"] = df["infl"] - PI_STAR
    c = df["ppi_commodities"]
    df["commodity_infl"] = 100 * (c / c.shift(4) - 1)      # year over year
    df["u_gap"] = df["unrate"] - df["u_star"]
    df["y_gap"] = np.nan if episode else 100 * (df["gdp_real"] / df["gdp_pot"] - 1)
    df["gdp_growth"] = 100 * ((df["gdp_real"] / df["gdp_real"].shift(1)) ** 4 - 1)
    df["real_rate"] = df["fedfunds"] - df["infl"]          # expected inflation = actual (baseline)
    df["real_rate_gap"] = df["real_rate"] - df["rstar"]
    df["real_rate_mich"] = df["fedfunds"] - df["infl_exp"] # Michigan expectations (robustness only)
    df["debt_gdp"] = 100 * df["debt_public"] / df["gdp_nominal"]
    df["interest_gdp"] = 100 * df["interest_outlays"] / df["gdp_nominal"]  # interest on debt held by the public
    df["interest_nipa_gdp"] = 100 * df["net_interest"] / df["gdp_nominal"]  # NIPA, includes non-debt interest
    df["fed_assets_gdp"] = 100 * df["fed_assets"] / df["gdp_nominal"]
    df["zlb"] = df["fedfunds"] < ZLB

    # Keep quarters where the policy rate, inflation and unemployment are all observed
    core = df[["fedfunds", "infl", "unrate"]].notna().all(axis=1)
    df = df.loc[core[core].index.min():core[core].index.max()]
    df.index.name = "date"
    return df


DECISION_LAG = pd.Timedelta(days=45)    # data as published about six weeks after each quarter ends


def _vintage(rel, when):
    """Takes a release history (date, realtime_start, value) and a date.
    Returns: the series as it was published on that date (latest value of each observation), or None."""
    r = rel[rel["realtime_start"] <= when]
    if r.empty:
        return None
    return r.sort_values("realtime_start").groupby("date")["value"].last().dropna()


def build_realtime(revised):
    """Real-time versions of the inputs our rules react to, quarter by quarter.

    Takes: the revised quarterly DataFrame from build(). Returns: DataFrame by quarter with infl_rt,
    unrate_rt, u_star_rt (as published DECISION_LAG after the quarter ended; NaN where ALFRED has no
    vintage that early) and err_x, err_n: real-time minus revised inflation gap and unemployment gap
    (0 where there is no real-time record).
    """
    rel = {}
    for sid in ["PCEPILFE", "UNRATE", "NROU"]:
        r = pd.read_csv(f"data/raw/realtime/{sid}_releases.csv", parse_dates=["date", "realtime_start"])
        r["value"] = pd.to_numeric(r["value"], errors="coerce")
        rel[sid] = r
    rows = []
    for q in revised.index:
        when = q + pd.DateOffset(months=3) + DECISION_LAG
        row = {"date": q}
        p = _vintage(rel["PCEPILFE"], when)
        if p is not None:
            now, ago = p[(p.index >= q) & (p.index < q + pd.DateOffset(months=3))], \
                p[(p.index >= q - pd.DateOffset(years=1)) & (p.index < q - pd.DateOffset(months=9))]
            if len(now) and len(ago) == 3:
                row["infl_rt"] = 100 * (now.mean() / ago.mean() - 1)
        u = _vintage(rel["UNRATE"], when)
        if u is not None:
            m = u[(u.index >= q) & (u.index < q + pd.DateOffset(months=3))]
            if len(m):
                row["unrate_rt"] = m.mean()
        n = _vintage(rel["NROU"], when)
        if n is not None and q in n.index:
            row["u_star_rt"] = n[q]
        rows.append(row)
    rt = pd.DataFrame(rows).set_index("date")
    infl = rt["infl_rt"].fillna(revised["infl"])
    un = rt["unrate_rt"].fillna(revised["unrate"])
    us = rt["u_star_rt"].fillna(revised["u_star"])
    rt["err_x"] = infl - revised["infl"]
    rt["err_n"] = (un - us) - (revised["unrate"] - revised["u_star"])
    return rt


if __name__ == "__main__":
    os.makedirs("data/clean", exist_ok=True)
    df = build()
    df.to_csv("data/clean/quarterly.csv")
    rt = build_realtime(df)
    rt.to_csv("data/clean/realtime.csv")
    print("real-time: inflation from", rt["infl_rt"].first_valid_index().date(), "| unemployment from",
          rt["unrate_rt"].first_valid_index().date(), "| natural rate from", rt["u_star_rt"].first_valid_index().date())
    print(f"latest: {len(df)} quarters, {df.index.min().date()} to {df.index.max().date()}")
    for episode, vdate in VINTAGES.items():
        v = build(episode)
        v.to_csv(f"data/clean/vintage_{episode}.csv")
        print(f"{episode} (as of {vdate}): last full quarter {v.index.max().date()}")
