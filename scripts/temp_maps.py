"""Where is it warmer or colder than normal? Maps for temperature.html.

Writes (run from inside charts/):
  temperature/Anomaly map week.png    the last 7 days compared with 1991-2020, land only (NOAA CPC weather stations, 0.5 degrees)
  temperature/Anomaly map month.png   the last complete month compared with 1951-1980, land and sea (NASA GISTEMP, 2 degrees)
  temperature/temp_maps_status.json

Both are drawn on the same polar map as the ice maps. The reanalyses that cover land, sea and ice every day and can be
downloaded freely (NCEP/NCAR, NCEP/DOE at NOAA PSL) stopped updating in early 2026, which is why the daily map is land only.
"""
import gzip
import json
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

import ice_maps

OUT = Path("temperature")
INK = "#13293d"
CPC = "https://psl.noaa.gov/thredds/dodsC/Datasets/cpc_global_temp/{name}"
GISTEMP = "https://data.giss.nasa.gov/pub/gistemp/gistemp1200_GHCNv4_ERSSTv5.nc.gz"


def cells(shape):
    """Latitude and longitude of every cell of the NSIDC 25 km grid (the reverse of the sum in ice_maps.buoy_map)."""
    row, col = np.mgrid[0:shape[0], 0:shape[1]]
    x, y = col * 25.0 - 3850 + 12.5, row * 25.0 - 5850 + 12.5
    r = np.hypot(x, y)
    lat = 90 - 2 * np.rad2deg(np.arctan(r / (6371.0 * (1 + np.sin(np.deg2rad(70))))))
    lon = (np.rad2deg(np.arctan2(x, y)) - 45) % 360
    return lat, lon


def on_grid(field, flat, flon, lat, lon):
    """Nearest value of a regular latitude-longitude field for every map cell."""
    i = np.abs(flat[:, None] - lat.ravel()[None, :]).argmin(axis=0)
    j = np.abs(((flon[:, None] - lon.ravel()[None, :]) + 180) % 360 - 180).argmin(axis=0)
    return field[i, j].reshape(lat.shape)


def draw(values, land, title, name, limit, credit, note, label):
    fig, ax = ice_maps.base_map(land, title)
    im = ax.imshow(np.ma.masked_invalid(values), cmap="RdBu_r", vmin=-limit, vmax=limit, interpolation="nearest", zorder=3)
    ax.contour(land.astype(float), levels=[0.5], colors=INK, linewidths=0.45, zorder=4)
    ax.set_xlim(0, land.shape[1]); ax.set_ylim(land.shape[0], 0)
    fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02, shrink=.7, extend="both").set_label(label, color=INK)
    ice_maps.OUT, old = OUT, ice_maps.OUT
    try:
        ice_maps.save(fig, name, credit, note)
    finally:
        ice_maps.OUT = old


def open_cpc(kind, year):
    return xr.open_dataset(CPC.format(name=f"{kind}.{year}.nc"))[kind].sel(lat=slice(90, 40))


