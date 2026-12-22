#!/usr/bin/env python3
"""Daily Arctic sea ice volume and a thickness map from the US Navy's global
ocean and sea ice model (ESPC-D V02: HYCOM + CICE), read over OPeNDAP.

Based on Freegrass's HYCOM map generator.

Keeps a growing table in volume/hycom_volume.csv (one row per day, 12:00 UTC) and
writes (run from the charts folder):
  volume/HYCOM volume.png         - daily volume, every year on top of each other
  volume/HYCOM thickness map.png  - ice thickness on the latest day

Volume = sum over grid cells north of 40N of thickness x concentration x cell area.
Each run adds at most MAX_NEW_DAYS missing days (set HYCOM_BACKFILL to a larger number
for the one-time history backfill).
"""
import datetime
import os
import pathlib
import time

import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

URL = "https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice"
OUT = pathlib.Path("volume")
BACKFILL = "HYCOM_BACKFILL" in os.environ
CSV = OUT / ("hycom_backfill.csv" if BACKFILL else "hycom_volume.csv")
OTHER = OUT / ("hycom_volume.csv" if BACKFILL else "hycom_backfill.csv")
STRIDE = 4            # use every 4th grid point for the volume sum (0.16 deg): plenty for a total
MAP_STRIDE = 2        # finer grid for the map
MAX_NEW_DAYS = int(os.environ.get("HYCOM_BACKFILL", "5"))
INK = "#13293d"
CURRENT = "#e10600"
COLORS = ["#9ccbe0", "#2f7ca3", "#7a5c99", "#4c7a9e"]
CREDIT = "Model: US Navy ESPC-D V02 (HYCOM + CICE), via HYCOM.org. Volume computed by ASIF Charts"
R = 6371.0

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def open_ds():
    for attempt in range(5):
        try:
            return xr.open_dataset(URL, decode_times=False)
        except Exception as e:
            print(f"[HYCOM] connect attempt {attempt + 1} failed: {str(e)[:100]}")
            time.sleep(30 * (attempt + 1))
    raise RuntimeError("HYCOM server not reachable")


def to_time(hours):
    return pd.Timestamp("2000-01-01") + pd.Timedelta(hours=float(hours))


def grab(ds, var, ti, i0, s):
    for attempt in range(4):
        try:
            return np.nan_to_num(ds[var].isel(time=ti, lat=slice(i0, None, s), lon=slice(None, None, s)).values)
        except Exception as e:
            print(f"[HYCOM] read attempt {attempt + 1} failed: {str(e)[:100]}")
            time.sleep(20)
    raise RuntimeError("read failed")


def cell_area(lat, lon):
    dlat = np.deg2rad(np.abs(np.gradient(lat)))
    dlon = np.deg2rad(np.abs(np.gradient(lon)).mean())
    return (R ** 2) * np.cos(np.deg2rad(lat))[:, None] * dlat[:, None] * dlon  # km²


def compute_day(ds, ti, i0, lat, lon):
    h = grab(ds, "sih", ti, i0, STRIDE)
    c = grab(ds, "sic", ti, i0, STRIDE)
    area = cell_area(lat[i0::STRIDE], lon[::STRIDE])
    return {
        "volume": (h * c * area / 1000).sum() / 1000,          # thousand km³
        "extent": (area * (c >= 0.15)).sum() / 1e6,             # million km²
        "area": (area * c).sum() / 1e6,
    }


def update_table(ds):
    times = ds["time"].values
    stamps = pd.DatetimeIndex([to_time(t) for t in times])
    noon = {}
    for i, s in enumerate(stamps):
        if s.hour == 12:
            noon[s.normalize()] = i
    lat, lon = ds.lat.values, ds.lon.values
    i0 = int(np.searchsorted(lat, 40))
    table = pd.read_csv(CSV, parse_dates=["date"]) if CSV.exists() else pd.DataFrame(columns=["date", "volume", "extent", "area"])
    other = pd.read_csv(OTHER, parse_dates=["date"]) if OTHER.exists() else table.iloc[0:0]
    have = set(pd.to_datetime(pd.concat([table["date"], other["date"]])).dt.normalize())
    todo = sorted(d for d in noon if d not in have)
    todo = todo[-MAX_NEW_DAYS:] if MAX_NEW_DAYS < 50 else todo[:MAX_NEW_DAYS]
    new = []
    for n, d in enumerate(todo):
        try:
            v = compute_day(ds, noon[d], i0, lat, lon)
            new.append({"date": d, **{k: round(float(x), 4) for k, x in v.items()}})
            if n % 25 == 0:
                print(f"[HYCOM] {d:%Y-%m-%d}: volume {v['volume']:.2f} thousand km³ ({n + 1}/{len(todo)})")
        except Exception as e:
            print(f"[HYCOM] {d:%Y-%m-%d} skipped: {e}")
        if new and n % 50 == 49:
            pd.concat([table, pd.DataFrame(new)]).drop_duplicates("date").sort_values("date").to_csv(CSV, index=False)
    if new:
        table = pd.concat([table, pd.DataFrame(new)]).drop_duplicates("date").sort_values("date")
        table.to_csv(CSV, index=False)
    print(f"[HYCOM] table has {len(table)} days, added {len(new)}")
    table = pd.concat([table, other]).drop_duplicates("date").sort_values("date")
    latest_i = len(times) - 1
    return table, latest_i, i0


