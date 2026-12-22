"""Global and Antarctic sea ice (NSIDC Sea Ice Index) and MASIE (NSIDC/NIC), for charts.html.

Writes (run from inside charts/):
  more/Global extent.png      Arctic + Antarctic, every year since 1979
  more/Antarctic extent.png   Antarctic, every year since 1979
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

OUT = Path("more")
INK, BG, GRID, RED = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600"
NSIDC = "https://noaadata.apps.nsidc.org/NOAA/G02135/{h}/daily/data/{H}_seaice_extent_daily_v4.0.csv"
BREMEN = "https://data.seaice.uni-bremen.de/amsr2/today/{q}_Arctic_combined_19781025-now.txt"
MASIE = "https://noaadata.apps.nsidc.org/NOAA/G02186/masie_4km_allyears_extent_sqkm.csv"
DECADES = {"1980s": (1980, 1989, "#b0c1ce"), "1990s": (1990, 1999, "#8fa6b8"), "2000s": (2000, 2009, "#6f8ba0"),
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
    """Every year on one January-December axis, decade averages, last 10 years, this year in red."""
    given = s
    s = s[s.index.year >= 1979]  # the first whole year; 1978 has only its last weeks
    s = s.resample("D").mean().interpolate(limit=3)
    df = pd.DataFrame({"v": s.values}, index=s.index)
    df["year"] = df.index.year
    df["x"] = pd.to_datetime({"year": [2000] * len(df), "month": df.index.month, "day": df.index.day}).values
    last = s.index.max(); this = last.year
    fig, ax = plt.subplots(figsize=(12, 7.5))
    ax.set_facecolor(BG); ax.grid(True, ls="--", color=GRID, alpha=.6)
    # the shadow: lowest and highest value of every earlier year, day by day
    band = df[df.year < this].groupby("x")["v"].agg(["min", "max"]).sort_index()
    # the oldest satellite only measured every other day: widen over a week so the edge is smooth
    band["min"] = band["min"].rolling(7, center=True, min_periods=1).min()
    band["max"] = band["max"].rolling(7, center=True, min_periods=1).max()
    ax.fill_between(band.index, band["min"], band["max"], color="#c7e3ef", lw=0, zorder=0, label=f"Range {int(df.year.min())}-{this - 1}")
    for nm, (a, b, c) in DECADES.items():
        d = df[(df.year >= a) & (df.year <= b)]
        if d.year.nunique() >= 5:
            m = d.groupby("x")["v"].mean().rolling(5, center=True, min_periods=1).mean()
            ax.plot(m.index, m.values, color=c, lw=2.2, label=f"{nm} average")
    pal = ["#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf", "#9467bd", "#2ca02c", "#ff7f0e", "#d4a017", "#1f77b4"]
    for i, y in enumerate(range(this - 10, this)):
        d = df[df.year == y].sort_values("x")
        ax.plot(d.x, d.v, color=pal[i], lw=2 if y == this - 1 else 1.1, label=str(y))
    d = df[df.year == this].sort_values("x")
    ax.plot(d.x, d.v, color=RED, lw=3.2, label=str(this), zorder=10)
    today = d.v.iloc[-1]
    same = df[(df.x == d.x.iloc[-1])].groupby("year")["v"].mean()
    rank = int((same < today).sum()) + 1
    ax.set_xlim(dt.datetime(2000, 1, 1), dt.datetime(2000, 12, 31))
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel("Million km²", color=INK)
    rank_txt = "lowest" if rank == 1 else f"{rank}{'nd' if rank == 2 else 'rd' if rank == 3 else 'th'} lowest"
    ax.set_title(f"{title} | {last:%d %b %Y}: {today:.2f} million km² ({rank_txt} of {len(same)} years)",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.2), ncol=8, fontsize=9, frameon=False)
    ax.annotate(credit, xy=(1, 0), xycoords="axes fraction", xytext=(0, -98), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=INK)
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    if status_key.startswith(("masie", "bremen")):            # for the downloads; the NSIDC series are in records/
        given.dropna().mul(1e6).round().astype(int).rename("km2").rename_axis("date").to_csv(OUT / f"{status_key}.csv", date_format="%Y-%m-%d")
    status[status_key] = {"date": f"{last:%Y-%m-%d}", "value": round(float(today), 3), "rank_low": rank, "years": int(len(same))}


def main():
    OUT.mkdir(exist_ok=True)
    status = {}
    try:
        n, s = nsidc("north"), nsidc("south")
        year_chart(s, "Antarctic sea ice extent", "Data: NSIDC Sea Ice Index v4 (Southern Hemisphere) · Chart: ASIF Charts",
                   "Antarctic extent.png", "antarctic", status)
        both = pd.concat([n.resample("D").mean().interpolate(limit=3), s.resample("D").mean().interpolate(limit=3)], axis=1).dropna().sum(axis=1)
        year_chart(both, "Global sea ice extent (Arctic + Antarctic)", "Data: NSIDC Sea Ice Index v4, both hemispheres added up · Chart: ASIF Charts",
                   "Global extent.png", "global", status)
    except Exception as e:
        print(f"[more_ice] NSIDC failed, keeping the previous charts: {e}")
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
