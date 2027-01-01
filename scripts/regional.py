#!/usr/bin/env python3
"""Regional sea ice extent and area per Arctic sea, from two sources:
- NSIDC Sea Ice Index regional daily data (G02135 v4)
- EUMETSAT OSI SAF Sea Ice Index v3 regional daily time series

Writes to regional/ (run from the charts folder):
  Regional overview.png           - every sea at a glance: this year vs the 2010s
  <Region> Extent.png / Area.png  - one chart per sea and measure
  regional_status.json            - latest values and ranking per sea (NSIDC)
  OSI ... and regional_status_osi.json - the same from OSI SAF
"""
import calendar
import datetime
import io
import json
import pathlib
import re
import urllib.request

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

URL = "https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/N_Sea_Ice_Index_Regional_Daily_Data_G02135_v4.0.xlsx"
UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
OUT = pathlib.Path("regional")
INK = "#13293d"
CURRENT = "#e10600"
RECENT = ["#7a5c99", "#4c7a9e", "#9e5c7a"]
DECADES = {1980: "#c7e3ef", 1990: "#9ccbe0", 2000: "#5fa8c8", 2010: "#2f7ca3"}
BASE = datetime.datetime(2000, 1, 1)  # leap year, matches the 366-row layout
NAMES = {
    "CanadianArchipelago": "Canadian Archipelago", "Central-Arctic": "Central Arctic", "East-Siberian": "East Siberian Sea",
    "Greenland": "Greenland Sea", "Hudson": "Hudson Bay", "St-Lawrence": "Gulf of St Lawrence", "Okhotsk": "Sea of Okhotsk",
    "Baffin": "Baffin Bay", "Barents": "Barents Sea", "Beaufort": "Beaufort Sea", "Bering": "Bering Sea",
    "Chukchi": "Chukchi Sea", "Kara": "Kara Sea", "Laptev": "Laptev Sea",
}

OSI_BASE = "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/"
OSI_REGIONS = {"baffin": "Baffin", "barents": "Barents", "beaufort": "Beaufort", "bering": "Bering", "canarch": "CanadianArchipelago",
               "centralarc": "Central-Arctic", "chukchi": "Chukchi", "ess": "East-Siberian", "greenland": "Greenland",
               "hudson": "Hudson", "kara": "Kara", "laptev": "Laptev", "lawrence": "St-Lawrence", "okhotsk": "Okhotsk"}
SOURCES = {"nsidc": {"prefix": "", "credit": "Data: NSIDC Sea Ice Index v4, regional daily data (5-day trailing averages)", "status": "regional_status.json"},
           "osi": {"prefix": "OSI ", "credit": "Data: EUMETSAT OSI SAF Sea Ice Index v3, regional daily data", "status": "regional_status_osi.json"}}

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def save_csv(data, tag):
    """All seas in one file for the downloads: a line a day, extent and area of every sea in km²."""
    try:
        cols = {}
        for region in sorted(data, key=lambda r: NAMES.get(r, r)):
            sea = re.sub(r"[^a-z]+", "_", NAMES.get(region, region).lower()).strip("_")
            for measure in ("Extent", "Area"):
                if measure not in data[region]:
                    continue
                s = data[region][measure].stack().dropna()
                days, vals = [], []
                for (doy, year), v in s.items():
                    d = BASE + datetime.timedelta(days=int(doy) - 1)
                    if d.month == 2 and d.day == 29 and not calendar.isleap(int(year)):
                        continue
                    days.append(f"{int(year)}-{d.month:02d}-{d.day:02d}")
                    vals.append(round(v * 1e6))
                cols[f"{sea}_{measure.lower()}_km2"] = pd.Series(vals, index=days)
        df = pd.DataFrame(cols).sort_index().astype("Int64")
        df.index.name = "date"
        df.to_csv(OUT / f"regional_seas_{tag}.csv")
    except Exception as e:
        print(f"[Regional] file for the downloads not written: {e}")


