# Models

| File | What it does | Owner |
| --- | --- | --- |
| `taylor.py` | Estimates the Taylor rule with smoothing; benchmark | [Name] |
| `sho_rule.py` | SHO-based interest rate rule | [Name] |
| `var_model.py` | VAR estimation, forecasts, impulse responses | [Name] |
| `balance_sheet.py` | QE and QT rule | [Name] |
| `debt.py` | Debt-to-GDP and interest cost module | [Name] |
| `scenario.py` | Forward scenarios from today's economy for the dashboard's Shock lab: same economy and rules as `backtest.py`, plus shocks, gradualism, the 10-year yield, the dollar and debt. Checked against `backtest.simulate` in `tests/test_scenario.py` | [Name] |
| `open_economy.py` | Monthly VAR (2006–2019) with the VIX, Fed balance sheet, 10-year yield, dollar and M2: safe-haven and policy-shock responses for the dollar and the 10-year. Writes `data/output/open_economy_irf.csv` | [Name] |

Each model file exposes plain functions with documented inputs and outputs, so the dashboard can call them without knowing the internals.