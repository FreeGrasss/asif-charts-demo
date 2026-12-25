"""Global sea ice (Arctic + Antarctic), for global.html.

Writes (run from inside charts/):
  global/Global extent.png        every year since 1979 (NSIDC, both hemispheres added up)
  global/Global area.png          every year since 1979 (OSI SAF, both hemispheres added up)
  global/Global anomaly.png       difference from normal since 1979, and which pole it comes from
  global/Global min and max.png   the smallest and largest global extent of every year
  global/global_status.json       for the page and the highlights
Uses the chart code of more_ice.py.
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

import more_ice

OUT = Path("global")
INK, BG, GRID, RED, BLUE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0"
OSI = "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/{h}/ice_{q}_{h}_sii-v3p0_daily.txt"
CREDIT = "Data: NSIDC Sea Ice Index v4, both hemispheres · Chart: ASIF Charts"


def style(ax):
    ax.set_facecolor(BG)
    ax.grid(True, ls="--", color=GRID, alpha=.6)
    for s in ax.spines.values():
        s.set_color(GRID)


def credit(ax, text, y=-40):
    ax.annotate(text, xy=(1, 0), xycoords="axes fraction", xytext=(0, y), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=INK)


def daily(s):
    d = s.resample("D").mean().interpolate(limit=3)
    return d[d.index >= "1979-01-01"]


def osi(h, q):
    rows = []
    for line in more_ice.fetch(OSI.format(h=h, q=q)).splitlines():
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


def anomaly(d):
    base = d[(d.index.year >= 1991) & (d.index.year <= 2020)]
    clim = base.groupby(base.index.dayofyear).mean().rolling(7, center=True, min_periods=1).mean()
    return (d - clim.reindex(d.index.dayofyear).values).dropna()


def anomaly_chart(n, s, status):
    an, as_ = anomaly(n), anomaly(s)
    both = pd.concat([an, as_], axis=1).dropna()
    g = both.sum(axis=1)
    fig, ax = plt.subplots(figsize=(12, 6.4))
    style(ax)
    ax.fill_between(g.index, g.values, 0, where=g.values >= 0, color=BLUE, alpha=.35, lw=0)
    ax.fill_between(g.index, g.values, 0, where=g.values < 0, color=RED, alpha=.35, lw=0)
    yr = lambda x: x.rolling(365, center=True, min_periods=200).mean()
    ax.plot(yr(both[0]), color="#2f7ca3", lw=2, label="Arctic, one-year average")
    ax.plot(yr(both[1]), color="#d98c1f", lw=2, label="Antarctic, one-year average")
    ax.plot(yr(g), color=INK, lw=2.6, label="Global, one-year average")
    ax.axhline(0, color=INK, lw=.8)
    ax.set_ylabel("Million km² more / less than the 1991-2020 average", color=INK)
    ax.set_title(f"Global sea ice extent compared with normal, since 1979 | {g.index[-1]:%d %b %Y}: {g.iloc[-1]:+.2f} million km²",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.legend(loc="lower left", fontsize=9, frameon=False)
    ax.text(0.01, 0.96, "Shaded: the global difference from normal, day by day.\nFor decades the Arctic's loss was partly hidden by a small gain in the Antarctic. Since 2016 both are below normal.",
            transform=ax.transAxes, fontsize=8.5, color=INK, va="top", bbox=dict(facecolor="white", edgecolor="none", alpha=.8, pad=2))
    credit(ax, CREDIT)
    fig.savefig(OUT / "Global anomaly.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    status.update(anomaly=round(float(g.iloc[-1]), 2), arctic_anomaly=round(float(both[0].iloc[-1]), 2),
                  antarctic_anomaly=round(float(both[1].iloc[-1]), 2))


def min_max_chart(g, status):
    d = g.rolling(5, center=True, min_periods=1).mean()
    last = d.index[-1]
    mins = d[d.index.month <= 3].groupby(lambda t: t.year).min()
    maxs = d[d.index.month >= 9].groupby(lambda t: t.year).max()
    mins = mins[[y for y in mins.index if y < last.year or last.month >= 4]]
    maxs = maxs[[y for y in maxs.index if y < last.year or (last.month == 12 and last.day >= 15)]]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.8))
    for ax, v, name, key in ((axes[0], mins, "Smallest of the year (February)", "last_min"), (axes[1], maxs, "Largest of the year (late October, November)", "last_max")):
        style(ax)
        low = v.idxmin()
        ax.bar(v.index, v.values, color=[RED if y == low else "#f0a8a2" if y == v.index[-1] else "#3f5e78" for y in v.index], width=.8)
        ax.set_ylim(v.min() * 0.9, v.max() + (v.max() - v.min() * 0.9) * .13)
        ax.legend(handles=[Patch(color=RED, label="Lowest")] + ([] if v.index[-1] == low else [Patch(color="#f0a8a2", label=f"Latest: {v.index[-1]}")]) + [Patch(color="#3f5e78", label="Other years")], loc="upper center", ncol=3, frameon=False, fontsize=9)
        rank = int((v < v.iloc[-1]).sum()) + 1
        ax.set_title(f"{name}\nlowest: {low} ({v[low]:.2f}) · latest: {v.index[-1]} ({v.iloc[-1]:.2f}, {more_ice_ordinal(rank)} lowest of {len(v)})",
                     fontsize=10.5, fontweight="bold", color=INK, pad=8)
        ax.set_ylabel("Million km²", color=INK)
        status[key] = {"year": int(v.index[-1]), "value": round(float(v.iloc[-1]), 2), "rank_low": rank}
    fig.suptitle("Global sea ice: the smallest and the largest extent of every year", fontsize=12.5, fontweight="bold", color=INK)
    credit(axes[1], CREDIT + " · 5-day averages", -34)
    fig.tight_layout()
    fig.savefig(OUT / "Global min and max.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def more_ice_ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def main():
    OUT.mkdir(exist_ok=True)
    more_ice.OUT = OUT
    status, years = {}, {}
    try:
        n, s = daily(more_ice.nsidc("north")), daily(more_ice.nsidc("south"))
        g = pd.concat([n, s], axis=1).dropna().sum(axis=1)
        more_ice.year_chart(g, "Global sea ice extent (Arctic + Antarctic)", CREDIT, "Global extent.png", "extent", years)
        status.update(years["extent"])
        status["arctic"], status["antarctic"] = round(float(n.iloc[-1]), 2), round(float(s.iloc[-1]), 2)
        for name, fn in (("anomaly", lambda: anomaly_chart(n, s, status)), ("min and max", lambda: min_max_chart(g, status))):
            try:
                fn()
            except Exception as e:
                print(f"[global_ice] {name} failed, keeping the previous chart: {e}")
    except Exception as e:
        print(f"[global_ice] extent failed, keeping the previous charts: {e}")
    try:
        a = pd.concat([daily(osi("nh", "area")), daily(osi("sh", "area"))], axis=1).dropna().sum(axis=1)
        more_ice.year_chart(a, "Global sea ice area (Arctic + Antarctic)", "Data: EUMETSAT OSI SAF Sea Ice Index v3, both hemispheres · Chart: ASIF Charts",
                            "Global area.png", "area", years)
        status["area"] = years["area"]
    except Exception as e:
        print(f"[global_ice] area failed, keeping the previous chart: {e}")
    if status:
        (OUT / "global_status.json").write_text(json.dumps(status, indent=1))
    print(f"[global_ice] {status}")


if __name__ == "__main__":
    main()
