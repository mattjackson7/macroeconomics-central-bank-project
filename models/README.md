# Models

| File | What it does | Owner |
| --- | --- | --- |
| `taylor.py` | Estimates the Taylor rule with smoothing; benchmark | [Name] |
| `sho_rule.py` | SHO-based interest rate rule | [Name] |
| `var_model.py` | VAR estimation, forecasts, impulse responses | [Name] |
| `balance_sheet.py` | QE and QT rule | [Name] |
| `debt.py` | Debt-to-GDP and interest cost module | [Name] |

Each model file exposes plain functions with documented inputs and outputs, so the dashboard can call them without knowing the internals.