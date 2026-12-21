#!/usr/bin/env python3
"""PIOMAS Arctic sea ice volume charts for ASIF Charts.

Finds the latest daily PIOMAS volume file on the University of Washington
Polar Science Center data page and draws two charts:
  PIOMAS Volume 1.png  - daily volume per year (decade averages + recent years)
  PIOMAS Volume 2.png  - yearly maximum and minimum since 1979
"""
import datetime
import gzip
import io
import re
import urllib.parse
import urllib.request

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

DATA_PAGE = "https://psc.apl.uw.edu/research/projects/arctic-sea-ice-volume-anomaly/data/"
HEADERS = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}

INK = "#13293d"
DECADE_COLORS = {1980: "#c7e3ef", 1990: "#9ccbe0", 2000: "#5fa8c8", 2010: "#2f7ca3"}
RECENT_COLORS = ["#7a5c99", "#4c7a9e", "#9e5c7a"]
CURRENT_COLOR = "#e10600"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def find_daily_file():
    html = fetch(DATA_PAGE).decode("utf-8", "replace")
    links = re.findall(r'href="([^"]*PIOMAS\.vol\.daily[^"]*\.dat\.gz)"', html)
    if not links:
        raise RuntimeError("No PIOMAS daily volume file found on the data page")
    link = sorted(set(links))[-1]
    return urllib.parse.urljoin(DATA_PAGE, link)


def load():
    url = find_daily_file()
    print(f"[PIOMAS] Downloading {url}")
    raw = gzip.decompress(fetch(url)).decode("utf-8", "replace")
    df = pd.read_csv(io.StringIO(raw), sep=r"\s+", comment=None)
    df.columns = ["year", "day", "volume"][: len(df.columns)]
    df = df.apply(pd.to_numeric, errors="coerce").dropna()
    df["year"] = df["year"].astype(int)
    df["day"] = df["day"].astype(int)
    df["date"] = pd.to_datetime(df["year"].astype(str), format="%Y") + pd.to_timedelta(df["day"] - 1, unit="D")
    df.to_csv("PIOMAS_Volume.csv", index=False)
    return df


def style(ax, title):
    ax.set_title(title, fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK)


def chart_daily(df):
    last = df.iloc[-1]
    cur = int(last["year"])
    fig, ax = plt.subplots(figsize=(12, 7))
    base = datetime.datetime(2001, 1, 1)
    to_x = lambda d: [base + datetime.timedelta(days=int(v) - 1) for v in d]

    past = df[(df.year < cur) & (df.day <= 365)].groupby("day")["volume"].agg(["min", "max"])
    ax.fill_between(to_x(past.index), past["min"], past["max"], color="#c7e3ef", lw=0, zorder=0, label=f"Range {int(df.year.min())}-{cur - 1}")

    for dec, col in DECADE_COLORS.items():
        sub = df[(df.year >= dec) & (df.year < dec + 10) & (df.year < cur)]
        if sub.empty:
            continue
        avg = sub[sub.day <= 365].groupby("day")["volume"].mean()
        ax.plot(to_x(avg.index), avg.values, color=col, lw=2.2, label=f"{dec}s average")

    for i, y in enumerate([cur - 3, cur - 2, cur - 1]):
        sub = df[(df.year == y) & (df.day <= 365)]
        if not sub.empty:
            ax.plot(to_x(sub.day), sub.volume, color=RECENT_COLORS[i], lw=1.5, ls=":", label=str(y))

    sub = df[df.year == cur]
    ax.plot(to_x(sub.day), sub.volume, color=CURRENT_COLOR, lw=3, label=str(cur))

    style(ax, f"PIOMAS Arctic Sea Ice Volume (1000 km³) | Latest: {last['date']:%d-%b-%Y}, {last['volume']:.2f}")
    ax.set_ylabel("Volume (1000 km³)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(base, base + datetime.timedelta(days=364))
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=8, frameon=False, fontsize=9)
    ax.annotate("Data: PIOMAS, UW Polar Science Center", xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)
    fig.savefig("PIOMAS Volume 1.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def chart_yearly(df):
    full = df.groupby("year").filter(lambda g: g.day.max() >= 360)
    yearly = full.groupby("year")["volume"].agg(["max", "min"])
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(yearly.index, yearly["max"], "o-", color="#2f7ca3", lw=2, ms=4, label="Yearly maximum (spring)")
    ax.plot(yearly.index, yearly["min"], "o-", color=CURRENT_COLOR, lw=2, ms=4, label="Yearly minimum (September)")
    style(ax, f"PIOMAS Arctic Sea Ice Volume: yearly maximum and minimum, 1979-{yearly.index.max()}")
    ax.set_ylabel("Volume (1000 km³)", color=INK)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False)
    ax.annotate("Data: PIOMAS, UW Polar Science Center", xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)
    fig.savefig("PIOMAS Volume 2.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    df = load()
    print(f"[PIOMAS] Latest day in data: {df.iloc[-1]['date']:%Y-%m-%d}")
    chart_daily(df)
    chart_yearly(df)
    print("[PIOMAS] Charts saved.")


if __name__ == "__main__":
    main()
