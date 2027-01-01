"""Extra Arctic temperature charts for temperature.html.

Reads ERA5_Arctic_T2.csv (written by temperature.py) and, if present,
climate/ERA5_World_T2.csv (written by climate.py). Run from inside charts/,
after both. Writes:
  Arctic anomaly 1.png   daily anomaly over the last 365 days
  Arctic FDD 1.png       freezing degree days since 1 September
  Arctic yearly 1.png    yearly anomaly since 1940 (with the world, if available)
"""
import json
import datetime as dt
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TITLE, BG, GRID, RED, BLUE = "#13293d", "#eaf3f8", "#9fb7c6", "#e10600", "#2b6cb0"
CREDIT = "Data: ERA5 (Copernicus/ECMWF) via Climate Reanalyzer, University of Maine · Arctic = 66.5-90°N"


def long_table(path):
    """Wide table (day x year) to a daily series with real dates."""
    w = pd.read_csv(path)
    rows = []
    for col in w.columns[1:]:
        y = int(col)
        v = w[col].dropna()
        d = pd.to_datetime(f"{y}-01-01") + pd.to_timedelta(w.loc[v.index, "day"] - 1, unit="D")
        rows.append(pd.Series(v.values, index=d))
    s = pd.concat(rows).sort_index()
    return s[~s.index.duplicated()]


def style(ax, title):
    ax.set_facecolor(BG)
    ax.grid(True, ls="--", color=GRID, alpha=0.6)
    for sp in ax.spines.values():
        sp.set_color(GRID)
    ax.set_title(title, fontsize=13, fontweight="bold", color=TITLE, pad=12)


def credit(ax, text, y=-48):
    ax.annotate(text, xy=(1, 0), xycoords="axes fraction", xytext=(0, y),
                textcoords="offset points", ha="right", fontsize=8, style="italic", color=TITLE)


def climatology(s):
    base = s[(s.index.year >= 1991) & (s.index.year <= 2020)]
    clim = base.groupby(base.index.dayofyear).mean()
    return clim.rolling(15, center=True, min_periods=1).mean()


