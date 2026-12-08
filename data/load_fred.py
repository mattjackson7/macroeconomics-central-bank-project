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
    "reserves": "WRESBAL",
    "swap_lines": "SWPT",
    "m2": "M2SL",
    "debt_public": "FYGFDPUN",
    "net_interest": "A091RC1Q027SBEA",
<<<<<<< HEAD
=======
    "interest_outlays": "FYOINT",
    "ppi_commodities": "PPIACO",    # commodity prices, for the VAR (removes the "price puzzle")   # budget net interest, fiscal year (NIPA series above includes non-debt interest)
>>>>>>> 2ae366f5d509a9c8c3c8ca16c58e966f4cbc85c3
    "gdp_nominal": "GDP",
    "breakeven_10y": "T10YIE",
    "vix": "VIXCLS",
    "nfci": "NFCI",

}

fred = Fred(api_key=os.environ["FRED_API_KEY"])
os.makedirs("data/raw", exist_ok=True)
for name, sid in SERIES.items():
    s = fred.get_series(sid)
    s.to_frame(name).to_csv(f"data/raw/{sid}.csv")
    print(sid, s.index.min().date(), s.index.max().date(), len(s))

# ---- ALFRED -----
VINTAGE_SERIES = {
    "core_pce": "PCEPILFE",
    "unrate": "UNRATE",
    "gdp_real": "GDPC1",
}

# Dates for the 3 validation episodes
VINTAGE_DATES = {
    "2008_gfc": "2008-12-16",     # Cut to ZLB (0.00% - 0.25%)
    "2020_covid": "2020-03-15",   # Emergency cut to ZLB + QE restart
    "2022_liftoff": "2022-03-16", # First hike of the inflation tageting cycle
}

for episode, vdate in VINTAGE_DATES.items():
    for name, sid in VINTAGE_SERIES.items():
        df_vint = fred.get_series_as_of_date(sid, vdate)
        
        df_vint = (
            df_vint.sort_values("realtime_start")
            .groupby("date", as_index=True)["value"]
            .last()
            .dropna()
        )
        df_vint.index = pd.to_datetime(df_vint.index)
        
        out_path = f"data/raw/vintages/{sid}_{episode}_{vdate}.csv"
        df_vint.to_frame(name).to_csv(out_path)
        print(f"{episode:12s} | {sid:8s} as of {vdate} | {df_vint.index.min().date()} to {df_vint.index.max().date()} | {len(df_vint)} obs")