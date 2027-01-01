"""Whole-year chart (1 Jan - 31 Dec) for every daily extent and area series.

Reads the history files that Freegrass's season scripts save in charts/
(NSIDC_Extent.csv, OSI_SAF_Area.csv, ...) and writes "<name> 5.png" next to
the season charts. Run from inside charts/, after the season scripts.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import pandas as pd

import season_lines

SERIES = [  # data file, chart file, label, credit
    ("NSIDC_Extent", "NSIDC Extent", "NSIDC Arctic sea ice extent", "Data: NSIDC Sea Ice Index v4"),
    ("NSIDC_Area", "NSIDC Area", "NSIDC Arctic sea ice area", "Data: NSIDC Sea Ice Index v4 (5-day trailing average)"),
    ("OSI_SAF_Extent", "OSI SAF Extent", "OSI SAF Arctic sea ice extent", "Data: EUMETSAT OSI SAF Sea Ice Index v3"),
    ("OSI_SAF_Area", "OSI SAF Area", "OSI SAF Arctic sea ice area", "Data: EUMETSAT OSI SAF Sea Ice Index v3"),
    ("JAXA_Extent", "JAXA Extent", "JAXA Arctic sea ice extent", "Data: JAXA / ADS-NIPR VISHOP"),
]


def chart(data_name, out_name, label, credit):
    src = Path(f"{data_name}.csv")
    if not src.exists():
        print(f"[yearly] {src} missing, skipped")
        return
    df = pd.read_csv(src); df["date"] = pd.to_datetime(df["date"], errors="coerce"); df = df.dropna()
    s = df.set_index("date")[df.columns[1]] / 1e6; last = s[s > 0].index.max()
    season_lines.whole_year(s, f"{label}, whole year | As at {last.day} {last:%b %Y}", f"{credit} · Chart: ASIF Charts", f"{out_name} 5.png")


for s in SERIES:
    try:
        chart(*s)
    except Exception as e:  # never break the run
        print(f"[yearly] {s[1]} failed, keeping the previous chart: {e}")
