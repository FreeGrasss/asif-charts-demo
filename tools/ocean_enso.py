"""North Atlantic sea surface temperature and El Niño / La Niña, for climate.html.

Asked for in the ASIG thread. Writes (run from inside charts/):
  climate/North Atlantic SST.png       daily SST, every year since 1982 (Climate Reanalyzer, NOAA OISST v2.1)
  climate/North Atlantic SST anom.png  daily anomaly vs 1991-2020, last 3 years + this year's rank
  climate/ENSO.png                     El Niño / La Niña: the Oceanic Niño Index since 1950 + weekly Niño 3.4
  climate/ocean_enso_status.json       for the highlights
"""
import datetime as dt
import io
import json
import re
import time
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path("climate")
INK, BG, GRID, RED, BLUE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0"
CR_NAMES = ["natlan1", "natlan", "natl1", "natl", "n_atl", "atl_n"]
CR = "https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_{}_sst_day.json"
HEAT = "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ocean/index/heat_content_index.txt"
SOI = "https://www.cpc.ncep.noaa.gov/data/indices/soi"
MEI = "https://psl.noaa.gov/enso/mei/data/meiv2.data"
ONI = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
RONI = "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt"      # the relative index: NOAA's official one since 1 February 2026
TRADE = "https://www.cpc.ncep.noaa.gov/data/indices/{}850"               # wpac, cpac, epac: wind at 850 hPa along the equator, monthly
OLR = "https://www.cpc.ncep.noaa.gov/data/indices/olr"
WEEKLY = "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for"
BASE = dt.date(2000, 1, 1)


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def fetch(url):
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ASIF-Charts (forum.arctic-sea-ice.net companion site)"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception as e:
            print(f"[ocean_enso] {url}: {e}")
            time.sleep(10 * (i + 1))
    raise RuntimeError(f"could not download {url}")


def style(ax):
    ax.set_facecolor(BG)
    ax.grid(True, ls="--", color=GRID, alpha=.6)
    for s in ax.spines.values():
        s.set_color(GRID)


def credit(ax, text, y=-40):
    ax.annotate(text, xy=(1, 0), xycoords="axes fraction", xytext=(0, y), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=INK)


