# Data

Data loading and cleaning code lives here.

## Series (draft list)

| Variable | Source | Series ID | Frequency | Notes |
| --- | --- | --- | --- | --- |
| Policy rate | FRED | [FEDFUNDS] | Monthly | Effective federal funds rate |
| Inflation | FRED | [PCEPILFE] | Monthly | Core PCE, year over year |
| Unemployment | FRED | [UNRATE] | Monthly | |
| 10-year yield | FRED | [DGS10] | Daily | |
| Dollar index | FRED | [confirm series] | Daily | Trade-weighted |
| Fed balance sheet | FRED | [WALCL] | Weekly | Total assets |
| Federal debt | FRED / Treasury | [confirm series] | Quarterly | Use debt held by the public for interest analysis |
| Natural rate of unemployment | FRED / CBO | [confirm series] | Quarterly | |

Series IDs in brackets are from memory and must be checked on FRED before use.

## Rules

- Raw downloads go in `data/raw/` and are never edited by hand.
- Cleaned data go in `data/clean/`.
- Record the download date and any transformation for every series.
- The FRED key is read from the environment variable `FRED_API_KEY`. Never write it in code.