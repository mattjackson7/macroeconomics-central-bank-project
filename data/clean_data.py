#Build one aligned quarterly dataset from data/raw/ and save it to data/clean/quarterly.csv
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
    "infl_exp": "MICH",
    "fed_assets": "WALCL",
    "ten_year": "DGS10",
    "dollar": "DTWEXBGS",
    "rstar": "RSTAR_HLW",
}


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
    q[s.index[-1] + step <= quarter_end] = np.nan
    return q


def build():
    """Takes: nothing (reads data/raw/). Returns: the cleaned quarterly DataFrame."""
    raw = {name: read_raw(sid) for name, sid in RAW.items()}
    raw["unrate"] = raw["unrate"].interpolate(limit_area="inside")  # Oct 2025 not published
    df = pd.DataFrame({name: to_quarterly(s) for name, s in raw.items()})

    # r* is published with a lag; carry the latest estimate forward at most two quarters
    df["rstar"] = df["rstar"].ffill(limit=2)
    df["rstar_lw"] = to_quarterly(read_raw("RSTAR_LW"))

    p = df["core_pce"]
    df["infl"] = 100 * (p / p.shift(4) - 1)                # year over year
    df["infl_qoq"] = 100 * ((p / p.shift(1)) ** 4 - 1)     # annualized quarter over quarter
    df["infl_gap"] = df["infl"] - PI_STAR
    df["u_gap"] = df["unrate"] - df["u_star"]
    df["y_gap"] = 100 * (df["gdp_real"] / df["gdp_pot"] - 1)
    df["gdp_growth"] = 100 * ((df["gdp_real"] / df["gdp_real"].shift(1)) ** 4 - 1)
    df["real_rate"] = df["fedfunds"] - df["infl"]          # expected inflation = actual (baseline)
    df["real_rate_gap"] = df["real_rate"] - df["rstar"]
    df["real_rate_mich"] = df["fedfunds"] - df["infl_exp"] # Michigan expectations (robustness only)
    df["fed_assets"] = df["fed_assets"] / 1000             # millions to billions of dollars
    df["zlb"] = df["fedfunds"] < ZLB

    # Keep quarters where the policy rate, inflation and unemployment are all observed
    core = df[["fedfunds", "infl", "unrate"]].notna().all(axis=1)
    df = df.loc[core[core].index.min():core[core].index.max()]
    df.index.name = "date"
    return df


if __name__ == "__main__":
    df = build()
    os.makedirs("data/clean", exist_ok=True)
    df.to_csv("data/clean/quarterly.csv")
    print(f"{len(df)} quarters, {df.index.min().date()} to {df.index.max().date()}")
    print(df.notna().sum().to_string())
