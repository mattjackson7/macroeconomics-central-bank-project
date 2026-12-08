#Download monthly interest expense on federal debt from the Treasury (fiscaldata.treasury.gov, from May 2010)
#Why: FRED's FYOINT is net interest (interest on debt held by the public) up to FY2014 but gross interest
#from FY2015 on, which adds the interest the Treasury pays its own trust funds. "Interest expense on public
#issues" here is the interest on debt held by the public; data/clean_data.py uses it from FY2015.
#Writes data/raw/TREASURY_interest_expense.csv (record_date, expense_catg_desc, expense_group_desc,
#month_expense_amt in dollars). No API key needed.

import os
import pandas as pd
import requests

URL = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/interest_expense"
       "?fields=record_date,expense_catg_desc,expense_group_desc,month_expense_amt&page[size]=10000&sort=record_date")

rows = requests.get(URL, timeout=60).json()["data"]
df = pd.DataFrame(rows)
os.makedirs("data/raw", exist_ok=True)
df.to_csv("data/raw/TREASURY_interest_expense.csv", index=False)
print(len(df), "rows,", df["record_date"].min(), "to", df["record_date"].max())
