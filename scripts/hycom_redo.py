#!/usr/bin/env python3
"""Daily Arctic sea ice volume from the US Navy's global
ocean and sea ice model (ESPC-D V02: HYCOM + CICE), read over OPeNDAP.

Based on Freegrass's HYCOM map generator.

Keeps a growing table in volume/hycom_volume.csv (one row per day, 12:00 UTC); volume/hycom_volume_all.csv
is that table with the backfill. Run from the charts folder. The chart is drawn in the page (volume.html), the map is hycom.js.

Volume = sum over grid cells north of 40N of thickness x cell area. The thickness in these files is the mean over the whole cell, open water
included. Until 24 December 2026 this script multiplied by the concentration as well, which counted the open water twice.
Each run adds at most MAX_NEW_DAYS missing days (set HYCOM_BACKFILL to a larger number
for the one-time history backfill).
"""
import datetime
import os
import pathlib
import sys
import time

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
        "volume": (h * area / 1000).sum() / 1000,              # thousand km³; not times c: h is already the mean over the cell, open water included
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


def redo(minutes):
    """Once, on 24 December 2026: the volume of every day again without the concentration, in volume/hycom_fixed.csv. Run it until it says complete, then: --swap"""
    f, end = OUT / "hycom_fixed.csv", time.time() + minutes * 60; got = pd.read_csv(f, parse_dates=["date"]).set_index("date")["volume"].to_dict() if f.exists() else {}
    want = pd.concat([pd.read_csv(q, parse_dates=["date"]) for q in (CSV, OTHER)])["date"]; ds = open_ds(); at = {to_time(t).round("h"): i for i, t in enumerate(ds["time"].values)}; lat, lon = ds.lat.values, ds.lon.values; i0 = int(np.searchsorted(lat, 40)); area = cell_area(lat[i0::STRIDE], lon[::STRIDE])
    for d in sorted(set(want) - set(got), reverse=True):
        if time.time() > end:
            break
        try:
            h = grab(ds, "sih", at[d + pd.Timedelta(hours=12)], i0, STRIDE)
            if h.min() < -.01 or h.max() > 60:
                raise ValueError(f"rubbish, up to {h.max():.3g}")
            got[d] = round(float((h * area).sum() / 1e6), 4)
        except Exception as e:
            print(f"[HYCOM] {d:%Y-%m-%d}: {e!r}"[:160], flush=True)
            try:
                ds = open_ds()
            except RuntimeError:
                break
        if len(got) % 20 == 0:
            pd.Series(got, name="volume").rename_axis("date").sort_index().to_csv(f, date_format="%Y-%m-%d"); print(f"[HYCOM] {len(got)} days, {d:%Y-%m-%d}: {got.get(d)}", flush=True)
    pd.Series(got, name="volume").rename_axis("date").sort_index().to_csv(f, date_format="%Y-%m-%d"); print("[HYCOM]", "complete" if not set(want) - set(got) else f"{len(set(want) - set(got))} days to go")


def main():
    OUT.mkdir(exist_ok=True)
    ds = open_ds()
    table, latest_i, _ = update_table(ds)
    if len(table):
        table.to_csv(OUT / "hycom_volume_all.csv", index=False)


if __name__ == "__main__":
    redo(float(sys.argv[2])) if "--redo" in sys.argv else main()