def anomaly_chart(s):
    clim = climatology(s)
    last = s.index.max()
    recent = s[s.index > last - pd.Timedelta(days=365)]
    an = recent - clim.reindex(recent.index.dayofyear).values
    fig, ax = plt.subplots(figsize=(12, 6))
    style(ax, f"Arctic air temperature compared with normal, last 365 days | As at {last:%d %b %Y}")
    ax.bar(an.index, an.values, width=1.0, color=np.where(an.values >= 0, RED, BLUE))
    ax.axhline(0, color=TITLE, lw=0.8)
    ax.set_ylabel("°C above / below the 1991-2020 average", color=TITLE)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
    ax.set_xlim(an.index.min() - pd.Timedelta(days=1), an.index.max() + pd.Timedelta(days=1))
    ax.text(0.01, 0.97, f"Average over these 365 days: {an.mean():+.1f} °C", transform=ax.transAxes,
            va="top", fontsize=10, color=TITLE, bbox=dict(facecolor="white", edgecolor="none", alpha=.8))
    credit(ax, CREDIT, -58)
    fig.savefig("Arctic anomaly 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return float(an.mean())


def fdd_chart(s):
    """Freezing degree days: each day adds how far the temperature is below 0 °C."""
    last = s.index.max()
    this = last.year if last.month >= 9 else last.year - 1  # season starts 1 September
    fdd = (-s).clip(lower=0)

    def season(y):
        part = fdd[(fdd.index >= f"{y}-09-01") & (fdd.index < f"{y + 1}-09-01")]
        return pd.Series(part.cumsum().values, index=(part.index - pd.Timestamp(f"{y}-09-01")).days)

    fig, ax = plt.subplots(figsize=(12, 7))
    style(ax, f"Arctic freezing degree days since 1 September | As at {last:%d %b %Y}")
    first = s.index.min().year + (1 if s.index.min().month > 9 else 0)
    every = pd.concat([season(y) for y in range(first, this)], axis=1)
    every = every[every.index < 365]
    ax.fill_between(every.index, every.min(axis=1), every.max(axis=1), color="#c7e3ef", lw=0, zorder=0, label=f"Range {first}/{str(first + 1)[-2:]}-{this - 1}/{str(this)[-2:]}")
    base = pd.concat([season(y) for y in range(1991, 2020)], axis=1)
    ax.plot(base.index, base.mean(axis=1), color="#3f5e78", lw=2.5, label="1991-2020 average")
    early = pd.concat([season(y) for y in range(1950, 1980)], axis=1).mean(axis=1)
    ax.plot(early.index, early.values, color="#9fb3c2", lw=2.2, label="1950-1979 average")
    colors = ["#6B5B95", "#9C4F6E", "#4A7A96", "#8C6E4A", "#3E7C5A", "#D9A441"]
    for i, y in enumerate(range(this - 6, this)):
        d = season(y)
        ax.plot(d.index, d.values, color=colors[i % len(colors)], lw=1.4, label=f"{y}/{str(y + 1)[-2:]}")
    cur = season(this)
    ax.plot(cur.index, cur.values, color=RED, lw=3.2, label=f"{this}/{str(this + 1)[-2:]}", zorder=10)
    ticks = pd.date_range(f"{this}-09-01", f"{this + 1}-06-01", freq="MS")
    ax.set_xticks((ticks - ticks[0]).days)
    ax.set_xticklabels([t.strftime("%b") for t in ticks])
    ax.set_xlim(0, (ticks[-1] - ticks[0]).days)
    ax.set_ylabel("Freezing degree days (°C × days below 0 °C)", color=TITLE)
    ax.legend(loc="upper left", fontsize=9, ncol=2, frameon=False)
    credit(ax, CREDIT + " · More freezing degree days = more cold to grow ice")
    fig.savefig("Arctic FDD 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    i = len(cur) - 1
    return {"season": f"{this}/{str(this + 1)[-2:]}", "fdd": round(float(cur.iloc[-1])),
            "avg": round(float(base.mean(axis=1).iloc[i])), "date": f"{last:%Y-%m-%d}"}


def yearly_chart(s, world):
    def yearly(x):
        a = x - climatology(x).reindex(x.index.dayofyear).values
        g = a.groupby(a.index.year)
        m = g.mean()
        n = g.count()
        return m[(n >= 360) | (m.index == x.index.max().year)]  # complete years, plus this year so far
    arc = yearly(s)
    now = arc.index.max()
    fig, ax = plt.subplots(figsize=(12, 6.5))
    style(ax, f"Arctic air temperature by year, compared with 1991-2020 | 1940-{arc.index.max()}")
    ax.bar(arc.index, arc.values, color=np.where(arc.values >= 0, RED, BLUE), width=0.8, label="Arctic (66.5-90°N)")
    ax.bar([now], [arc[now]], color="white", edgecolor=RED if arc[now] >= 0 else BLUE, hatch="///", width=0.8, label=f"{now} so far")
    if world is not None:
        wy = yearly(world)
        ax.plot(wy.index, wy.values, color=TITLE, lw=2.2, label="Whole world")
    ax.axhline(0, color=TITLE, lw=0.8)
    ax.set_ylabel("°C above / below the 1991-2020 average", color=TITLE)
    ax.legend(loc="upper left", frameon=False)
    credit(ax, CREDIT + " · The Arctic warms several times faster than the world as a whole", -40)
    fig.savefig("Arctic yearly 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    src = Path("ERA5_Arctic_T2.csv")
    if not src.exists():
        print("[temperature_more] ERA5_Arctic_T2.csv missing, skipped")
        return
    s = long_table(src)
    old = Path("Arctic_temperature_status.json")
    status = json.loads(old.read_text()) if old.exists() else {}      # a source that doesn't answer keeps its last number, with its own date (27 Dec 2026: the CO2 number was gone from the front page)
    for name, fn in [("anomaly_365", lambda: anomaly_chart(s)), ("fdd", lambda: fdd_chart(s))]:
        try:
            status[name] = fn()
        except Exception as e:
            print(f"[temperature_more] {name} failed, keeping the previous chart: {e}")
    try:
        w = Path("climate/ERA5_World_T2.csv")
        yearly_chart(s, long_table(w) if w.exists() else None)
    except Exception as e:
        print(f"[temperature_more] yearly failed, keeping the previous chart: {e}")
    Path("Arctic_temperature_status.json").write_text(json.dumps(status, indent=1))
    print(f"[temperature_more] {status}")


if __name__ == "__main__":
    main()
