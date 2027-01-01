#!/usr/bin/env python3
"""Snow cover, sea surface temperature and Arctic Oscillation charts.

Writes to other/ (run from the charts folder):
  Snow cover 1.png     - Northern Hemisphere snow cover, weekly, this year vs the past
  Snow cover 2.png     - snow cover for the latest complete month, every year since 1967
  SST World.png        - daily global sea surface temperature (60S-60N)
  SST North Atlantic.png - daily North Atlantic sea surface temperature
  AO.png               - daily Arctic Oscillation index, last 12 months
  AO forecast.png      - the last 90 days and the two-week forecast of NOAA's GEFS ensemble
"""
import datetime
import io
import json
import re
import pathlib
import urllib.request

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
OUT = pathlib.Path("other")
INK = "#13293d"
CURRENT = "#e10600"
RECENT = ["#7a5c99", "#4c7a9e", "#9e5c7a"]
BASE = datetime.datetime(2001, 1, 1)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def style(ax, title, credit):
    ax.set_title(title, fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK)
    ax.annotate(credit, xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------- Snow cover (Rutgers Global Snow Lab) ----------
def snow():
    credit = "Data: Rutgers University Global Snow Lab (NOAA CDR)"
    wk = pd.read_csv(io.BytesIO(fetch("https://climate.rutgers.edu/snowcover/files/wkcov.nhland.txt")),
                     sep=r"\s+", header=None, names=["year", "week", "km2"])
    wk["mkm2"] = wk["km2"] / 1e6
    # the files *_weekly, sst_* and ao.csv are for the charts with a choice of period (timechart.js)
    wk.assign(date=[(datetime.date(int(y), 1, 1) + datetime.timedelta(days=7 * int(w) - 4)).isoformat() for y, w in zip(wk["year"], wk["week"])])[["date", "mkm2"]].to_csv(OUT / "snow_weekly.csv", index=False)
    cur = int(wk["year"].max())
    tbl = wk.pivot_table(index="week", columns="year", values="mkm2")
    x = [BASE + datetime.timedelta(weeks=int(w) - 1, days=3) for w in tbl.index]

    fig, ax = plt.subplots(figsize=(12, 6.5))
    past = tbl[[y for y in tbl.columns if 1967 <= y < cur]]
    ax.fill_between(x, past.min(axis=1), past.max(axis=1), color="#c7e3ef", lw=0, label=f"Range 1967-{cur - 1}")
    ax.plot(x, tbl[[y for y in tbl.columns if 1991 <= y <= 2020]].mean(axis=1), color="#2f7ca3", lw=2.2, label="1991-2020 average")
    for i, y in enumerate((cur - 3, cur - 2, cur - 1)):
        if y in tbl:
            ax.plot(x, tbl[y], color=RECENT[i], lw=1.3, ls=":", label=str(y))
    ax.plot(x, tbl[cur], color=CURRENT, lw=2.8, marker="o", ms=3, label=str(cur))
    last = wk[wk["year"] == cur].iloc[-1]
    style(ax, f"Northern Hemisphere snow cover (land, million km²) | {cur} week {int(last['week'])}: {last['mkm2']:.1f}", credit)
    ax.set_ylabel("Snow cover (million km²)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(BASE, BASE + datetime.timedelta(days=364))
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=7, frameon=False, fontsize=9)
    save(fig, "Snow cover 1.png")

    mon = pd.read_csv(io.BytesIO(fetch("https://climate.rutgers.edu/snowcover/files/moncov.nhland.txt")),
                      sep=r"\s+", header=None, names=["year", "month", "km2"])
    mon["mkm2"] = mon["km2"] / 1e6
    lm = mon.iloc[-1]
    m = int(lm["month"])
    sub = mon[mon["month"] == m].set_index("year")["mkm2"]
    sub = sub[sub.index >= 1967]
    avg = sub[(sub.index >= 1991) & (sub.index <= 2020)].mean()
    fig, ax = plt.subplots(figsize=(12, 5.5))
    colors = [CURRENT if y == sub.index.max() else ("#2f7ca3" if v >= avg else "#d98c1f") for y, v in sub.items()]
    ax.bar(sub.index, sub.values, color=colors, width=0.8)
    ax.axhline(avg, color=INK, lw=1, ls="--", label="1991-2020 average")
    name = datetime.date(2001, m, 1).strftime("%B")
    rank = int((sub < sub.iloc[-1]).sum()) + 1
    style(ax, f"Northern Hemisphere snow cover in {name}, 1967-{int(lm['year'])} (million km²) | "
              f"{int(lm['year'])}: {sub.iloc[-1]:.1f}, {'' if rank == 1 else ordinal(rank) + ' '}lowest of {len(sub)}", credit)
    ax.set_ylim(sub.min() * 0.9, sub.max() * 1.1)
    ax.legend(handles=[Patch(color=CURRENT, label=str(sub.index.max())), Patch(color="#2f7ca3", label="Above the average"), Patch(color="#d98c1f", label="Below the average"), ax.lines[0]], ncol=4, frameon=False, loc="upper left")
    save(fig, "Snow cover 2.png")
    return {"snow_week": f"{cur} week {int(last['week'])}", "snow_month": f"{name} {int(lm['year'])}",
            "month_value": round(float(sub.iloc[-1]), 2), "month_rank_low": rank, "month_years": int(len(sub)),
            "month_avg": round(float(avg), 2)}


# ---------- Sea surface temperature (Climate Reanalyzer) ----------
def sst(region, label, fname):
    credit = "Data: NOAA OISST v2.1 via Climate Reanalyzer, University of Maine"
    data = json.loads(fetch(f"https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_{region}_sst_day.json"))
    series = {d["name"]: np.array([np.nan if v is None else v for v in d["data"]], dtype=float) for d in data}
    years = sorted(int(k) for k in series if k.isdigit())
    cur = years[-1]
    if "Preliminary" in series:  # the newest days are published as preliminary values
        c = series[str(cur)]
        pre = series["Preliminary"][: len(c)]
        series[str(cur)] = np.where(np.isnan(c), pre, c)
    days = np.arange(1, 367)
    pd.DataFrame({str(y): pd.Series(series[str(y)][:366]) for y in years}).reindex(range(366)).set_axis(days).to_csv(OUT / "sst_world.csv", index_label="day")
    x = [BASE + datetime.timedelta(days=int(d) - 1) for d in days]
    past = np.array([series[str(y)][:366] for y in years if y < cur])
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.fill_between(x, np.nanmin(past, axis=0), np.nanmax(past, axis=0), color="#c7e3ef", lw=0, label=f"Range {years[0]}-{cur - 1}")
    clim = next((k for k in series if "1991" in k and "2020" in k), None) or next((k for k in series if "-" in k), None)
    if clim:
        ax.plot(x, series[clim][:366], color="#2f7ca3", lw=2.2, label=f"{clim} average")
    for i, y in enumerate((cur - 3, cur - 2, cur - 1)):
        ax.plot(x, series[str(y)][:366], color=RECENT[i], lw=1.3, ls=":", label=str(y))
    c = series[str(cur)][:366]
    ax.plot(x, c, color=CURRENT, lw=2.8, label=str(cur))
    i = np.where(~np.isnan(c))[0][-1]
    d = BASE.replace(year=cur) + datetime.timedelta(days=int(i))
    style(ax, f"{label} sea surface temperature (°C) | Latest: {d:%d-%b-%Y}, {c[i]:.2f} °C", credit)
    ax.set_ylabel("Sea surface temperature (°C)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(BASE, BASE + datetime.timedelta(days=364))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=7, frameon=False, fontsize=9)
    save(fig, fname)
    day_vals = {y: series[str(y)][i] for y in years if i < len(series[str(y)]) and not np.isnan(series[str(y)][i])}
    rank_warm = 1 + sum(1 for y, v in day_vals.items() if y != cur and v > c[i])
    return {"date": f"{d:%Y-%m-%d}", "value": round(float(c[i]), 2),
            "anomaly": round(float(c[i] - series[clim][i]), 2) if clim else None,
            "rank_warm": rank_warm, "years": len(day_vals)}


# ---------- Arctic Oscillation (NOAA CPC) ----------
def ao():
    credit = "Data: NOAA Climate Prediction Center"
    # the daily CSV is a few days behind; the older text file CPC also publishes is only refreshed once a month
    obs = pd.read_csv(io.BytesIO(fetch("https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.cdas.z1000.19500101_current.csv")))
    obs["date"] = pd.to_datetime(dict(year=obs.year, month=obs.month, day=obs.day))
    df = obs.set_index("date")["ao_index_cdas"].dropna()
    df.rename("ao").rename_axis("date").to_csv(OUT / "ao.csv")
    last = df[df.index > df.index[-1] - pd.Timedelta(days=365)]
    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.bar(last.index, last.values, width=1.0, color=np.where(last.values >= 0, "#d9534f", "#2f7ca3"))
    ax.plot(last.index, last.rolling(30, center=True, min_periods=10).mean(), color=INK, lw=2, label="30-day average")
    ax.axhline(0, color=INK, lw=0.8)
    style(ax, f"Arctic Oscillation index, daily | Latest: {last.index[-1]:%d-%b-%Y}, {last.iloc[-1]:+.2f}", credit)
    ax.set_ylabel("AO index", color=INK)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.annotate("Positive (red): cold air tends to stay locked over the Arctic.\nNegative (blue): cold air tends to spill south, warmer air moves north.", xy=(0, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="left", va="top", annotation_clip=False, fontsize=8, color=INK)
    ax.legend(frameon=False, loc="lower left")
    save(fig, "AO.png")
    return {"date": f"{last.index[-1]:%Y-%m-%d}", "value": round(float(last.iloc[-1]), 2)}


def ao_forecast():
    """The last 90 days of the AO and where the 31 runs of NOAA's GEFS ensemble take it in the next two weeks."""
    credit = "Data: NOAA Climate Prediction Center (CDAS, GEFS)"
    base = "https://ftp.cpc.ncep.noaa.gov/cwlinks/"
    obs = pd.read_csv(io.BytesIO(fetch(base + "norm.daily.ao.cdas.z1000.19500101_current.csv")))
    obs["date"] = pd.to_datetime(dict(year=obs.year, month=obs.month, day=obs.day))
    o = obs.set_index("date")["ao_index_cdas"].dropna().iloc[-90:]
    f = pd.read_csv(io.BytesIO(fetch(base + "norm.daily.ao.gefs.z1000.120days.csv")), parse_dates=["time", "valid_time"])
    run = f.time.max()
    members = f[f.time == run].pivot_table(index="valid_time", columns="member", values="ao_index").sort_index()
    members = members[members.index >= o.index[-1]]
    mean = members.mean(axis=1)
    fig, ax = plt.subplots(figsize=(12, 5.5))
    ax.bar(o.index, o.values, width=1.0, color=np.where(o.values >= 0, "#d9534f", "#2f7ca3"), label="Observed")
    ax.plot(members.index, members.values, color="#7d8f9c", lw=0.7, alpha=0.6)
    ax.plot([], [], color="#7d8f9c", lw=0.9, label=f"The {members.shape[1]} forecast runs")
    ax.fill_between(members.index, members.quantile(0.1, axis=1), members.quantile(0.9, axis=1), color=INK, alpha=0.13, lw=0, label="Where 8 in 10 runs fall")
    ax.plot(mean.index, mean.values, color=INK, lw=2.6, label="Average of the runs")
    ax.axhline(0, color=INK, lw=0.8)
    ax.axvline(o.index[-1] + pd.Timedelta(hours=12), color=INK, lw=0.8, ls=":")
    style(ax, f"Arctic Oscillation: the last 90 days and the forecast | Forecast of {run:%d-%b-%Y}: {mean.iloc[-1]:+.1f} by {mean.index[-1]:%d %b}", credit)
    ax.set_ylabel("AO index", color=INK)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.annotate("Each thin line is one run of the same weather model with a slightly different start.\nClose together: a confident forecast. Fanning out: anyone's guess.",
                xy=(0, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="left", va="top", annotation_clip=False, fontsize=8, color=INK)
    ax.legend(frameon=False, loc="upper left", ncol=4, fontsize=9)
    save(fig, "AO forecast.png")
    week = mean[mean.index <= mean.index[0] + pd.Timedelta(days=7)]
    return {"run": f"{run:%Y-%m-%d}", "in_a_week": round(float(week.iloc[-1]), 2), "end": round(float(mean.iloc[-1]), 2), "end_date": f"{mean.index[-1]:%Y-%m-%d}",
            "low": round(float(members.iloc[-1].min()), 2), "high": round(float(members.iloc[-1].max()), 2)}


def main():
    OUT.mkdir(exist_ok=True)
    old = OUT / "status.json"
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    for key, job in [("snow", snow),
                     ("sst_world", lambda: sst("world2", "World (60°S-60°N)", "SST World.png")),
                     ("ao", ao), ("ao_forecast", ao_forecast)]:
        try:
            status[key] = job()
            print(f"[other] {key}: ok ({status[key]})")
        except Exception as e:
            print(f"[other] {key} failed: {e}")
    (OUT / "status.json").write_text(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
