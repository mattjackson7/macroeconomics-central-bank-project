# Data

This folder contains the project's downloaded macroeconomic series, cleaned quarterly datasets, and model output files. Raw downloads are stored in `data/raw/`; prepared datasets are in `data/clean/`; generated model results are in `data/output/`.

## Raw series

Unless noted, series are downloaded from the Federal Reserve Bank of St. Louis FRED database by `load_fred.py`. The CSV filename is the series ID. Frequencies below are the source frequencies; `clean_data.py` converts series to quarterly observations for analysis.

| File / series ID | Description | Source frequency | Use / notes |
| --- | --- | --- | --- |
| `FEDFUNDS` | Effective federal funds rate | Monthly | Policy rate; percent per year |
| `PCEPILFE` | PCE price index excluding food and energy | Monthly | Core PCE; used to calculate year-over-year and annualized quarterly inflation |
| `UNRATE` | Civilian unemployment rate | Monthly | Percent of the labor force unemployed |
| `NROU` | Natural rate of unemployment (long-run estimate) | Quarterly | CBO estimate; used to form the unemployment gap |
| `GDPC1` | Real gross domestic product | Quarterly | Billions of chained dollars |
| `GDPPOT` | Real potential gross domestic product | Quarterly | CBO estimate; used to calculate the output gap |
| `GDP` | Gross domestic product, current dollars | Quarterly | Nominal GDP; denominator for debt, interest, and Fed-asset ratios |
| `MICH` | University of Michigan median expected price change over the next 12 months | Monthly | Consumer inflation expectations |
| `WALCL` | Federal Reserve total assets | Weekly | Fed balance sheet; source values are in millions of dollars |
| `WRESBAL` | Reserve balances with Federal Reserve Banks | Weekly | Source values are in millions of dollars |
| `SWPT` | Central bank liquidity swaps | Weekly | Source values are in millions of dollars |
| `DGS10` | Market yield on U.S. Treasury securities at 10-year constant maturity | Daily | Percent per year |
| `DTWEXBGS` | Nominal broad U.S. dollar index | Daily | Trade-weighted dollar index |
| `FYGFDPUN` | Federal debt held by the public | Quarterly | Source values are converted from millions to billions in the cleaned data |
| `A091RC1Q027SBEA` | Federal government net interest payments | Quarterly | Used to calculate net interest as a share of GDP |
| `T10YIE` | 10-year breakeven inflation rate | Daily | Market-based inflation compensation measure |
| `VIXCLS` | CBOE Volatility Index (VIX) | Daily | Financial market volatility measure |
| `NFCI` | Chicago Fed National Financial Conditions Index | Weekly | Financial conditions measure |
| `RSTAR_HLW` | Holston-Laubach-Williams natural rate of interest estimate | Quarterly | Downloaded from the Federal Reserve Bank of New York; one-sided/current estimate |
| `RSTAR_LW` | Laubach-Williams natural rate of interest estimates | Quarterly | Downloaded from the Federal Reserve Bank of New York; includes one-sided and two-sided estimates |

`load_fred.py` downloads the FRED series and selected ALFRED historical vintages. `load_rstar.py` downloads the New York Fed r-star estimates. The scripts require the packages listed in `requirements.txt`; the FRED loader reads `FRED_API_KEY` from the environment. Never commit API keys.

## Historical vintage data

The `data/raw/vintages/` folder contains three ALFRED as-of-date snapshots for each of `PCEPILFE` (core PCE), `UNRATE` (unemployment), and `GDPC1` (real GDP):

| Episode | Vintage date | Files |
| --- | --- | --- |
| 2008 financial crisis | 2008-12-16 | `*_2008_gfc_2008-12-16.csv` |
| COVID-19 shock | 2020-03-15 | `*_2020_covid_2020-03-15.csv` |
| 2022 inflation / liftoff | 2022-03-16 | `*_2022_liftoff_2022-03-16.csv` |

