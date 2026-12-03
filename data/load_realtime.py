#Download the full release history (ALFRED) of the series our rules react to, so the replays can show
#each rule the data a central bank would actually have had at the time.
#Writes data/raw/realtime/<FRED id>_releases.csv with columns date, realtime_start, value: one row
#per published value of each observation. data/clean_data.py turns these into real-time series.
#ALFRED coverage: UNRATE from 1960, PCEPILFE from Aug 2000, NROU (CBO) from Feb 2011.

import os
import pandas as pd
from dotenv import load_dotenv
from fredapi import Fred

REALTIME_SERIES = ["PCEPILFE", "UNRATE", "NROU"]

load_dotenv()
fred = Fred(api_key=os.environ["FRED_API_KEY"])
os.makedirs("data/raw/realtime", exist_ok=True)
for sid in REALTIME_SERIES:
    rel = fred.get_series_all_releases(sid)[["date", "realtime_start", "value"]]
    rel.to_csv(f"data/raw/realtime/{sid}_releases.csv", index=False)
    print(sid, len(rel), "published values, first vintage", pd.to_datetime(rel["realtime_start"]).min().date())
