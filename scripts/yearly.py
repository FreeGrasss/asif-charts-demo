"""Whole-year chart (1 Jan - 31 Dec) for every daily extent and area series.

Reads the history files that Freegrass's season scripts save in charts/
(NSIDC_Extent.csv, OSI_SAF_Area.csv, ...) and writes "<name> 5.png" next to
the season charts. Run from inside charts/, after the season scripts.
"""
import datetime as dt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

TITLE, BG, GRID, RED = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600"
DECADES = {"1980s": (1980, 1989, "#c9d6df"), "1990s": (1990, 1999, "#9fb3c2"),
           "2000s": (2000, 2009, "#6f8ba0"), "2010s": (2010, 2019, "#3f5e78")}
SERIES = [  # data file, chart file, label, credit
    ("NSIDC_Extent", "NSIDC Extent", "NSIDC Arctic sea ice extent", "Data: NSIDC Sea Ice Index v4"),
    ("NSIDC_Area", "NSIDC Area", "NSIDC Arctic sea ice area", "Data: NSIDC Sea Ice Index v4"),
    ("OSI_SAF_Extent", "OSI SAF Extent", "OSI SAF Arctic sea ice extent", "Data: EUMETSAT OSI SAF Sea Ice Index v3"),
    ("OSI_SAF_Area", "OSI SAF Area", "OSI SAF Arctic sea ice area", "Data: EUMETSAT OSI SAF Sea Ice Index v3"),
    ("JAXA_Extent", "JAXA Extent", "JAXA Arctic sea ice extent", "Data: JAXA / ADS-NIPR VISHOP"),
]


def on_2000(d):
    """Put every date on the same (leap) year so the years line up."""
    return pd.to_datetime({"year": 2000, "month": d.dt.month, "day": d.dt.day})


def chart(data_name, out_name, label, credit):
    src = Path(f"{data_name}.csv")
    if not src.exists():
        print(f"[yearly] {src} missing, skipped")
        return
    df = pd.read_csv(src)
    col = df.columns[1]
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date", col])
    df = df[df[col] > 0]
    df["val"] = df[col] / 1e6
    df["year"] = df["date"].dt.year
    df["x"] = on_2000(df["date"])
    last = df["date"].max()
    this, prev = last.year, last.year - 1

    fig, ax = plt.subplots(figsize=(12, 7.5))
    ax.set_facecolor(BG)

    # the shadow: lowest and highest value of every earlier year, day by day
    band = df[df["year"] < this].groupby("x")["val"].agg(["min", "max"]).sort_index()
    # the oldest satellite only measured every other day: widen over a week so the edge is smooth
    band["min"] = band["min"].rolling(7, center=True, min_periods=1).min()
    band["max"] = band["max"].rolling(7, center=True, min_periods=1).max()
    ax.fill_between(band.index, band["min"], band["max"], color=TITLE, alpha=0.09, lw=0, zorder=0)

    for name, (a, b, color) in DECADES.items():
        d = df[(df["year"] >= a) & (df["year"] <= b)]
        if d["year"].nunique() < 5:
            continue
        m = d.groupby("x")["val"].mean().rolling(5, center=True, min_periods=1).mean()
        ax.plot(m.index, m.values, color=color, lw=2.2, label=f"{name} average")

    # Lowest year on record at the yearly minimum (complete years only)
    full = df[(df["year"] < this) & (df["year"] > df["year"].min())]
    low_year = int(full.loc[full.groupby("year")["val"].idxmin()].sort_values("val").iloc[0]["year"])
    recent = list(range(this - 10, this))
    palette = ["#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf",
               "#9467bd", "#2ca02c", "#ff7f0e", "#d4a017", "#1f77b4"]
    years = ([low_year] if low_year not in recent else []) + recent
    for y in years:
        d = df[df["year"] == y].sort_values("x")
        if y == low_year:
            style = dict(color="#4b0082", ls=":", lw=2.2)
        else:
            style = dict(color=palette[recent.index(y)], ls="-", lw=2.0 if y == prev else 1.2)
        ax.plot(d["x"], d["val"], label=f"{y}" + (" (lowest minimum)" if y == low_year else ""), **style)

    cur = df[df["year"] == this].sort_values("x")
    ax.plot(cur["x"], cur["val"], color=RED, lw=3.2, label=str(this), zorder=10)
    if not cur.empty:
        ax.scatter([cur["x"].iloc[-1]], [cur["val"].iloc[-1]], color=RED, s=40, zorder=11)

    ax.set_xlim(dt.datetime(2000, 1, 1), dt.datetime(2000, 12, 31))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.grid(True, ls="--", color=GRID, alpha=0.6)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.set_ylabel("Million km²", color=TITLE)
    ax.set_title(f"{label}, whole year | As at {last:%d %b %Y}", fontsize=13,
                 fontweight="bold", color=TITLE, pad=12)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=8, fontsize=9, frameon=False)
    ax.annotate(f"{credit} · Decade averages smoothed over 5 days · Chart: ASIF Charts",
                xy=(1, 0), xycoords="axes fraction", xytext=(0, -104), textcoords="offset points",
                ha="right", fontsize=8, style="italic", color=TITLE)
    ax.annotate(f"Shaded: lowest to highest of every earlier year ({int(df['year'].min())}-{prev})",
                xy=(0, 0), xycoords="axes fraction", xytext=(0, -104), textcoords="offset points",
                ha="left", fontsize=8, color=TITLE)
    fig.savefig(f"{out_name} 5.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[yearly] {out_name} 5.png, latest {last:%Y-%m-%d}")


for s in SERIES:
    try:
        chart(*s)
    except Exception as e:  # never break the run
        print(f"[yearly] {s[1]} failed, keeping the previous chart: {e}")