def volume_chart(table):
    table = table.copy()
    table["date"] = pd.to_datetime(table["date"])
    table = table[table["volume"] > 0]
    base = datetime.datetime(2001, 1, 1)
    fig, ax = plt.subplots(figsize=(12, 6.5))
    years = sorted(table["date"].dt.year.unique())
    for i, y in enumerate(years):
        d = table[table["date"].dt.year == y]
        x = [base + datetime.timedelta(days=int(t.dayofyear) - 1) for t in d["date"]]
        last = y == years[-1]
        ax.plot(x, d["volume"], color=CURRENT if last else COLORS[i % len(COLORS)], lw=2.8 if last else 1.8, label=str(y))
    lastrow = table.iloc[-1]
    ax.set_title(f"Arctic sea ice volume, US Navy HYCOM/CICE model (1000 km³) | {lastrow['date']:%d-%b-%Y}: {lastrow['volume']:.2f}",
                 fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8"); ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.set_ylabel("Volume (1000 km³)", color=INK)
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_xlim(base, base + datetime.timedelta(days=364)); ax.set_ylim(bottom=0)
    ax.legend(loc="upper right", frameon=False)
    ax.annotate(CREDIT, xy=(1, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="right", va="top", annotation_clip=False, fontsize=8, style="italic", color=INK)
    ax.annotate("Model data, available since August 2024. Daily values at 12:00 UTC.", xy=(0, 0), xycoords="axes fraction", xytext=(0, -36), textcoords="offset points", ha="left", va="top", annotation_clip=False, fontsize=8, color=INK)
    fig.savefig(OUT / "HYCOM volume.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def thickness_map(ds, ti):
    lat, lon = ds.lat.values, ds.lon.values
    i0 = int(np.searchsorted(lat, 55))
    la, lo = lat[i0::MAP_STRIDE], lon[::MAP_STRIDE]
    h = ds["sih"].isel(time=ti, lat=slice(i0, None, MAP_STRIDE), lon=slice(None, None, MAP_STRIDE)).values
    c = ds["sic"].isel(time=ti, lat=slice(i0, None, MAP_STRIDE), lon=slice(None, None, MAP_STRIDE)).values
    LON, LAT = np.meshgrid(lo, la)
    r = 2 * R * np.tan(np.deg2rad(90 - LAT) / 2)
    a = np.deg2rad(LON + 45)  # rotate so Greenland/Canada sit at the bottom left, Siberia top right
    x, y = r * np.sin(a), -r * np.cos(a)
    land = np.isnan(c)  # the model has no concentration over land; open water is 0
    hv = np.where((np.nan_to_num(c) >= 0.15) & ~land, np.nan_to_num(h), np.nan)
    fig, ax = plt.subplots(figsize=(9, 9))
    ax.set_facecolor("#1d3d5c")
    ax.pcolormesh(x, y, np.where(land, 1, np.nan), cmap=mcolors.ListedColormap(["#c9c2b4"]), shading="auto")
    im = ax.pcolormesh(x, y, hv, cmap="viridis", vmin=0, vmax=4, shading="auto")
    lim = 3600
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, extend="max"); cb.set_label("Ice thickness (m)", color=INK)
    when = to_time(ds["time"].values[ti])
    ax.set_title(f"Arctic sea ice thickness, US Navy HYCOM/CICE model | {when:%d %b %Y %H:%M} UTC",
                 fontsize=12, fontweight="bold", color=INK, pad=10)
    fig.text(0.98, 0.02, CREDIT, ha="right", fontsize=7, style="italic", color=INK)
    fig.text(0.02, 0.02, "Dark blue: open water. Grey: land.", ha="left", fontsize=8, color=INK)
    fig.savefig(OUT / "HYCOM thickness map.png", dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    ds = open_ds()
    table, latest_i, _ = update_table(ds)
    if len(table):
        volume_chart(table)
        table.to_csv(OUT / "hycom_volume_all.csv", index=False)
    try:
        thickness_map(ds, latest_i)
        print("[HYCOM] thickness map saved")
    except Exception as e:
        print(f"[HYCOM] map failed: {e}")


if __name__ == "__main__":
    main()
