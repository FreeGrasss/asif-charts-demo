"""Antarctic sea ice, for antarctica.html.

Writes (run from inside charts/):
  antarctic/Antarctic extent.png          every year since 1979 (NSIDC)
  antarctic/Antarctic area.png            every year since 1979 (OSI SAF)
  antarctic/Antarctic anomaly.png         difference from normal, every day since 1979
  antarctic/Antarctic min and max.png     the February minimum and September maximum of every year
  antarctic/Antarctic concentration.png, Antarctic change 7 days.png, Antarctic vs last year.png   (maps)
  antarctic/antarctic_status.json         for the page and the highlights
Uses the chart and map code of more_ice.py and ice_maps.py.
"""
import datetime as dt
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd

import ice_maps
import more_ice

OUT = Path("antarctic")
INK, BG, GRID, RED, BLUE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0"
OSI = "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/sh/ice_{q}_sh_sii-v3p0_daily.txt"
CREDIT = "Data: NSIDC Sea Ice Index v4 (Southern Hemisphere) · Chart: ASIF Charts"


def style(ax):
    ax.set_facecolor(BG)
    ax.grid(True, ls="--", color=GRID, alpha=.6)
    for s in ax.spines.values():
        s.set_color(GRID)


def credit(ax, text, y=-40):
    ax.annotate(text, xy=(1, 0), xycoords="axes fraction", xytext=(0, y), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=INK)


def osi(q):
    rows = []
    for line in more_ice.fetch(OSI.format(q=q)).splitlines():
        p = line.split()
        if len(p) >= 5 and not line.startswith("#"):
            try:
                v = float(p[4])
                if v > 0:
                    rows.append((dt.date(int(p[1]), int(p[2]), int(p[3])), v / 1e6))
            except ValueError:
                continue
    s = pd.Series(dict(rows)).sort_index()
    s.index = pd.to_datetime(s.index)
    return s