def week(land, lat, lon, status):
    year = pd.Timestamp.utcnow().year
    parts = []
    for kind in ("tmax", "tmin"):
        try:
            a = open_cpc(kind, year)
        except Exception as e:                               # the first days of January: the file of the new year is not there yet
            print(f"[temp_maps] {kind}.{year}.nc: {str(e)[:70]}")
            a = None
        if a is None or a.sizes["time"] < 7:
            old = open_cpc(kind, year - 1).isel(time=slice(-7, None))
            a = old if a is None else xr.concat([old, a], dim="time")
        a = a.isel(time=slice(-7, None)).load()
        clim = None
        for ltm in (f"{kind}.day.ltm.1991-2020.nc", f"{kind}.day.1991-2020.ltm.nc"):
            try:
                c = xr.open_dataset(CPC.format(name=ltm), decode_times=False)[kind].sel(lat=slice(90, 40))
                doy = [min(int(pd.Timestamp(t).dayofyear), c.sizes["time"]) - 1 for t in a.time.values]
                clim = c.isel(time=doy).load()
                break
            except Exception as e:
                print(f"[temp_maps] {ltm}: {str(e)[:70]}")
        if clim is None:
            raise RuntimeError("no 1991-2020 normal found for the CPC temperatures")
        parts.append((a.values - clim.values, a))
    anom = np.nanmean((parts[0][0] + parts[1][0]) / 2, axis=0)
    a = parts[0][1]
    first, last = pd.Timestamp(a.time.values[0]), pd.Timestamp(a.time.values[-1])
    values = on_grid(anom, a.lat.values, a.lon.values, lat, lon)
    values[~land.astype(bool)] = np.nan
    draw(values, land, f"Warmer or colder than normal: the last 7 days | {first.day}{"" if first.month == last.month else f" {first:%b}"} to {last.day} {last:%b %Y}", "Anomaly map week.png", 12,
         "Data: NOAA CPC Global Unified Temperature, via NOAA PSL · Map: ASIF Charts",
         "Land only: this comes from weather stations. Compared with the same days in 1991-2020.", "°C warmer or colder than normal")
    arctic = values[(lat >= 66) & np.isfinite(values)]
    status["week"] = {"from": f"{first:%Y-%m-%d}", "to": f"{last:%Y-%m-%d}", "arctic_land": round(float(arctic.mean()), 1) if arctic.size else None}


def month(land, lat, lon, status):
    raw = ice_maps.fetch(GISTEMP)
    if raw[:2] == b"\x1f\x8b":                       # the file is gzipped; some servers in between unpack it already
        raw = gzip.decompress(raw)
    if raw[:3] not in (b"CDF", b"\x89HD"):
        raise RuntimeError(f"NASA did not send the data file (got {raw[:40]!r})")
    tmp = Path(tempfile.gettempdir()) / "gistemp.nc"
    tmp.write_bytes(raw)
    ds = xr.open_dataset(tmp, engine="netcdf4")
    t = ds["tempanomaly"]
    counts = t.sel(lat=slice(60, 90)).count(dim=("lat", "lon")).values
    k = int(np.where(counts > 0.5 * counts.max())[0][-1])           # the newest month that is (nearly) complete
    when = pd.Timestamp(str(t.time.values[k])[:10])
    field = t.isel(time=k).values
    values = on_grid(field, t.lat.values, t.lon.values, lat, lon)
    draw(values, land, f"Warmer or colder than normal: {when:%B %Y}", "Anomaly map month.png", 8,
         "Data: NASA GISTEMP v4 (GHCN v4 and ERSST v5, smoothed over 1,200 km) · Map: ASIF Charts",
         "Land and sea. Compared with the same month in 1951-1980, NASA's yardstick. Grey: no data.", "°C warmer or colder than 1951-1980")
    w = np.cos(np.deg2rad(t.lat.values))[:, None] * np.ones_like(field)
    north = (t.lat.values >= 66)[:, None] & np.isfinite(field)
    world = np.isfinite(field)
    status["month"] = {"month": f"{when:%Y-%m}", "arctic": round(float((field * w)[north].sum() / w[north].sum()), 2),
                       "world": round(float((field * w)[world].sum() / w[world].sum()), 2)}
    ds.close()


def main():
    OUT.mkdir(exist_ok=True)
    f = OUT / "temp_maps_status.json"
    status = json.loads(f.read_text()) if f.exists() else {}
    _, (_, land) = ice_maps.latest_nsidc()
    lat, lon = cells(land.shape)
    for name, job in (("week", week), ("month", month)):
        try:
            job(land, lat, lon, status)
        except Exception as e:
            print(f"[temp_maps] {name} failed, keeping the previous map: {e}")
    f.write_text(json.dumps(status, indent=1))
    print(f"[temp_maps] {status}")


if __name__ == "__main__":
    main()
