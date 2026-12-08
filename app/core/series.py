"""Reads the FRED snapshot in data/raw/ and serves it with its metadata.

The CSVs are written by data/load_fred.py. This module never downloads anything;
it only reads what is on disk, so the dashboard works without an API key.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pandas as pd

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


@dataclass(frozen=True)
class SeriesSpec:
    """Metadata for one FRED series as stored in data/raw/<fred_id>.csv."""

    fred_id: str
    title: str
    units: str
    frequency: str
    source: str  # original publisher; every series is retrieved via FRED


SPECS: dict[str, SeriesSpec] = {s.fred_id: s for s in [
    SeriesSpec("FEDFUNDS", "Effective federal funds rate", "% (monthly avg.)", "Monthly", "Federal Reserve Board"),
    SeriesSpec("PCEPILFE", "Core PCE price index", "Index 2017=100", "Monthly", "BEA"),
    SeriesSpec("UNRATE", "Unemployment rate", "%", "Monthly", "BLS"),
    SeriesSpec("NROU", "Noncyclical rate of unemployment", "%", "Quarterly", "CBO"),
    SeriesSpec("DGS10", "10-year Treasury yield", "%", "Daily", "Federal Reserve Board"),
    SeriesSpec("T10YIE", "10-year breakeven inflation", "%", "Daily", "FRB St. Louis"),
    SeriesSpec("DTWEXBGS", "Broad trade-weighted dollar", "Index Jan 2006=100", "Daily", "Federal Reserve Board"),
    SeriesSpec("VIXCLS", "VIX", "Index", "Daily", "Cboe"),
    SeriesSpec("NFCI", "Chicago Fed National Financial Conditions Index", "Std. dev. from avg.", "Weekly", "FRB Chicago"),
    SeriesSpec("WALCL", "Federal Reserve total assets", "$ millions", "Weekly", "Federal Reserve Board"),
    SeriesSpec("GDPC1", "Real GDP", "Billions of chained 2017 $", "Quarterly", "BEA"),
    SeriesSpec("SWPT", "Central bank liquidity swaps", "$ millions", "Weekly", "Federal Reserve Board"),
    SeriesSpec("M2SL", "M2 money stock", "$ billions", "Monthly", "Federal Reserve Board"),
    SeriesSpec("MICH", "Michigan 1-year inflation expectations", "%", "Monthly", "University of Michigan"),
    # Not yet in data/raw/. Add "DFEDTARL"/"DFEDTARU" to SERIES in data/load_fred.py and the
    # dashboard will show the FOMC target range in place of the effective rate.
    SeriesSpec("DFEDTARL", "Federal funds target range, lower limit", "%", "Daily", "Federal Reserve Board"),
    SeriesSpec("DFEDTARU", "Federal funds target range, upper limit", "%", "Daily", "Federal Reserve Board"),
]}


@dataclass(frozen=True)
class Reading:
    """One observation: the value and the date it refers to, plus where it came from."""

    value: float
    date: pd.Timestamp
    spec: SeriesSpec


def available(fred_id: str) -> bool:
    """Takes a FRED id. Returns True if its CSV is present in data/raw/."""
    return (RAW_DIR / f"{fred_id}.csv").exists()


@lru_cache(maxsize=None)
def load(fred_id: str) -> pd.Series:
    """Takes a FRED id. Returns the series as floats indexed by date, missing values dropped."""
    df = pd.read_csv(RAW_DIR / f"{fred_id}.csv", index_col=0, parse_dates=True)
    s = pd.to_numeric(df.iloc[:, 0], errors="coerce").dropna()
    s.index.name = "date"
    s.name = fred_id
    return s.sort_index()


def observed(fred_id: str) -> pd.Series:
    """Takes a FRED id. Returns only observations up to the latest actual data.

    NROU and GDPPOT include CBO projections for future quarters; those are cut off at the
    latest monthly UNRATE date so a projection is never shown as an observation.
    """
    s = load(fred_id)
    if fred_id in {"NROU", "GDPPOT"}:
        s = s[s.index <= load("UNRATE").index[-1]]
    return s


def latest(fred_id: str) -> Reading:
    """Takes a FRED id. Returns its most recent observed Reading."""
    s = observed(fred_id)
    return Reading(float(s.iloc[-1]), s.index[-1], SPECS[fred_id])


def value_at(fred_id: str, when: pd.Timestamp) -> Reading | None:
    """Takes a FRED id and a date. Returns the last Reading on or before that date, or None."""
    s = observed(fred_id)
    s = s[s.index <= when]
    return Reading(float(s.iloc[-1]), s.index[-1], SPECS[fred_id]) if len(s) else None


# ---- Derived series --------------------------------------------------------------------

CORE_PCE_YOY = SeriesSpec("PCEPILFE", "Core PCE inflation", "% y/y", "Monthly", "BEA")
GDP_GROWTH = SeriesSpec("GDPC1", "Real GDP growth", "% q/q annualized", "Quarterly", "BEA")


@lru_cache(maxsize=None)
def core_pce_yoy() -> pd.Series:
    """Returns core PCE inflation: 12-month % change in PCEPILFE."""
    return (load("PCEPILFE").pct_change(12, fill_method=None) * 100).dropna().rename("core_pce_yoy")


@lru_cache(maxsize=None)
def gdp_growth() -> pd.Series:
    """Returns real GDP growth: quarter-over-quarter change in GDPC1, annualized, in %."""
    g = load("GDPC1")
    return (((g / g.shift(1)) ** 4 - 1) * 100).dropna().rename("gdp_growth")


def latest_of(series: pd.Series, spec: SeriesSpec) -> Reading:
    """Takes a derived series and its spec. Returns its most recent Reading."""
    return Reading(float(series.iloc[-1]), series.index[-1], spec)


def snapshot_date() -> pd.Timestamp:
    """Returns the date of the newest observation across the snapshot (a proxy for when it was pulled)."""
    return max(load(f).index[-1] for f in ("DGS10", "T10YIE", "VIXCLS", "DTWEXBGS"))