def anomaly_chart(s, status):
    d = s.resample("D").mean().interpolate(limit=3)
    d = d[d.index >= "1979-01-01"]
    base = d[(d.index.year >= 1991) & (d.index.year <= 2020)]
    clim = base.groupby(base.index.dayofyear).mean().rolling(7, center=True, min_periods=1).mean()
    an = (d - clim.reindex(d.index.dayofyear).values).dropna()
    fig, ax = plt.subplots(figsize=(12, 6.2))
    style(ax)
    ax.fill_between(an.index, an.values, 0, where=an.values >= 0, color=BLUE, alpha=.8, lw=0)
    ax.fill_between(an.index, an.values, 0, where=an.values < 0, color=RED, alpha=.8, lw=0)
    ax.plot(an.rolling(365, center=True, min_periods=200).mean(), color=INK, lw=1.8, label="One-year average")
    ax.axhline(0, color=INK, lw=.8)
    ax.set_ylabel("Million km² more / less than the 1991-2020 average", color=INK)
    ax.set_title(f"Antarctic sea ice extent compared with normal, since 1979 | {an.index[-1]:%d %b %Y}: {an.iloc[-1]:+.2f} million km²",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="lower left", fontsize=9, frameon=False)
    ax.text(0.01, 0.96, "Blue: more ice than normal for the date. Red: less. Until 2015 the ice slowly grew; since 2016 it has mostly been far below normal.",
            transform=ax.transAxes, fontsize=8.5, color=INK, va="top", bbox=dict(facecolor="white", edgecolor="none", alpha=.8, pad=2))
    credit(ax, CREDIT)
    fig.savefig(OUT / "Antarctic anomaly.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    week = d.iloc[-1] - d.iloc[-8] if len(d) > 8 else np.nan
    status["anomaly"] = round(float(an.iloc[-1]), 2)
    status["change_7_days"] = round(float(week), 2)


def min_max_chart(s, status):
    d = s.resample("D").mean().interpolate(limit=3).rolling(5, center=True, min_periods=1).mean()
    d = d[d.index >= "1979-01-01"]
    last = d.index[-1]
    mins = d[d.index.month <= 4].groupby(lambda t: t.year).min()
    maxs = d[(d.index.month >= 8) & (d.index.month <= 11)].groupby(lambda t: t.year).max()
    # only finished seasons: the minimum is in by May, the maximum by December
    mins = mins[[y for y in mins.index if y < last.year or last.month >= 5]]
    maxs = maxs[[y for y in maxs.index if y < last.year or last.month >= 12]]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8))
    for ax, v, name in ((axes[0], mins, "Summer minimum (February)"), (axes[1], maxs, "Winter maximum (September)")):
        style(ax)
        low = v.idxmin()
        ax.bar(v.index, v.values, color=[RED if y == low else "#f0a8a2" if y == v.index[-1] else "#3f5e78" for y in v.index], width=.8)
        ax.set_ylim(v.min() * 0.82, v.max() + (v.max() - v.min() * 0.82) * .13)
        ax.legend(handles=[Patch(color=RED, label="Lowest")] + ([] if v.index[-1] == low else [Patch(color="#f0a8a2", label=f"Latest: {v.index[-1]}")]) + [Patch(color="#3f5e78", label="Other years")], loc="upper center", ncol=3, frameon=False, fontsize=9)
        ax.set_title(f"{name}\nlowest: {low} ({v[low]:.2f}) · latest: {v.index[-1]} ({v.iloc[-1]:.2f}, "
                     f"{more_ordinal(int((v < v.iloc[-1]).sum()) + 1)} lowest of {len(v)})",
                     fontsize=10.5, fontweight="bold", color=INK, pad=8)
        ax.set_ylabel("Million km²", color=INK)
    fig.suptitle("Antarctic sea ice: the smallest and the largest extent of every year", fontsize=12.5, fontweight="bold", color=INK)
    credit(axes[1], CREDIT + " · 5-day averages", -34)
    fig.tight_layout()
    fig.savefig(OUT / "Antarctic min and max.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    status["last_min"] = {"year": int(mins.index[-1]), "value": round(float(mins.iloc[-1]), 2), "rank_low": int((mins < mins.iloc[-1]).sum()) + 1}
    status["last_max"] = {"year": int(maxs.index[-1]), "value": round(float(maxs.iloc[-1]), 2), "rank_low": int((maxs < maxs.iloc[-1]).sum()) + 1}
    status["record_min"] = {"year": int(mins.idxmin()), "value": round(float(mins.min()), 2)}


def more_ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def main():
    OUT.mkdir(exist_ok=True)
    more_ice.OUT = OUT
    ice_maps.OUT = OUT
    ice_maps.CACHE = OUT
    status, years = {}, {}
    try:
        s = more_ice.nsidc("south")
        more_ice.year_chart(s, "Antarctic sea ice extent", CREDIT, "Antarctic extent.png", "extent", years)
        status.update(years["extent"])
        for name, fn in (("anomaly", anomaly_chart), ("min and max", min_max_chart)):
            try:
                fn(s, status)
            except Exception as e:
                print(f"[antarctic] {name} failed, keeping the previous chart: {e}")
    except Exception as e:
        print(f"[antarctic] NSIDC extent failed, keeping the previous charts: {e}")
    try:
        more_ice.year_chart(osi("area"), "Antarctic sea ice area", "Data: EUMETSAT OSI SAF Sea Ice Index v3 (Southern Hemisphere) · Chart: ASIF Charts",
                            "Antarctic area.png", "area", years)
        status["area"] = years["area"]
    except Exception as e:
        print(f"[antarctic] OSI SAF area failed, keeping the previous chart: {e}")
    try:
        maps = {}
        ice_maps.nsidc_maps(maps, "south")
        status["maps"] = maps.get("nsidc_south")
    except Exception as e:
        print(f"[antarctic] maps failed, keeping the previous maps: {e}")
    if status:
        (OUT / "antarctic_status.json").write_text(json.dumps(status, indent=1))
    print(f"[antarctic] {status}")


if __name__ == "__main__":
    main()
