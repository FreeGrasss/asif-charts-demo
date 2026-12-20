#!/usr/bin/env python3
"""Greenland Ice Sheet surface mass balance and melt area from the Danish
Meteorological Institute (Polar Portal, DMI HARMONIE-AROME model).

Writes to greenland/ (run from the charts folder):
  Greenland SMB accumulated.png - accumulated surface mass balance per season (1 Sep - 31 Aug)
  Greenland SMB daily.png       - daily surface mass balance, this season
  Greenland melt area.png       - percentage of the ice sheet surface melting, per year
  greenland_status.json         - latest values
"""
import datetime
import json
import pathlib
import re
import urllib.request

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
BASE_URL = "https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/"
OUT = pathlib.Path("greenland")
INK = "#13293d"
CURRENT = "#e10600"
PALETTE = ["#c7e3ef", "#9ccbe0", "#5fa8c8", "#2f7ca3", "#7a5c99", "#4c7a9e", "#9e5c7a", "#d98c1f"]
CREDIT = "Data: Danish Meteorological Institute, Polar Portal (HARMONIE-AROME surface mass balance model)"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
        return r.read().decode("utf-8", "replace")


def rows(text, cols):
    out = []
    for line in text.splitlines():
        m = re.match(r"^\s*(\d{8})\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?", line)
        if m:
            out.append([pd.Timestamp(m.group(1))] + [float(g) for g in m.groups()[1:cols]])
    return out


def style(ax, title):
    ax.set_title(title, fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK)
    ax.annotate(CREDIT, xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)


def season_x(dates, start_year):
    # map every season onto Sep 2000 - Aug 2001 so seasons can be compared
    return [pd.Timestamp(2000 + (d.year - start_year), d.month, min(d.day, 28 if d.month == 2 else d.day)) for d in dates]


def main():
    OUT.mkdir(exist_ok=True)
    listing = fetch(BASE_URL)
    years = sorted({int(y) for y in re.findall(r"GSMB_(\d{4})\.txt", listing)})
    seasons = {}
    for y in years:
        try:
            df = pd.DataFrame(rows(fetch(f"{BASE_URL}GSMB_{y}.txt"), 3), columns=["date", "smb", "acc"])
            if len(df):
                seasons[y] = df
        except Exception as e:
            print(f"[Greenland] season {y} failed: {e}")
    cur = pd.DataFrame(rows(fetch(BASE_URL + "GSMB.txt"), 3), columns=["date", "smb", "acc"])
    start = cur["date"].iloc[0]
    start_year = start.year if start.month >= 9 else start.year - 1
    cur_label = f"{start_year}/{str(start_year + 1)[2:]}"
    seasons = {y: d for y, d in seasons.items() if d["date"].iloc[0] < start}  # past seasons only

    # 1. accumulated SMB per season
    fig, ax = plt.subplots(figsize=(12, 6.5))
    for i, (y, d) in enumerate(sorted(seasons.items())):
        sy = d["date"].iloc[0].year if d["date"].iloc[0].month >= 9 else d["date"].iloc[0].year - 1
        ax.plot(season_x(d["date"], sy), d["acc"], color=PALETTE[i % len(PALETTE)], lw=1.6, label=f"{sy}/{str(sy + 1)[2:]}")
    ax.plot(season_x(cur["date"], start_year), cur["acc"], color=CURRENT, lw=3, label=cur_label)
    ax.axhline(0, color=INK, lw=0.8)
    last = cur.iloc[-1]
    style(ax, f"Greenland Ice Sheet: accumulated surface mass balance (Gt) | {last['date']:%d %b %Y}: {last['acc']:.0f} Gt")
    ax.set_ylabel("Accumulated since 1 September (gigatonnes)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(pd.Timestamp(2000, 9, 1), pd.Timestamp(2001, 8, 31))
    ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=2)
    ax.annotate("Surface mass balance = snowfall minus melt and runoff at the surface.\n"
            "It does not include ice lost by calving glaciers.", xy=(0, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="left", va="top", annotation_clip=False, fontsize=8, color=INK)
    fig.savefig(OUT / "Greenland SMB accumulated.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 2. daily SMB this season
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.bar(cur["date"], cur["smb"], width=1, color=np.where(cur["smb"] >= 0, "#2f7ca3", "#d9534f"))
    ax.axhline(0, color=INK, lw=0.8)
    style(ax, f"Greenland Ice Sheet: daily surface mass balance, season {cur_label} (Gt per day) | {last['date']:%d %b}: {last['smb']:+.2f} Gt")
    ax.set_ylabel("Gigatonnes per day", color=INK)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    fig.savefig(OUT / "Greenland SMB daily.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # 3. melt area per calendar year
    melt = {}
    for y in sorted({int(m) for m in re.findall(r"GSMB_MELTA_(\d{4})\.txt", listing)}):
        try:
            melt[y] = pd.DataFrame(rows(fetch(f"{BASE_URL}GSMB_MELTA_{y}.txt"), 2), columns=["date", "pct"])
        except Exception as e:
            print(f"[Greenland] melt {y} failed: {e}")
    curm = pd.DataFrame(rows(fetch(BASE_URL + "GSMB_MELTA.txt"), 2), columns=["date", "pct"])
    cy = curm["date"].iloc[-1].year
    melt[cy] = curm[curm["date"].dt.year == cy]
    fig, ax = plt.subplots(figsize=(12, 5.5))
    past = [y for y in sorted(melt) if y < cy]
    for i, y in enumerate(past):
        d = melt[y]
        ax.plot([pd.Timestamp(2001, t.month, t.day) for t in d["date"] if not (t.month == 2 and t.day == 29)],
                d.loc[~((d["date"].dt.month == 2) & (d["date"].dt.day == 29)), "pct"], color=PALETTE[i % len(PALETTE)], lw=1.3, label=str(y))
    d = melt[cy]
    ax.plot([pd.Timestamp(2001, t.month, t.day) for t in d["date"] if not (t.month == 2 and t.day == 29)],
            d.loc[~((d["date"].dt.month == 2) & (d["date"].dt.day == 29)), "pct"], color=CURRENT, lw=2.6, label=str(cy))
    peak = d.loc[d["pct"].idxmax()] if len(d) else None
    style(ax, f"Greenland Ice Sheet: share of the surface that is melting (%)"
              + (f" | {cy} peak: {peak['pct']:.0f}% on {peak['date']:%d %b}" if peak is not None else ""))
    ax.set_ylabel("Melt area (% of the ice sheet)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(pd.Timestamp(2001, 1, 1), pd.Timestamp(2001, 12, 31))
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=2)
    fig.savefig(OUT / "Greenland melt area.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # rank this season's running total against earlier seasons on the same day of the season
    doy = (last["date"] - start).days
    same_day = []
    for y, d in seasons.items():
        s0 = d["date"].iloc[0]
        row = d[(d["date"] - s0).dt.days == doy]
        if len(row):
            same_day.append(float(row["acc"].iloc[0]))
    rank_high = 1 + sum(1 for v in same_day if v > last["acc"])
    status = {"date": f"{last['date']:%Y-%m-%d}", "acc": round(float(last["acc"]), 1), "smb": round(float(last["smb"]), 2),
              "acc_rank_high": rank_high, "acc_seasons": len(same_day) + 1,
              "season": cur_label, "melt_peak": None if peak is None else round(float(peak["pct"]), 1)}
    (OUT / "greenland_status.json").write_text(json.dumps(status, indent=1))
    print(f"[Greenland] {status}")


if __name__ == "__main__":
    main()
