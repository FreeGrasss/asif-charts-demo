"""North Atlantic sea surface temperature and El Niño / La Niña, for climate.html.

Requested by Uniquorn in the ASIG thread. Writes (run from inside charts/):
  climate/North Atlantic SST.png       daily SST, every year since 1982 (Climate Reanalyzer, NOAA OISST v2.1)
  climate/North Atlantic SST anom.png  daily anomaly vs 1991-2020, last 3 years + this year's rank
  climate/ENSO.png                     El Niño / La Niña: the Oceanic Niño Index since 1950 + weekly Niño 3.4
  climate/ocean_enso_status.json       for the highlights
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

OUT = Path("climate")
INK, BG, GRID, RED, BLUE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0"
CR = "https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_natlan1_sst_day.json"
ONI = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
WEEKLY = "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for"
BASE = dt.date(2000, 1, 1)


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
    data = json.loads(fetch(CR))
    series = {x["name"]: np.array([np.nan if v is None else v for v in x["data"]], dtype=float) for x in data}
    years = sorted(int(k) for k in series if k.isdigit())
    cur = years[-1]
    x = [BASE + dt.timedelta(days=i) for i in range(366)]
    arr = {y: series[str(y)][:366] for y in years}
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
                 f"({'warmest' if rank == 1 else f'{rank}th warmest'} of {len(same)} years)",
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
        p = l.split()
        if len(p) >= 9 and p[0][:2].isdigit() and len(p[0]) == 9:   # e.g. 03JAN1990  then pairs SST/anom for 4 regions
            try:
                wk.append((pd.to_datetime(p[0], format="%d%b%Y"), float(p[6])))   # Niño 3.4 anomaly
            except ValueError:
                pass
    weekly = pd.Series(dict(wk)).sort_index()

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 9), height_ratios=[1.3, 1])
    for ax in (a1, a2):
        style(ax)
    a1.bar(oni.index, oni.values, width=31, color=np.where(oni.values >= 0.5, RED, np.where(oni.values <= -0.5, BLUE, "#9fb3c2")))
    for v in (0.5, -0.5):
        a1.axhline(v, color=INK, lw=.6, ls="--")
    a1.set_ylabel("Oceanic Niño Index (°C)", color=INK)
    last = oni.index[-1]
    phase = "El Niño" if oni.iloc[-1] >= 0.5 else "La Niña" if oni.iloc[-1] <= -0.5 else "neutral"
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


def main():
    OUT.mkdir(exist_ok=True)
    status = {}
    for name, fn in [("North Atlantic", north_atlantic), ("ENSO", enso)]:
        try:
            fn(status)
        except Exception as e:
            print(f"[ocean_enso] {name} failed, keeping the previous charts: {e}")
    if status:
        (OUT / "ocean_enso_status.json").write_text(json.dumps(status, indent=1))
    print(f"[ocean_enso] {status}")


if __name__ == "__main__":
    main()