These snapshots preserve the observations available as of each episode date for the listed series. `clean_data.py` substitutes these vintage series and truncates other inputs at the episode date when building the corresponding real-time dataset. The vintage output leaves the GDP output gap empty because the vintage GDP series does not use the same base as today's potential GDP series.

## Cleaned quarterly datasets

Run `python data/clean_data.py` from the repository root after refreshing the raw series and r-star estimates.

| File | Contents |
| --- | --- |
| `data/clean/quarterly.csv` | Aligned quarterly dataset built from the latest/revised series |
| `data/clean/vintage_2008_gfc.csv` | Quarterly inputs available as of 2008-12-16 |
| `data/clean/vintage_2020_covid.csv` | Quarterly inputs available as of 2020-03-15 |
| `data/clean/vintage_2022_liftoff.csv` | Quarterly inputs available as of 2022-03-16 |

The cleaner averages higher-frequency series by quarter and excludes incomplete current quarters. It constructs these measures (rates and gaps are in percentage points):

- `infl`: year-over-year core PCE inflation; `infl_qoq`: annualized quarter-over-quarter core PCE inflation; `infl_gap`: `infl - 2.0`.
- `u_gap`: unemployment rate minus the CBO natural rate of unemployment.
- `y_gap`: real GDP relative to potential GDP, `100 * (real GDP / potential GDP - 1)`; unavailable for vintage datasets.
- `gdp_growth`: annualized quarter-over-quarter real GDP growth.
- `real_rate`: fed funds rate minus realized inflation; `real_rate_gap`: real rate minus HLW r-star.
- `real_rate_mich`: fed funds rate minus Michigan inflation expectations.
- `debt_gdp`, `interest_gdp`, and `fed_assets_gdp`: public debt, net interest payments, and Fed assets as a percent of nominal GDP.
- `zlb`: indicator that the fed funds rate is below 0.25 percent.

For weekly, monthly, and daily series, quarterly values are arithmetic means of the observed values in that quarter. The unemployment series is interpolated to fill internal missing observations before quarterly averaging. Fed assets, reserves, swap lines, and public debt are converted from millions to billions of dollars in the cleaned dataset.

## Generated model outputs

Model scripts write generated results to `data/output/`.

| File | Description |
| --- | --- |
| `taylor_rule_quarterly_results.csv` | Taylor-rule regression inputs, fitted fed funds rate, and residual by quarter |
| `taylor_rule_ols_coefficients.csv` | OLS coefficient estimates, standard errors, t statistics, and p values |
| `taylor_rule_long_run_coefficients.csv` | Long-run Taylor-rule coefficient calculations |
| `taylor_rule_regression_summary.txt` | Full statsmodels OLS summary |
| `comparison.csv` | Revised-data comparison of actual rates and model policy rules |
| `comparison_vintage_2008_gfc.csv` | Rule comparison using 2008 real-time vintage inputs |
| `comparison_vintage_2020_covid.csv` | Rule comparison using 2020 real-time vintage inputs |
| `comparison_vintage_2022_liftoff.csv` | Rule comparison using 2022 real-time vintage inputs |
| `balance_sheet.csv` | Balance-sheet policy-rule results |
| `sho_params.json` | Estimated SHO rule parameters |
| `zlb_grid.csv` | Zero-lower-bound results over the tested parameter grid |
| `zlb_min_r.csv` | Parameters minimizing modeled ZLB risk for each unemployment weight |
| `open_economy_irf.csv` | Open-economy VAR responses by month (policy, stress and balance-sheet shocks) with 68% bands, and the theory check for the 10-year and the dollar (`models/open_economy.py`) |
| `open_economy_meta.json` | Lags, sample, ordering and stability of the open-economy VAR |

Generated files can be recreated by running the relevant model script from the repository root (for example, `python models/taylor.py` or `python models/compare.py`).
