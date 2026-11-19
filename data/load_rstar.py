#Download NY Fed natural rate (r*) estimates and save the US series as CSVs in data/raw/
#Needs openpyxl to read the spreadsheets (pip install openpyxl). Only needed to refresh the CSVs.

import os
import pandas as pd

BASE = "https://www.newyorkfed.org/medialibrary/media/research/economists/williams/data/"

os.makedirs("data/raw", exist_ok=True)

# Holston-Laubach-Williams (2023), one-sided: the NY Fed's headline estimate
hlw = pd.read_excel(BASE + "Holston_Laubach_Williams_current_estimates.xlsx",
                    sheet_name="HLW Estimates", header=None, skiprows=6)
hlw = hlw[[0, 10]].dropna()
hlw.columns = ["date", "rstar_hlw"]
hlw.set_index("date").to_csv("data/raw/RSTAR_HLW.csv")

# Laubach-Williams (2003), one-sided and two-sided: alternative for comparison
lw = pd.read_excel(BASE + "Laubach_Williams_current_estimates.xlsx",
                   sheet_name="data", header=None, skiprows=6)
lw = lw[[0, 2, 7]].dropna()
lw.columns = ["date", "rstar_lw", "rstar_lw_2s"]
lw.set_index("date").to_csv("data/raw/RSTAR_LW.csv")

for name, d in [("HLW", hlw), ("LW", lw)]:
    print(name, d["date"].min().date(), d["date"].max().date(), len(d))
