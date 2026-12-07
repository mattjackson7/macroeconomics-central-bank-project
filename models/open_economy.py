#Open-economy VAR: how the dollar and the 10-year yield respond to Fed policy and to safe-haven shocks
#This is the VAR in proposal section 4.3: monthly inflation, unemployment, M2 growth (a diagnostic, not a
#target), financial stress (VIX), the policy rate, the Fed's balance sheet, the 10-year yield and the dollar.
#Sample: 2006-01 (first month of the broad dollar index) to 2019-12 (before COVID), 168 months.
#Identification: recursive (Cholesky), slow-moving variables first and financial prices last:
#    inflation, unemployment, M2 growth, VIX, fed funds, log Fed assets, 10-year yield, log dollar
#so the economy does not react to policy within the month, and the dollar reacts to everything. The VIX
#sits before policy so that the Fed's response to market panics (2008) is not read as a policy shock;
#without it the dollar falls 3.7% on impact after a rate rise.
#Shocks reported:
#  policy:      a fed funds innovation, scaled to a 1-point rise
#  stress:      a VIX innovation, scaled to +10 points: the safe-haven channel (proposal 4.5)
#  assets:      a balance-sheet innovation, scaled to +10% of Fed assets (QE)
#Theory check: the policy shock's own fed funds path is fed through the formulas the Shock lab uses
#(10-year = average expected policy rate; dollar = uncovered interest parity) for comparison.
#Known result: even with the VIX, a recursive VAR on this sample shows the exchange-rate and price
#puzzles after a policy shock (Ramey 2016); the 10-year responds as theory predicts.
#Caveat: from Dec 2008 to Dec 2015 the fed funds rate sat at zero, so in this sample policy moved mostly
#through the balance sheet and the policy-rate shock is estimated mainly from 2006-08 and 2016-19.
#Writes data/output/open_economy_irf.csv (by month: response, lower, upper for each shock and variable)
#and data/output/open_economy_meta.json. Run from the repo root: python models/open_economy.py

import json
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.tsa.api import VAR

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT = Path(__file__).resolve().parents[1] / "data" / "output"
SAMPLE = ("2006-01-01", "2019-12-01")
ORDER = ["infl", "unrate", "m2_growth", "vix", "fedfunds", "log_assets", "ten_year", "log_dollar"]
HORIZON = 60           # months
MAX_LAGS = 6
BAND = 0.68
REPS = 500
SHOCKS = {"policy": ("fedfunds", 1.0), "stress": ("vix", 10.0), "assets": ("log_assets", 10.0)}


def _monthly(fred_id, how="mean"):
    """Takes a FRED id in data/raw/. Returns the series as monthly averages (or last value)."""
    s = pd.read_csv(RAW / f"{fred_id}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    s = pd.to_numeric(s, errors="coerce").dropna()
    return s.resample("MS").mean() if how == "mean" else s.resample("MS").last()


def load():
    """Takes nothing. Returns the monthly VAR dataset (all available months), columns in ORDER.

    infl: core PCE, 12-month %; m2_growth: M2, 12-month %; log_assets and log_dollar are 100*log, so a
    one-unit move is about 1%.
    """
    pce, m2 = _monthly("PCEPILFE"), _monthly("M2SL")
    df = pd.DataFrame({
        "infl": 100 * (pce / pce.shift(12) - 1),
        "unrate": _monthly("UNRATE"),
        "m2_growth": 100 * (m2 / m2.shift(12) - 1),
        "fedfunds": _monthly("FEDFUNDS"),
        "log_assets": 100 * np.log(_monthly("WALCL")),
        "ten_year": _monthly("DGS10"),
        "log_dollar": 100 * np.log(_monthly("DTWEXBGS")),
        "vix": _monthly("VIXCLS"),
    })
    return df[ORDER].dropna()


def fit(df, sample=SAMPLE):
    """Takes the monthly dataset and a sample window. Returns fitted statsmodels VAR results (lags by AIC)."""
    return VAR(df.loc[sample[0]:sample[1]]).fit(maxlags=MAX_LAGS, ic="aic", trend="c")


def responses(res, horizon=HORIZON, band=BAND, reps=REPS, seed=7):
    """Orthogonalized impulse responses with Monte Carlo bands, scaled per SHOCKS.

    Takes: fitted VAR, horizon in months, band coverage, replications, seed.
    Returns: DataFrame by month with columns <shock>__<variable>, plus __lo and __hi bands.
    """
    irf = res.irf(horizon)
    lo, hi = irf.errband_mc(orth=True, repl=reps, signif=1 - band, seed=seed)
    cols = {}
    for name, (var, size) in SHOCKS.items():
        j = ORDER.index(var)
        scale = size / irf.orth_irfs[0, j, j]
        for i, v in enumerate(ORDER):
            cols[f"{name}__{v}"] = irf.orth_irfs[:, i, j] * scale
            cols[f"{name}__{v}__lo"] = lo[:, i, j] * scale
            cols[f"{name}__{v}__hi"] = hi[:, i, j] * scale
    out = pd.DataFrame(cols)
    ff = out["policy__fedfunds"].to_numpy()
    ext = np.concatenate([ff, np.zeros(120)])        # back to neutral after the horizon
    out["policy__ten_year__theory"] = [ext[m:m + 120].mean() for m in range(len(ff))]
    out["policy__log_dollar__theory"] = [ext[m:].sum() / 12 for m in range(len(ff))]
    out.index.name = "month"
    return out


if __name__ == "__main__":
    df = load()
    res = fit(df)
    stable = bool(res.is_stable())
    roots = float(np.abs(res.roots).min())
    print(f"VAR({res.k_ar}) on {res.nobs} months {SAMPLE[0][:7]} to {SAMPLE[1][:7]}; stable: {stable} "
          f"(smallest root modulus {roots:.3f})")
    out = responses(res)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / "open_economy_irf.csv")
    sd = dict(zip(ORDER, np.sqrt(np.diag(res.sigma_u))))
    meta = {"lags": int(res.k_ar), "nobs": int(res.nobs), "sample": list(SAMPLE), "order": ORDER, "stable": stable,
            "min_root_modulus": roots, "band": BAND, "reps": REPS, "shock_sd": {k: float(v) for k, v in sd.items()},
            "scales": {k: {"variable": v, "size": s} for k, (v, s) in SHOCKS.items()}}
    (OUT / "open_economy_meta.json").write_text(json.dumps(meta, indent=2))
    for name in SHOCKS:
        print(f"\n{name}:")
        print(out[[f"{name}__{v}" for v in ("vix", "fedfunds", "ten_year", "log_dollar", "infl", "unrate")]]
              .iloc[[0, 3, 6, 12, 24, 36]].round(2).to_string())
    print(out[["policy__ten_year__theory", "policy__log_dollar__theory"]].iloc[[0, 3, 6, 12, 24]].round(2).to_string())