# ---------- North Atlantic ----------
def north_atlantic(status):
    data = None
    for n in CR_NAMES:
        try:
            data = json.loads(fetch(CR.format(n)))
            print(f"[ocean_enso] North Atlantic file: {n}")
            break
        except Exception:
            continue
    if data is None:
        raise RuntimeError("no North Atlantic file found at Climate Reanalyzer")
    series = {x["name"]: np.array([np.nan if v is None else v for v in x["data"]], dtype=float) for x in data}
    years = sorted(int(k) for k in series if k.isdigit())
    cur = years[-1]
    if "Preliminary" in series:                                          # the newest two weeks are published apart, as preliminary values (as in snow_ocean.py; until 28 December 2026 they were left out here)
        c, p = series[str(cur)], series["Preliminary"]; n = min(len(c), len(p)); c[:n] = np.where(np.isnan(c[:n]), p[:n], c[:n])
    x = [BASE + dt.timedelta(days=i) for i in range(366)]
    arr = {y: series[str(y)][:366] for y in years}
    # this file, nino34_weekly.csv and oni.csv are for the charts with a choice of period (timechart.js)
    pd.DataFrame({str(y): pd.Series(arr[y]) for y in years}).reindex(range(366)).set_axis(range(1, 367)).to_csv(OUT / "north_atlantic_sst.csv", index_label="day")
    clim = np.nanmean([arr[y] for y in years if 1991 <= y <= 2020], axis=0)
    last_i = int(np.where(~np.isnan(arr[cur]))[0].max())
    last_day = dt.date(cur, 1, 1) + dt.timedelta(days=last_i)
    today = arr[cur][last_i]
    same = {y: arr[y][last_i] for y in years if not np.isnan(arr[y][last_i])}
    rank = sorted(same.values(), reverse=True).index(today) + 1

    fig, ax = plt.subplots(figsize=(12, 6.8))
    style(ax)
    past = np.array([arr[y] for y in years if y < cur])
    ax.fill_between(x, np.nanmin(past, axis=0), np.nanmax(past, axis=0), color="#c7e3ef", lw=0, label=f"Range {years[0]}-{cur - 1}")
    ax.plot(x, clim, color="#2f7ca3", lw=2.2, label="1991-2020 average")
    for y, c in zip((cur - 3, cur - 2, cur - 1), ("#7a5c99", "#4c7a9e", "#d98c1f")):
        ax.plot(x, arr[y], color=c, lw=1.3, ls=":", label=str(y))
    ax.plot(x, arr[cur], color=RED, lw=3, label=str(cur))
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(x[0], x[-1])
    ax.set_ylabel("Sea surface temperature (°C)", color=INK)
    ax.set_title(f"North Atlantic sea surface temperature (0-60°N, 0-80°W) | {last_day:%d %b %Y}: {today:.2f} °C "
                 f"({'warmest' if rank == 1 else ordinal(rank) + ' warmest'} of {len(same)} years)",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper left", fontsize=9, frameon=False, ncol=2)
    credit(ax, "Data: NOAA OISST v2.1 via Climate Reanalyzer, University of Maine · Chart: ASIF Charts")
    fig.savefig(OUT / "North Atlantic SST.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # anomaly: last 3 years as a running line, coloured by sign
    rows = []
    for y in years:
        for i, v in enumerate(arr[y]):
            if not np.isnan(v) and i < 365:
                rows.append((dt.date(y, 1, 1) + dt.timedelta(days=i), v - clim[i]))
    an = pd.Series(dict(rows)).sort_index()
    an.index = pd.to_datetime(an.index)
    recent = an[an.index >= an.index.max() - pd.Timedelta(days=3 * 365)]
    fig, ax = plt.subplots(figsize=(12, 6))
    style(ax)
    ax.fill_between(recent.index, recent.values, 0, where=recent.values >= 0, color=RED, alpha=.85, lw=0)
    ax.fill_between(recent.index, recent.values, 0, where=recent.values < 0, color=BLUE, alpha=.85, lw=0)
    ax.axhline(0, color=INK, lw=.8)
    ax.set_ylabel("°C above / below the 1991-2020 average", color=INK)
    ax.set_title(f"North Atlantic sea surface temperature compared with normal | {last_day:%d %b %Y}: {an.iloc[-1]:+.2f} °C",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    credit(ax, "Data: NOAA OISST v2.1 via Climate Reanalyzer, University of Maine · Anomaly vs 1991-2020 by ASIF Charts", -48)
    fig.savefig(OUT / "North Atlantic SST anom.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    status["north_atlantic"] = {"date": f"{last_day}", "sst": round(float(today), 2),
                                "anomaly": round(float(an.iloc[-1]), 2), "rank_warm": rank, "years": len(same)}


# ---------- ENSO ----------
def enso(status):
    txt = fetch(ONI).decode()
    rows = [l.split() for l in txt.splitlines()[1:] if l.strip()]
    seasons = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]
    oni = pd.Series({pd.Timestamp(int(r[1]), seasons.index(r[0]) + 1, 15): float(r[3]) for r in rows if r[0] in seasons})
    wk = []
    for l in fetch(WEEKLY).decode().splitlines():
        # e.g. 03JAN1990, then pairs SST/anomaly for 4 regions. A minus sticks to the number before it ("26.5-0.3"): no split on spaces
        m, v = re.match(r"\s*(\d\d[A-Z]{3}\d{4})\s", l), re.findall(r"-?\d+\.\d+", l)
        if m and len(v) == 8:
            try:
                wk.append((pd.to_datetime(m.group(1), format="%d%b%Y"), float(v[5])))   # Niño 3.4 anomaly
            except ValueError:
                pass
    weekly = pd.Series(dict(wk)).sort_index()
    oni.rename("oni").rename_axis("date").to_csv(OUT / "oni.csv")
    weekly.rename("nino34").rename_axis("date").to_csv(OUT / "nino34_weekly.csv")

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 9), height_ratios=[1.3, 1])
    for ax in (a1, a2):
        style(ax)
    a1.bar(oni.index, oni.values, width=31, color=np.where(oni.values >= 0.5, RED, np.where(oni.values <= -0.5, BLUE, "#9fb3c2")))
    for v in (0.5, -0.5):
        a1.axhline(v, color=INK, lw=.6, ls="--")
    a1.set_ylabel("Oceanic Niño Index (°C)", color=INK)
    last = oni.index[-1]
    phase = strength(oni.iloc[-1])
    a1.set_title(f"El Niño and La Niña since 1950 | latest 3-month value: {oni.iloc[-1]:+.1f} °C ({phase})",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    a1.text(0.01, 0.95, "Red: El Niño (+0.5 °C or more). Blue: La Niña (-0.5 °C or less).", transform=a1.transAxes,
            fontsize=9, color=INK, va="top")
    w = weekly[weekly.index >= weekly.index.max() - pd.Timedelta(days=3 * 365)]
    a2.fill_between(w.index, w.values, 0, where=w.values >= 0, color=RED, alpha=.85, lw=0)
    a2.fill_between(w.index, w.values, 0, where=w.values < 0, color=BLUE, alpha=.85, lw=0)
    for v in (0.5, -0.5):
        a2.axhline(v, color=INK, lw=.6, ls="--")
    a2.set_ylabel("Niño 3.4 weekly anomaly (°C)", color=INK)
    a2.set_title(f"Niño 3.4, weekly, last 3 years | week of {w.index[-1]:%d %b %Y}: {w.iloc[-1]:+.1f} °C",
                 fontsize=11, fontweight="bold", color=INK, pad=8)
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    credit(a2, "Data: NOAA Climate Prediction Center (Oceanic Niño Index, ERSSTv5; weekly Niño 3.4, OISST) · Chart: ASIF Charts")
    fig.tight_layout()
    fig.savefig(OUT / "ENSO.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    status["enso"] = {"oni": float(oni.iloc[-1]), "oni_season": f"{last:%Y-%m}", "phase": phase,
                      "nino34_week": f"{w.index[-1]:%Y-%m-%d}", "nino34": float(w.iloc[-1])}


def strength(v):
    a = abs(v)
    kind = "El Niño" if v >= 0.5 else "La Niña" if v <= -0.5 else "Neutral"
    if kind == "Neutral":
        return kind
    return ("very strong " if a >= 2 else "strong " if a >= 1.5 else "moderate " if a >= 1 else "weak ") + kind


def oni_series(url=None):
    seasons = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]
    rows = [l.split() for l in fetch(url or ONI).decode().splitlines()[1:] if l.strip()]
    return pd.Series({pd.Timestamp(int(r[1]), seasons.index(r[0]) + 1, 15): float(r[-1]) for r in rows if r[0] in seasons}).sort_index()


