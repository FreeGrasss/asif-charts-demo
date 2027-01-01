"""Global and Antarctic sea ice (NSIDC Sea Ice Index) and MASIE (NSIDC/NIC), for charts.html.

Writes (run from inside charts/):
  more/MASIE extent.png       MASIE Northern Hemisphere extent (4 km), every year since 2006
  more/Bremen extent.png, more/Bremen area.png   University of Bremen's own series (ASI algorithm, 6.25 km since 2012)
  more/more_ice_status.json   for the highlights
"""
import datetime as dt
import io
import json
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import season_lines

OUT = Path("more")
INK, BG, GRID, RED = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600"
NSIDC = "https://noaadata.apps.nsidc.org/NOAA/G02135/{h}/daily/data/{H}_seaice_extent_daily_v4.0.csv"
BREMEN = "https://data.seaice.uni-bremen.de/amsr2/today/{q}_Arctic_combined_19781025-now.txt"
MASIE = "https://noaadata.apps.nsidc.org/NOAA/G02186/masie_4km_allyears_extent_sqkm.csv"
DECADES = {"1980s": (1980, 1989, "#b4d2e7"), "1990s": (1990, 1999, "#7fb2d6"), "2000s": (2000, 2009, "#468fc0"),
           "2010s": (2010, 2019, "#3f5e78")}


def fetch(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            print(f"[more_ice] {url}: {e}")
            time.sleep(10 * (i + 1))
    raise RuntimeError(f"could not download {url}")


def nsidc(h):
    txt = fetch(NSIDC.format(h=h, H=h[0].upper()))
    rows = []
    for l in txt.splitlines()[2:]:
        p = [x.strip() for x in l.split(",")]
        try:
            rows.append((dt.date(int(p[0]), int(p[1]), int(p[2])), float(p[3])))
        except (ValueError, IndexError):
            continue
    s = pd.Series(dict(rows)).sort_index()
    s.index = pd.to_datetime(s.index)
    return s[s > 0]


def year_chart(s, title, credit, name, status_key, status):
    """Every year on one January-December axis, drawn in season_lines.py."""
    given = s
    s = s[s.index.year >= 1979].resample("D").mean().interpolate(limit=3).dropna()  # from the first whole year; 1978 has only its last weeks
    last = s.index.max(); today = s.iloc[-1]; same = s[(s.index.month == last.month) & (s.index.day == last.day)]; rank = int((same < today).sum()) + 1
    rank_txt = "lowest" if rank == 1 else f"{rank}{'nd' if rank == 2 else 'rd' if rank == 3 else 'th'} lowest"
    season_lines.whole_year(s, f"{title} | {last.day} {last:%b %Y}: {today:.2f} million km² ({rank_txt} of {len(same)} years)", credit, OUT / name)
    if status_key.startswith(("masie", "bremen")):            # for the downloads; the NSIDC series are in records/
        given.dropna().mul(1e6).round().astype(int).rename("km2").rename_axis("date").to_csv(OUT / f"{status_key}.csv", date_format="%Y-%m-%d")
    status[status_key] = {"date": f"{last:%Y-%m-%d}", "value": round(float(today), 3), "rank_low": rank, "years": int(len(same))}


def masie_seas(lines):
    """MASIE's own numbers per sea, in the form of the files of regional.py, for masks_more.py (it counts the Gulf of St. Lawrence with Baffin Bay; the Baltic, the Yellow Sea and Cook Inlet are left out)"""
    seas = ["beaufort_sea", "chukchi_sea", "east_siberian_sea", "laptev_sea", "kara_sea", "barents_sea", "greenland_sea", "baffin_bay", "canadian_archipelago", "hudson_bay", "central_arctic", "bering_sea", None, "sea_of_okhotsk"]
    out = ["date," + ",".join(f"{n}_extent_km2" for n in seas if n)]
    for l in lines:
        p = [x.strip() for x in l.split(",")]
        try: out.append(f"{dt.datetime.strptime(p[0], '%Y%j'):%Y-%m-%d}," + ",".join(str(round(float(v))) for n, v in zip(seas, p[2:16]) if n))
        except (ValueError, IndexError): continue
    if len(out) > 5000: Path("regional").mkdir(exist_ok=True); Path("regional/regional_seas_masie.csv").write_text("\n".join(out) + "\n")


def main():
    OUT.mkdir(exist_ok=True)
    old = OUT / "more_ice_status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    try:
        txt = fetch(MASIE)
        lines = [l for l in txt.splitlines() if l[:1].isdigit() or l.strip()[:1].isdigit()]
        rows = []
        for l in lines:
            p = [x.strip() for x in l.split(",")]
            try:
                d = dt.datetime.strptime(p[0], "%Y%j")
                rows.append((d, float(p[1]) / 1e6))
            except (ValueError, IndexError):
                continue
        m = pd.Series(dict(rows)).sort_index()
        masie_seas(lines)
        year_chart(m, "MASIE Arctic sea ice extent (4 km)", "Data: NSIDC/NIC MASIE-NH, Multisensor Analyzed Sea Ice Extent · Chart: ASIF Charts",
                   "MASIE extent.png", "masie", status)
    except Exception as e:
        print(f"[more_ice] MASIE failed, keeping the previous chart: {e}")
    for q in ("extent", "area"):
        try:
            rows = []
            for l in fetch(BREMEN.format(q=q)).splitlines():
                p = l.split()
                if len(p) >= 4 and p[0].isdigit():
                    try:
                        if float(p[3]) > 0:
                            rows.append((dt.datetime(int(p[0]), int(p[1]), int(p[2])), float(p[3]) / 1e6))
                    except ValueError:
                        continue
            b = pd.Series(dict(rows)).sort_index()
            # a day on which part of the satellite picture is missing: millions of km² below the days around it
            off = (b - b.rolling(5, center=True, min_periods=3).median()).abs() > 1
            if off.any():
                print(f"[more_ice] Bremen {q}: left out {[str(d.date()) for d in b.index[off]][-10:]}")
            b = b[~off]
            year_chart(b, f"University of Bremen Arctic sea ice {q}", "Data: University of Bremen (ASI algorithm; AMSR2/AMSR3 at 6.25 km since 2012, older sensors before) · Chart: ASIF Charts",
                       f"Bremen {q}.png", f"bremen_{q}", status)
        except Exception as e:
            print(f"[more_ice] Bremen {q} failed, keeping the previous chart: {e}")
    (OUT / "more_ice_status.json").write_text(json.dumps(status, indent=1))
    print(f"[more_ice] {status}")


if __name__ == "__main__":
    main()
