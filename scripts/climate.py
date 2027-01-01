#!/usr/bin/env python3
"""Global climate charts: CO2 at Mauna Loa and the global air temperature.

Writes to climate/ (run from the charts folder):
  CO2 1.png          - monthly CO2 since 1958 (the Keeling curve)
  CO2 2.png          - daily CO2, this year against the last years
  CO2 3.png          - how much CO2 rises each year
  Global temp.png    - daily global 2 m air temperature (ERA5), this year vs the past
  climate_status.json
"""
import datetime
import io
import json
import pathlib
import time
import urllib.request

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
OUT = pathlib.Path("climate")
INK = "#13293d"
CURRENT = "#e10600"
RECENT = ["#7a5c99", "#4c7a9e", "#9e5c7a"]
BASE = datetime.datetime(2001, 1, 1)
CO2_CREDIT = "Data: NOAA Global Monitoring Laboratory, Mauna Loa Observatory (Scripps / NOAA record)"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def fetch(url, tries=4, wait=20):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(min(20, wait * (i + 1)))


def style(ax, title, credit):
    ax.set_title(title, fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK)
    ax.annotate(credit, xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points",
                ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def noaa(name):
    """NOAA's file, or our copy of last time: its server hangs up on many connections on some days (27 Dec 2026), and works again a moment later"""
    copy = OUT / name
    try:
        raw = fetch("https://gml.noaa.gov/webdata/ccgg/trends/co2/" + name, 12, 1)
        if len(raw) < 20000:
            raise OSError(f"only {len(raw)} bytes")
        copy.write_bytes(raw)
    except OSError as e:
        if not copy.exists():
            raise
        print(f"[climate] {name}: {e}; our copy of last time is used")
    return copy.read_text()


def co2():
    mm = pd.read_csv(io.StringIO(noaa("co2_mm_mlo.csv")), comment="#")
    mm.columns = [c.strip() for c in mm.columns]
    mm["date"] = pd.to_datetime(dict(year=mm.year, month=mm.month, day=15))
    mm = mm[mm["average"] > 0]
    last_m = mm.iloc[-1]
    mm[["date", "average"]].to_csv(OUT / "co2_monthly.csv", index=False)          # for the charts with a choice of period (timechart.js)

    # 1. Keeling curve
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(mm["date"], mm["average"], color="#2f7ca3", lw=1, label="Monthly average")
    ax.plot(mm["date"], mm["deseasonalized"], color=CURRENT, lw=2, label="Without the seasonal cycle")
    ax.axhline(280, color=INK, lw=0.8, ls=":")
    ax.text(mm["date"].iloc[5], 282, "about 280 ppm before the industrial revolution", fontsize=8, color=INK)
    style(ax, f"CO2 in the atmosphere at Mauna Loa, 1958-{last_m['year']:.0f} (ppm) | {last_m['date']:%B %Y}: {last_m['average']:.1f} ppm", CO2_CREDIT)
    ax.set_ylabel("CO2 (parts per million)", color=INK)
    ax.set_ylim(270, mm["average"].max() + 10)
    ax.legend(frameon=False, loc="upper left")
    save(fig, "CO2 1.png")

    # 2. daily, this year vs recent years
    raw = noaa("co2_daily_mlo.csv")
    rows = [l.split(",") for l in raw.splitlines() if l.strip() and not l.startswith("#")]
    d = pd.DataFrame([(int(r[0]), int(r[1]), int(r[2]), float(r[4])) for r in rows if len(r) >= 5], columns=["y", "m", "d", "co2"])
    d = d[d.co2 > 0]
    d["date"] = pd.to_datetime(dict(year=d.y, month=d.m, day=d.d))
    d[["date", "co2"]].to_csv(OUT / "co2_daily.csv", index=False)
    cur = int(d.y.max())
    fig, ax = plt.subplots(figsize=(12, 6))
    for i, y in enumerate((cur - 3, cur - 2, cur - 1)):
        s = d[d.y == y]
        ax.plot([BASE + datetime.timedelta(days=t.dayofyear - 1) for t in s.date], s.co2.rolling(7, min_periods=3).mean(),
                color=RECENT[i], lw=1.6, label=str(y))
    s = d[d.y == cur]
    ax.plot([BASE + datetime.timedelta(days=t.dayofyear - 1) for t in s.date], s.co2.rolling(7, min_periods=3).mean(),
            color=CURRENT, lw=2.8, label=str(cur))
    last = d.iloc[-1]
    style(ax, f"Daily CO2 at Mauna Loa, 7-day average (ppm) | {last['date']:%d %b %Y}: {last['co2']:.1f} ppm", CO2_CREDIT)
    ax.set_ylabel("CO2 (ppm)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(BASE, BASE + datetime.timedelta(days=364))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=4, frameon=False, fontsize=9)
    save(fig, "CO2 2.png")

    # 3. annual increase
    ann = mm.groupby("year")["deseasonalized"].mean()
    ann = ann[ann.index < cur]
    growth = ann.diff().dropna()
    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.bar(growth.index, growth.values, color=np.where(growth.values >= growth.quantile(0.9), CURRENT, "#2f7ca3"), width=0.8)
    style(ax, f"How much CO2 rises each year at Mauna Loa (ppm per year) | {growth.index[-1]}: +{growth.iloc[-1]:.2f}", CO2_CREDIT)
    ax.set_ylabel("Increase (ppm per year)", color=INK)
    ax.legend(handles=[Patch(color=CURRENT, label=f"The strongest rises: the top tenth, {int((growth >= growth.quantile(0.9)).sum())} of {len(growth)} years"), Patch(color="#2f7ca3", label="All other years")], loc="upper left", frameon=False, fontsize=10)
    save(fig, "CO2 3.png")
    return {"date": f"{last['date']:%Y-%m-%d}", "daily": round(float(last['co2']), 2), "month": f"{last_m['date']:%Y-%m}",
            "monthly": round(float(last_m['average']), 2), "growth_year": int(growth.index[-1]),
            "growth": round(float(growth.iloc[-1]), 2), "growth_rank": int((growth > growth.iloc[-1]).sum()) + 1}


def co2_ours():
    """the same numbers from the files we saved the last time NOAA answered"""
    d = pd.read_csv(OUT / "co2_daily.csv", parse_dates=["date"]).iloc[-1]
    m = pd.read_csv(OUT / "co2_monthly.csv", parse_dates=["date"])
    year = m.groupby(m.date.dt.year)["average"].agg(["mean", "size"])
    growth = year["mean"][year["size"] == 12].diff().dropna()
    return {"date": f"{d['date']:%Y-%m-%d}", "daily": round(float(d['co2']), 2), "month": f"{m['date'].iloc[-1]:%Y-%m}",
            "monthly": round(float(m['average'].iloc[-1]), 2), "growth_year": int(growth.index[-1]),
            "growth": round(float(growth.iloc[-1]), 2), "growth_rank": int((growth > growth.iloc[-1]).sum()) + 1}


def global_temp():
    credit = "Data: ERA5 via Climate Reanalyzer, University of Maine"
    data = json.loads(fetch("https://climatereanalyzer.org/clim/t2_daily/json/era5_world_t2_day.json"))
    series = {x["name"]: np.array([np.nan if v is None else v for v in x["data"]], dtype=float) for x in data}
    years = sorted(int(k) for k in series if k.isdigit())
    cur = years[-1]
    days = np.arange(1, 367)
    x = [BASE + datetime.timedelta(days=int(t) - 1) for t in days]
    past = np.array([series[str(y)][:366] for y in years if 1979 <= y < cur])
    pd.DataFrame({str(y): series[str(y)][:366] for y in years}, index=days).to_csv(OUT / "ERA5_World_T2.csv", index_label="day")
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.fill_between(x, np.nanmin(past, axis=0), np.nanmax(past, axis=0), color="#c7e3ef", lw=0, label=f"Range 1979-{cur - 1}")
    if "1991-2020" in series:
        ax.plot(x, series["1991-2020"][:366], color="#2f7ca3", lw=2.2, label="1991-2020 average")
    for i, y in enumerate((cur - 3, cur - 2, cur - 1)):
        ax.plot(x, series[str(y)][:366], color=RECENT[i], lw=1.3, ls=":", label=str(y))
    c = series[str(cur)][:366]
    ax.plot(x, c, color=CURRENT, lw=2.8, label=str(cur))
    i = np.where(~np.isnan(c))[0][-1]
    d = BASE.replace(year=cur) + datetime.timedelta(days=int(i))
    vals = {y: series[str(y)][i] for y in years if y >= 1979 and not np.isnan(series[str(y)][i])}
    anom = c[i] - series["1991-2020"][i] if "1991-2020" in series else np.nan
    style(ax, f"Global average air temperature at 2 m (°C) | {d:%d-%b-%Y}: {c[i]:.2f} °C, {anom:+.2f} vs 1991-2020", credit)
    ax.set_ylabel("Temperature (°C)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(BASE, BASE + datetime.timedelta(days=364))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=7, frameon=False, fontsize=9)
    save(fig, "Global temp.png")
    return {"date": f"{d:%Y-%m-%d}", "value": round(float(c[i]), 2), "anomaly": None if np.isnan(anom) else round(float(anom), 2),
            "rank_warm": 1 + sum(1 for y, v in vals.items() if y != cur and v > c[i]), "years": len(vals)}


def main():
    OUT.mkdir(exist_ok=True)
    old = OUT / "climate_status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    for key, job in (("co2", co2), ("global_temp", global_temp)):
        try:
            status[key] = job()
            print(f"[climate] {key}: {status[key]}")
        except Exception as e:
            print(f"[climate] {key} failed: {e}")
            if key == "co2" and "co2" not in status:
                try:
                    status["co2"] = co2_ours()
                    print(f"[climate] co2 from our own files: {status['co2']}")
                except Exception as e:
                    print(f"[climate] our own co2 files: {e}")
    (OUT / "climate_status.json").write_text(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