def load():
    req = urllib.request.Request(URL, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r:
        book = pd.read_excel(io.BytesIO(r.read()), sheet_name=None)
    data = {}
    for sheet, df in book.items():
        if "-" not in sheet:
            continue
        region, measure = sheet.rsplit("-", 2)[:2]
        years = [c for c in df.columns if str(c).isdigit()]
        tbl = df[years].apply(pd.to_numeric, errors="coerce") / 1e6  # million km²
        tbl.columns = [int(c) for c in years]
        tbl.index = range(1, len(tbl) + 1)  # day of (leap) year 1..366
        data.setdefault(region, {})[measure] = tbl
    save_csv(data, "nsidc_5day_average")
    return data


def load_osi():
    data, given = {}, {}
    for folder, region in OSI_REGIONS.items():
        for measure, q in (("Extent", "extent"), ("Area", "area")):
            url = f"{OSI_BASE}{folder}/ice_{q}_{folder}_sii-v3p0_daily.txt"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                    raw = r.read().decode()
            except Exception as e:
                print(f"[Regional OSI] {folder} {q} failed: {e}")
                continue
            rows = []
            for line in raw.splitlines():
                parts = line.split()
                if len(parts) >= 5 and not line.startswith("#"):
                    if float(parts[4]) < 0:
                        continue                         # -999: no measurement. Until 25 December 2026 it was read as "no ice" (151 days in 1984-1988)
                    y, m, d = int(parts[1]), int(parts[2]), int(parts[3])
                    doy = datetime.date(2000, m, d).timetuple().tm_yday  # leap-year calendar, 1..366
                    rows.append((y, doy, float(parts[4]) / 1e6))
            df = pd.DataFrame(rows, columns=["year", "doy", "v"])
            tbl = df.pivot_table(index="doy", columns="year", values="v").reindex(range(1, 367))
            given.setdefault(region, {})[measure] = tbl     # before short gaps are filled
            tbl = tbl.interpolate(limit=3, limit_area="inside")  # fill short gaps in the early record
            data.setdefault(region, {})[measure] = tbl
    if len(given) == len(OSI_REGIONS) and all(len(m) == 2 for m in given.values()):
        save_csv(given, "osisaf")
    return data


def latest(tbl):
    cur = max(c for c in tbl.columns if tbl[c].notna().any())
    s = tbl[cur].dropna()
    return cur, int(s.index[-1]), float(s.iloc[-1])


def style(ax, title, small=False):
    ax.set_title(title, fontsize=9 if small else 12, fontweight="bold", color=INK, pad=6 if small else 12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK, labelsize=7 if small else 10)


def xdates(days):
    return [BASE + datetime.timedelta(days=int(d) - 1) for d in days]


def region_chart(name, label, measure, tbl, src="nsidc"):
    cur, day, val = latest(tbl)
    fig, ax = plt.subplots(figsize=(12, 6.5))
    earlier = tbl[[y for y in tbl.columns if y < cur]]
    ax.fill_between(xdates(tbl.index), earlier.min(axis=1), earlier.max(axis=1), color="#c7e3ef", lw=0, zorder=0, label=f"Range {min(earlier.columns)}-{cur - 1}")
    for dec, col in DECADES.items():
        cols = [y for y in tbl.columns if dec <= y < dec + 10]
        if cols:
            ax.plot(xdates(tbl.index), tbl[cols].mean(axis=1), color=col, lw=2, label=f"{dec}s average")
    for i, y in enumerate((cur - 3, cur - 2, cur - 1)):
        if y in tbl:
            ax.plot(xdates(tbl.index), tbl[y], color=RECENT[i], lw=1.3, ls=":", label=str(y))
    ax.plot(xdates(tbl.index), tbl[cur], color=CURRENT, lw=2.8, label=str(cur))
    past = tbl[[y for y in tbl.columns if y < cur]].loc[day].dropna()
    full = past.max() - past.min() < 0.01 * max(past.max(), 0.01) and abs(val - past.max()) < 0.01 * max(past.max(), 0.01)
    rank = int((past < val - 0.0005).sum()) + 1
    d = BASE + datetime.timedelta(days=day - 1)
    verdict = "ice-covered, as every year on this date" if full else f"{'lowest' if rank == 1 else ordinal(rank) + ' lowest'} of {len(past) + 1} years"
    style(ax, f"{label} ({'OSI SAF' if src == 'osi' else 'NSIDC'}): sea ice {measure.lower()} (million km²) | {d:%d %b} {cur}: {val:.3f}, {verdict}")
    ax.set_ylabel(f"{measure} (million km²)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(BASE, BASE + datetime.timedelta(days=365))
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=8, frameon=False, fontsize=9)
    ax.annotate(SOURCES[src]["credit"], xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)
    fig.savefig(OUT / f"{SOURCES[src]['prefix']}{name} {measure}.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {"year": cur, "date": f"{d:%d %b}", "value": round(val, 3), "rank": None if full else rank, "years": len(past) + 1}


def overview(data, order, src="nsidc"):
    n = len(order)
    cols = 4
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(16, 3.3 * rows))
    for ax in axes.flat[n:]:
        ax.axis("off")
    cur_year = None
    for ax, (name, label) in zip(axes.flat, order):
        tbl = data[name]["Extent"]
        cur, day, val = latest(tbl)
        cur_year = cur
        cols10 = [y for y in tbl.columns if 2010 <= y < 2020]
        avg = tbl[cols10].mean(axis=1)
        x = xdates(tbl.index)
        ax.fill_between(x, tbl[[y for y in tbl.columns if y < cur]].min(axis=1), tbl[[y for y in tbl.columns if y < cur]].max(axis=1), color="#c7e3ef", lw=0)
        ax.plot(x, avg, color="#2f7ca3", lw=1.4)
        ax.plot(x, tbl[cur], color=CURRENT, lw=2)
        style(ax, label, small=True)
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.set_xlim(BASE, BASE + datetime.timedelta(days=365))
        ax.set_ylim(bottom=0)
    fig.suptitle(f"Arctic seas at a glance ({'OSI SAF' if src == 'osi' else 'NSIDC'}): sea ice extent (million km²). Red: {cur_year}, blue: 2010s average, "
                 f"shaded: range 1979-{cur_year - 1}", fontsize=13, fontweight="bold", color=INK, y=1.0)
    fig.text(0.99, -0.01, SOURCES[src]["credit"], ha="right", fontsize=8, style="italic", color=INK)
    fig.tight_layout()
    fig.savefig(OUT / f"Regional overview{' OSI' if src == 'osi' else ''}.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build(data, src):
    order = sorted(((r, NAMES.get(r, r)) for r in data if "Extent" in data[r]), key=lambda x: x[1])
    status = []
    for name, label in order:
        entry = {"id": name, "name": label}
        for measure in ("Extent", "Area"):
            if measure in data[name]:
                entry[measure.lower()] = region_chart(name, label, measure, data[name][measure], src)
        status.append(entry)
    overview(data, order, src)
    (OUT / SOURCES[src]["status"]).write_text(json.dumps(status, indent=1))
    print(f"[Regional {src}] {len(status)} seas, latest {status[0]['extent']['date']} {status[0]['extent']['year']}")


def main():
    OUT.mkdir(exist_ok=True)
    for src, loader in (("nsidc", load), ("osi", load_osi)):
        try:
            build(loader(), src)
        except Exception as e:
            print(f"[Regional {src}] failed: {e}")


if __name__ == "__main__":
    main()
