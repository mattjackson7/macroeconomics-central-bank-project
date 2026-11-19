import os
import pandas as pd
from dotenv import load_dotenv
from fredapi import Fred

load_dotenv()

SERIES = {
    "fedfunds": "FEDFUNDS",
    "core_pce": "PCEPILFE",
    "unrate": "UNRATE",
    "nairu": "NROU",
    "gdp_real": "GDPC1",
    "gdp_pot": "GDPPOT",
    "infl_exp": "MICH",
    "fed_assets": "WALCL",
    "ten_year": "DGS10",
    "dollar": "DTWEXBGS",
}

fred = Fred(api_key=os.environ["FRED_API_KEY"])
os.makedirs("data/raw", exist_ok=True)
for name, sid in SERIES.items():
    s = fred.get_series(sid)
    s.to_frame(name).to_csv(f"data/raw/{sid}.csv")
    print(sid, s.index.min().date(), s.index.max().date(), len(s))