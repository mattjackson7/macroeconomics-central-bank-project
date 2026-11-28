#Taylor rule estimation
"""Estimate and apply a smoothed Taylor rule."""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm


def load_taylor_data(data_dir=None):
    """Load FRED inputs and build a quarterly Taylor-rule dataset.

    Takes: data_dir, optional path to the project's data/raw directory.
    Returns: DataFrame with quarterly fed funds rate, core PCE inflation, and
             real GDP output gap, in percentage points.
    """
    if data_dir is None:
        data_dir = Path(__file__).resolve().parents[1] / "data" / "raw"
    data_dir = Path(data_dir)

    def read_series(filename):
        frame = pd.read_csv(data_dir / filename, index_col=0, parse_dates=True)
        return (
            pd.to_numeric(frame.iloc[:, 0], errors="coerce")
            .dropna()
            .sort_index()
        )

    core_pce = read_series("PCEPILFE.csv")
    fedfunds = read_series("FEDFUNDS.csv")
    real_gdp = read_series("GDPC1.csv")
    potential_gdp = read_series("GDPPOT.csv")

    # The 12-month percent change in the core PCE index is annual inflation.
    inflation = core_pce.pct_change(12).mul(100).dropna()

    def quarterly_mean(series):
        quarterly = series.copy()
        quarterly.index = quarterly.index.to_period("Q")
        return quarterly.groupby(level=0).mean()

    inflation_q = quarterly_mean(inflation).rename("inflation")
    fedfunds_q = quarterly_mean(fedfunds).rename("fedfunds")

    real_gdp.index = real_gdp.index.to_period("Q")
    potential_gdp.index = potential_gdp.index.to_period("Q")
    output_gap = (100 * np.log(real_gdp / potential_gdp)).rename("output_gap")

    data = pd.concat([fedfunds_q, inflation_q, output_gap], axis=1).dropna()
    data.index = data.index.to_timestamp(how="end").normalize()

    return data


def estimate_taylor_rule(data, inflation_target=2.0):
    """Estimate a smoothed Taylor rule by OLS.

    Equation:
        i_t = c + rho*i_(t-1) + gamma_pi*(pi_t - pi_target)
             + gamma_y*output_gap_t + error_t

    Takes: DataFrame with fedfunds, inflation, and output_gap columns;
           inflation_target in percent per year.
    Returns: Dictionary with the fitted OLS model, estimation data,
             and estimated coefficients.
    """
    required = {"fedfunds", "inflation", "output_gap"}
    missing = required.difference(data.columns)

    if missing:
        raise ValueError(f"data is missing required columns: {sorted(missing)}")

    frame = data[["fedfunds", "inflation", "output_gap"]].copy().astype(float)
    frame["lagged_rate"] = frame["fedfunds"].shift(1)
    frame["inflation_gap"] = frame["inflation"] - inflation_target
    frame = frame.dropna()

    if len(frame) < 5:
        raise ValueError("At least five usable observations are required.")

    X = sm.add_constant(
        frame[["lagged_rate", "inflation_gap", "output_gap"]]
    )
    model = sm.OLS(frame["fedfunds"], X).fit()

    rho = float(model.params["lagged_rate"])
    denominator = 1.0 - rho

    if abs(denominator) < 1e-8:
        raise ValueError(
            "Estimated rate-smoothing coefficient is too close to 1."
        )

    coefficients = {
        "intercept": float(model.params["const"]),
        "rho": rho,
        "gamma_pi": float(model.params["inflation_gap"]),
        "gamma_y": float(model.params["output_gap"]),
        "steady_rate_at_target": float(model.params["const"] / denominator),
        "phi_pi": float(model.params["inflation_gap"] / denominator),
        "phi_y": float(model.params["output_gap"] / denominator),
    }

    return {
        "model": model,
        "data": frame,
        "coefficients": coefficients,
        "inflation_target": float(inflation_target),
    }


def taylor_rate(
    inflation,
    output_gap,
    previous_rate,
    coefficients,
    inflation_target=2.0,
):
    """Calculate the recommended fed funds rate from the estimated rule.

    Takes: inflation and output gap in percentage points, previous policy rate
           in percent, estimated coefficients, and inflation target.
    Returns: recommended fed funds rate in percent.
    """
    rho = coefficients["rho"]

    return float(
        rho * previous_rate
        + coefficients["steady_rate_at_target"] * (1 - rho)
        + coefficients["gamma_pi"] * (inflation - inflation_target)
        + coefficients["gamma_y"] * output_gap
    )


def export_taylor_results(fit, output_dir=None):
    """Export fitted quarterly results, coefficient tables, and OLS summary.

    Takes: result dictionary returned by estimate_taylor_rule(); optional
           output directory.
    Returns: dictionary mapping result names to the files written.
    """
    if output_dir is None:
        output_dir = Path(__file__).resolve().parents[1] / "data" / "output"

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    model = fit["model"]

    observations = fit["data"].copy()
    observations["fitted_rate"] = model.fittedvalues
    observations["residual"] = model.resid
    quarterly_path = output_dir / "taylor_rule_quarterly_results.csv"
    observations.to_csv(quarterly_path, index_label="date")

    coefficient_table = pd.DataFrame(
        {
            "estimate": model.params,
            "standard_error": model.bse,
            "t_statistic": model.tvalues,
            "p_value": model.pvalues,
        }
    )
    ols_path = output_dir / "taylor_rule_ols_coefficients.csv"
    coefficient_table.to_csv(ols_path, index_label="term")

    long_run_path = output_dir / "taylor_rule_long_run_coefficients.csv"
    pd.Series(fit["coefficients"], name="value").to_csv(
        long_run_path,
        index_label="term",
    )

    summary_path = output_dir / "taylor_rule_regression_summary.txt"
    summary_path.write_text(model.summary().as_text(), encoding="utf-8")

    return {
        "quarterly_results": quarterly_path,
        "ols_coefficients": ols_path,
        "long_run_coefficients": long_run_path,
        "regression_summary": summary_path,
    }


if __name__ == "__main__":
    fit = estimate_taylor_rule(load_taylor_data())
    exported_files = export_taylor_results(fit)

    print("Taylor rule results exported:")
    for name, path in exported_files.items():
        print(f"{name}: {path}")