def weekly_regions():
    rows = []
    for l in fetch(WEEKLY).decode().splitlines():
        if len(l) > 40 and l[1:3].isdigit():
            d = pd.to_datetime(l[1:10], format="%d%b%Y")
            vals = [float(l[i:i + 4]) for i in (19, 32, 45, 58)]   # anomalies: Niño 1+2, 3, 3.4, 4
            rows.append((d, *vals))
    return pd.DataFrame(rows, columns=["date", "Niño 1+2", "Niño 3", "Niño 3.4", "Niño 4"]).set_index("date")


EVENTS, SHADES = [1972, 1982, 1997, 2015, 2023], ["#9fb3c2", "#7a5c99", "#d98c1f", "#2f7ca3", "#3e7c5a"]


def two_years(ax, names=True):
    ax.axhline(0, color=INK, lw=.8)
    ax.set_xlim(-.3, 23.3)
    ax.set_xticks(range(0, 24, 3))
    ax.set_xticklabels([f"{pd.Timestamp(2000, i % 12 + 1, 1):%b}\n{'year 1' if i < 12 else 'year 2'}" for i in range(0, 24, 3)])


def enso_events(status):
    """This El Niño against the strongest ones: week by week (to last week), and by the two indices of three months."""
    weekly = weekly_regions()["Niño 3.4"]
    now = weekly.index[-1].year if weekly.index[-1].month >= 4 else weekly.index[-1].year - 1
    fig, ax = plt.subplots(figsize=(12, 6.8))
    style(ax)
    for y, c in zip(EVENTS[1:] + [now], SHADES[1:] + [RED]):
        part = weekly[(weekly.index >= f"{y}-01-01") & (weekly.index < f"{y + 2}-01-01")]
        xs = [(d.year - y) * 12 + d.month - 1 + (d.day - 1) / d.days_in_month for d in part.index]
        ax.plot(xs, part.values, color=c, lw=3.4 if y == now else 1.8, zorder=5 if y == now else 3, label=f"{y}-{str(y + 1)[-2:]}" + (" (now)" if y == now else f", highest week {part.max():+.1f}"))
    two_years(ax)
    ax.set_ylabel("Niño 3.4, difference from 1991-2020 (°C)", color=INK)
    ax.set_title(f"This El Niño against the strongest since 1981, week by week | week of {weekly.index[-1]:%d %b %Y}: {weekly.iloc[-1]:+.1f} °C", fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper right", fontsize=9, frameon=False)
    credit(ax, "Data: NOAA Climate Prediction Center, weekly Niño 3.4 (OISST), since September 1981 · Chart: ASIF Charts", -48)
    fig.savefig(OUT / "ENSO events.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    oni, roni = oni_series(), oni_series(RONI)
    roni.rename("roni").rename_axis("date").to_csv(OUT / "roni.csv")
    fig, axes = plt.subplots(1, 2, figsize=(12, 6), sharey=True)
    for ax, s, name in ((axes[0], roni, "Relative index (RONI), official since February 2026"), (axes[1], oni, "The old index (ONI)")):
        style(ax)
        for y, c in zip(EVENTS + [now], SHADES + [RED]):
            part = s[(s.index >= f"{y}-01-01") & (s.index < f"{y + 2}-01-01")]
            ax.plot([(d.year - y) * 12 + d.month - 1 for d in part.index], part.values, color=c, lw=3.2 if y == now else 1.8, marker="o" if y == now else None, ms=4, zorder=5 if y == now else 3,
                    label=f"{y}-{str(y + 1)[-2:]}: {part.max():+.1f}" + (" so far" if y == now else ""))
        for v in (.5, 1.5, 2):
            ax.axhline(v, color=INK, lw=.6, ls="--")
        two_years(ax)
        ax.set_title(f"{name}\n{(s.index[-1] - pd.DateOffset(months=1)):%b} to {(s.index[-1] + pd.DateOffset(months=1)):%b %Y}: {s.iloc[-1]:+.2f} °C", fontsize=11, fontweight="bold", color=INK, pad=8)
        ax.legend(loc="upper right", fontsize=8.5, frameon=False)
    axes[0].set_ylabel("Mean of three months (°C)", color=INK)
    credit(axes[1], "Data: NOAA Climate Prediction Center (ERSSTv5). Dashed: El Niño, strong, very strong · Chart: ASIF Charts", -48)
    fig.tight_layout()
    fig.savefig(OUT / "ENSO two indices.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    def stronger(s):
        peak, best = s[s.index >= f"{now}-01-01"].max(), {}
        for d, v in s[s.index < f"{now}-01-01"].items():
            y = d.year if d.month >= 6 else d.year - 1                       # an event runs from June to May
            best[y] = max(best.get(y, -9), v)
        return sorted(y for y in best if best[y] > peak)
    def same(s):                                                                # the place among all years for the same three months: an event that still runs is not laid beside finished ones
        x = s[s.index.month == s.index[-1].month]
        return {"place": int((x > x.iloc[-1]).sum()) + 1, "ahead": [int(d.year) for d, v in x.items() if v > x.iloc[-1]], "years": len(x)}
    status["enso_event"] = {"peak_so_far": round(float(roni[roni.index >= f"{now}-01-01"].max()), 2), "stronger_since_1950": len(stronger(roni)), "stronger_years": stronger(roni), "stronger_oni": len(stronger(oni)), "same_months": same(roni), "same_months_oni": same(oni),
                            "weekly_record": bool(weekly.iloc[-60:].max() > weekly.iloc[:-60].max())}
    status.setdefault("enso", {}).update({"roni": float(roni.iloc[-1]), "roni_season": f"{roni.index[-1]:%Y-%m}", "phase": strength(roni.iloc[-1])})


def monthly_table(url, part):
    """One of NOAA's monthly tables: a year and twelve numbers of six characters; part 0 is the original, 1 the anomaly, 2 the standardised one."""
    out, n, last = {}, -1, 9999
    for l in fetch(url).decode(errors="replace").splitlines():
        if not re.match(r"\d{4}[ -]", l): continue
        y = int(l[:4])
        if y <= last and (last == 9999 or y < last): n += 1
        last = y
        if n != part: continue
        for m in range(12):
            try: v = float(l[4 + 6 * m:10 + 6 * m])
            except ValueError: continue
            if v > -900: out[pd.Timestamp(y, m + 1, 15)] = v
    return pd.Series(out).sort_index()


def enso_wind(status):
    """The air above the warm water: the trade winds over the middle of the ocean, and the clouds at the date line."""
    wind, cloud = monthly_table(TRADE.format("cpac"), 1), monthly_table(OLR, 1)
    pd.DataFrame({"trade_wind_central_pacific": wind, "outgoing_longwave_radiation": cloud}).rename_axis("date").to_csv(OUT / "enso_wind_clouds.csv")
    fig, axes = plt.subplots(2, 1, figsize=(12, 8.4), sharex=True)
    for ax, s, unit, title, up, down in ((axes[0], wind, "m/s", "Trade winds over the middle of the Pacific", BLUE, RED), (axes[1], cloud, "W/m²", "Heat that escapes to space at the date line: low means many high clouds and rain", BLUE, RED)):
        style(ax)
        ax.bar(s.index, s.values, width=31, color=np.where(s.values >= 0, up, down))
        ax.axhline(0, color=INK, lw=.8)
        ax.set_ylabel(f"Difference from normal ({unit})", color=INK)
        ax.set_title(f"{title} | {s.index[-1]:%b %Y}: {s.iloc[-1]:+.1f} {unit}", fontsize=11.5, fontweight="bold", color=INK, pad=8)
    axes[0].text(.005, .04, "Red: weaker than normal, as in El Niño", transform=axes[0].transAxes, fontsize=9, color=INK)
    credit(axes[1], "Data: NOAA Climate Prediction Center (850 hPa trade wind index 175°W-140°W; OLR 160°E-160°W) · Chart: ASIF Charts")
    fig.tight_layout()
    fig.savefig(OUT / "ENSO wind and clouds.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    status["enso_wind"] = {"month": f"{wind.index[-1]:%Y-%m}", "trade": round(float(wind.iloc[-1]), 1), "olr_month": f"{cloud.index[-1]:%Y-%m}", "olr": round(float(cloud.iloc[-1]), 1)}


def enso_regions(status):
    w = weekly_regions()
    w = w[w.index >= w.index.max() - pd.Timedelta(days=365)]
    fig, ax = plt.subplots(figsize=(12, 6.5))
    style(ax)
    for col, c in zip(w.columns, ["#d98c1f", "#7a5c99", RED, "#2f7ca3"]):
        ax.plot(w.index, w[col], color=c, lw=3 if col == "Niño 3.4" else 1.8, label=col)
    ax.axhline(0, color=INK, lw=.8)
    ax.axhline(0.5, color=INK, lw=.6, ls="--")
    ax.set_ylabel("Sea surface temperature anomaly (°C)", color=INK)
    last = w.iloc[-1]
    ax.set_title(f"The four Niño regions, weekly, last 12 months | week of {w.index[-1]:%d %b %Y}: Niño 3.4 {last['Niño 3.4']:+.1f} °C",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper left", fontsize=9, frameon=False, ncol=4)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.text(0.99, 0.03, "Niño 1+2: off Peru · Niño 3: east · Niño 3.4: centre (the main index) · Niño 4: west-central",
            transform=ax.transAxes, ha="right", fontsize=8.5, color=INK)
    credit(ax, "Data: NOAA Climate Prediction Center, weekly OISST anomalies vs 1991-2020 · Chart: ASIF Charts", -48)
    fig.savefig(OUT / "ENSO regions.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def enso_heat_soi_mei(status):
    fig, axes = plt.subplots(3, 1, figsize=(12, 11), sharex=True)
    start = pd.Timestamp("2010-01-01")
    # 1. Ocean heat content, equatorial Pacific, upper 300 m
    rows = []
    for l in fetch(HEAT).decode().splitlines():
        p = l.split()
        if len(p) >= 3 and p[0].isdigit() and len(p[0]) == 4:
            rows.append((pd.Timestamp(int(p[0]), int(p[1]), 15), float(p[2])))
    heat = pd.Series(dict(rows))
    heat = heat[heat.index >= start]
    # 2. Southern Oscillation Index: fixed-width, 6 characters per month
    rows = []
    lines = fetch(SOI).decode().splitlines()
    standardized = [i for i, l in enumerate(lines) if "STANDARDIZED" in l.upper()]
    for l in lines[standardized[-1] if standardized else 0:]:
        if len(l) >= 10 and l[:4].isdigit():
            y = int(l[:4])
            for m in range(12):
                v = l[4 + m * 6: 10 + m * 6].strip()
                try:
                    v = float(v)
                except ValueError:
                    continue
                if v > -99:
                    rows.append((pd.Timestamp(y, m + 1, 15), v))
    soi = pd.Series(dict(rows)).sort_index()
    soi = soi[soi.index >= start]
    # 3. Multivariate ENSO Index v2: rows of 2-month seasons
    rows = []
    for l in fetch(MEI).decode().splitlines():
        p = l.split()
        if len(p) == 13 and p[0].isdigit():
            for m, v in enumerate(p[1:]):
                if float(v) > -99:
                    rows.append((pd.Timestamp(int(p[0]), m + 1, 15), float(v)))
    mei = pd.Series(dict(rows)).sort_index()
    mei = mei[mei.index >= start]
    for ax, s, name, note in [
        (axes[0], heat, "Heat content anomaly (°C)", "Upper-ocean heat content, equatorial Pacific 130°E-80°W: the fuel for El Niño, it shows up months before the surface warms"),
        (axes[1], soi, "Southern Oscillation Index", "Air pressure Tahiti minus Darwin. Negative (red): El Niño-like, weak trade winds. Positive (blue): La Niña-like"),
        (axes[2], mei, "Multivariate ENSO Index", "Combines sea level pressure, surface winds, sea surface temperature and cloudiness (outgoing longwave radiation) into one number")]:
        style(ax)
        warm = s.values >= 0 if name != "Southern Oscillation Index" else s.values < 0
        ax.bar(s.index, s.values, width=25, color=np.where(warm, RED, BLUE))
        ax.axhline(0, color=INK, lw=.8)
        ax.set_ylabel(name, color=INK, fontsize=9.5)
        ax.text(0.005, 0.97, note, transform=ax.transAxes, fontsize=8.5, color=INK, va="top",
                bbox=dict(facecolor="white", edgecolor="none", alpha=.8, pad=2))
        ax.text(0.995, 0.03, f"latest {s.index[-1]:%b %Y}: {s.iloc[-1]:+.2f}", transform=ax.transAxes, ha="right", fontsize=9,
                fontweight="bold", color=INK)
    axes[0].set_title("El Niño under the surface and in the air, since 2010", fontsize=12, fontweight="bold", color=INK, pad=12)
    credit(axes[2], "Data: NOAA Climate Prediction Center (heat content, SOI), NOAA PSL (MEI.v2) · Chart: ASIF Charts")
    fig.tight_layout()
    fig.savefig(OUT / "ENSO ocean and air.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    status["enso_more"] = {"heat": round(float(heat.iloc[-1]), 2), "soi": round(float(soi.iloc[-1]), 2), "mei": round(float(mei.iloc[-1]), 2)}


def enso_global(status):
    """El Niño warms the whole planet a few months later: ONI against the global temperature anomaly."""
    oni = oni_series()
    path = OUT / "ERA5_World_T2.csv"
    w = pd.read_csv(path)
    rows = []
    for col in w.columns[1:]:
        v = w[col].values
        for i, t in enumerate(v):
            if pd.notna(t):
                rows.append((pd.Timestamp(int(col), 1, 1) + pd.Timedelta(days=i), t))
    g = pd.Series(dict(rows)).sort_index()
    clim = g[(g.index.year >= 1991) & (g.index.year <= 2020)]
    clim = clim.groupby(clim.index.dayofyear).mean()
    an = g - clim.reindex(g.index.dayofyear).values
    monthly = an.resample("MS").mean()
    monthly.index = monthly.index + pd.Timedelta(days=14)
    start = pd.Timestamp("1980-01-01")
    fig, ax = plt.subplots(figsize=(12, 6.5))
    style(ax)
    o = oni[oni.index >= start]
    ax.bar(o.index, o.values / 4, width=31, color=np.where(o.values >= 0, RED, BLUE), alpha=.45, label="Oceanic Niño Index (÷4, for scale)")
    m = monthly[monthly.index >= start]
    ax.plot(m.index, m.values, color=INK, lw=1.4, label="Global air temperature anomaly")
    ax.axhline(0, color=INK, lw=.6)
    ax.set_ylabel("°C compared with 1991-2020", color=INK)
    ax.set_title("El Niño warms the whole planet: global temperature peaks a few months after an El Niño",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    credit(ax, "Data: NOAA CPC (ONI), ERA5 via Climate Reanalyzer (global temperature) · Chart: ASIF Charts")
    fig.savefig(OUT / "ENSO and global temperature.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    old = OUT / "ocean_enso_status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    for name, fn in [("North Atlantic", north_atlantic), ("ENSO", enso), ("ENSO events", enso_events),
                     ("ENSO regions", enso_regions), ("ENSO wind and clouds", enso_wind), ("ENSO ocean and air", enso_heat_soi_mei), ("ENSO and global temperature", enso_global)]:
        try:
            fn(status)
        except Exception as e:
            print(f"[ocean_enso] {name} failed, keeping the previous charts: {e}")
    if status:
        (OUT / "ocean_enso_status.json").write_text(json.dumps(status, indent=1))
    print(f"[ocean_enso] {status}")


if __name__ == "__main__":
    main()
