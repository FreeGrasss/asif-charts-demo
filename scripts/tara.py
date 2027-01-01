#!/usr/bin/env python3
"""Charts for the Tara Polar Station page, from the buoys of the
Tara_Polaris_1_2026 expedition on the AWI/meereisportal buoy portal.

Writes to tara/ (run from the charts folder):
  Tara drift.png        - drift tracks of all expedition buoys
  Tara ice temp.png     - temperature along the thermistor chain (snow, ice, ocean)
  Tara air.png          - air temperature and pressure at the station
  Tara ocean.png        - ocean temperature and salinity at 10-75 m depth
  tara_status.json      - latest position and date per buoy
"""
import io
import json
import math
import pathlib
import re
import urllib.request
import zipfile

import matplotlib.colors as mcolors
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
EXPEDITION = "Tara_Polaris_1_2026"
PORTAL = ("https://data.meereisportal.de/relaunch/buoy.php?buoytype=all&region=n&buoystate=all"
          f"&expedition={EXPEDITION}&submit1=Aktualisieren&lang=en")
ZIP = "https://data.meereisportal.de/data/buoys/processed/{}_data.zip"
FALLBACK_BUOYS = ["2026O39", "2026T155"]
OUT = pathlib.Path("tara")
INK = "#13293d"
COLORS = ["#e10600", "#1b6ca8", "#2e9e5b", "#7a5c99", "#d98c1f"]
CREDIT = "Data: Alfred Wegener Institute / meereisportal.de, expedition Tara Polaris 1"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "Helvetica", "DejaVu Sans"]


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def find_buoys():
    try:
        html = fetch(PORTAL).decode("utf-8", "replace")
        found = sorted(set(re.findall(r"buoyname=(20\d\d[A-Z]\d+)", html)))
        if found:
            return found
    except Exception as e:
        print(f"[Tara] buoy list failed, using fallback: {e}")
    return FALLBACK_BUOYS


def load(buoy):
    z = zipfile.ZipFile(io.BytesIO(fetch(ZIP.format(buoy))))
    files = {}
    for name in z.namelist():
        if name.endswith(".csv"):
            df = pd.read_csv(z.open(name))
            df["time"] = pd.to_datetime(df["time"], errors="coerce")
            files[name.split("/")[-1]] = df.dropna(subset=["time"])
    return files


def pick(files, *keys, avoid=()):
    for name, df in files.items():
        if all(k in name for k in keys) and not any(a in name for a in avoid):
            return df
    return None


def style(ax, title):
    ax.set_title(title, fontsize=12, fontweight="bold", color=INK, pad=12)
    ax.set_facecolor("#eaf3f8")
    ax.grid(True, linestyle="--", alpha=0.5)
    for s in ax.spines.values():
        s.set_color("#9bbfd4")
    ax.tick_params(colors=INK)


def credit(fig):
    fig.text(0.99, -0.02, CREDIT, ha="right", va="top", fontsize=8, style="italic", color=INK)


def date_axis(ax):
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))


def polar_xy(lat, lon, lon0):
    """North polar stereographic coordinates in km, rotated so lon0 points down."""
    r = 2 * 6371 * np.tan(np.radians(90 - lat) / 2)
    a = np.radians(lon - lon0)
    return r * np.sin(a), -r * np.cos(a)


def drift_chart(tracks):
    lon0 = np.mean([t["df"]["lon"].iloc[-1] for t in tracks.values()])
    fig, ax = plt.subplots(figsize=(10, 7.5))
    style(ax, "Tara Polar Station: buoy drift since deployment")
    all_x, all_y = [], []
    for i, (buoy, tr) in enumerate(tracks.items()):
        t = tr["df"]
        x, y = polar_xy(t["lat"].values, t["lon"].values, lon0)
        c = COLORS[i % len(COLORS)]
        ax.plot(x, y, color=c, lw=1.8, label=f"{buoy} ({tr['kind']})")
        ax.plot(x[0], y[0], "o", color=c, ms=7, mfc="white")
        ax.plot(x[-1], y[-1], "o", color=c, ms=9)
        ax.annotate(f"{t['time'].iloc[0]:%d %b}", (x[0], y[0]), textcoords="offset points", xytext=(6, -12), fontsize=8, color=c)
        ax.annotate(f"{t['time'].iloc[-1]:%d %b}", (x[-1], y[-1]), textcoords="offset points", xytext=(6, 6), fontsize=9, color=c, fontweight="bold")
        all_x += list(x); all_y += list(y)
    pad = 60
    xmin, xmax, ymin, ymax = min(all_x) - pad, max(all_x) + pad, min(all_y) - pad, max(all_y) + pad
    if xmax - xmin < 1.35 * (ymax - ymin):  # a wide map, so the picture has no empty side
        mid, half = (xmin + xmax) / 2, 1.35 * (ymax - ymin) / 2; xmin, xmax = mid - half, mid + half
    # graticule
    for lat in np.arange(70, 90, 0.5):
        lons = np.linspace(lon0 - 40, lon0 + 40, 400)
        gx, gy = polar_xy(np.full_like(lons, lat), lons, lon0)
        ax.plot(gx, gy, color="#9bbfd4", lw=0.6, zorder=0)
        k = np.argmin(np.abs(gx - xmax + 15))
        if ymin < gy[k] < ymax:
            ax.text(xmax - 5, gy[k], f"{lat:.1f}°N", fontsize=7, color="#6b8aa0", ha="right", va="bottom")
    for lon in np.arange(round(lon0) - 40, round(lon0) + 41, 2):
        lats = np.linspace(75, 89.9, 200)
        gx, gy = polar_xy(lats, np.full_like(lats, lon), lon0)
        ax.plot(gx, gy, color="#9bbfd4", lw=0.6, zorder=0)
        k = np.argmin(np.abs(gy - ymin - 15))
        if xmin < gx[k] < xmax:
            ax.text(gx[k], ymin + 5, f"{lon % 360:.0f}°E", fontsize=7, color="#6b8aa0", ha="center", va="bottom")
    ax.set_xlim(xmin, xmax); ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.grid(False)
    ax.legend(loc="upper left", frameon=True, fontsize=9)
    ax.text(0.99, 0.99, "○ start   ● latest position\nNorth Pole is up", transform=ax.transAxes, fontsize=8, color=INK,
            ha="right", va="top", bbox=dict(facecolor="white", edgecolor="none", alpha=0.85))
    ax.text(1, -0.015, CREDIT, transform=ax.transAxes, ha="right", va="top", fontsize=8, style="italic", color=INK)
    fig.savefig(OUT / "Tara drift.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def ice_temp_chart(df, buoy):
    if "filter_flag_gps ()" in df:
        df = df[df["filter_flag_gps ()"] == 0]
    cols = [c for c in df.columns if re.match(r"T\d+ \(degC\)", c)]
    data = df[cols].to_numpy(dtype=float).T
    # Cut off the sensors deep in the water, which hardly change: keep everything down to
    # the last sensor that is clearly colder than seawater, plus a margin.
    cold = np.where(np.nanmin(data, axis=1) < -2.6)[0]
    keep = min(len(cols), (cold[-1] + 1 + 20) if len(cold) else len(cols))
    data, cols = data[:keep], cols[:keep]
    fig, ax = plt.subplots(figsize=(12, 6.5))
    style(ax, f"Tara Polar Station: temperature along the thermistor chain ({buoy})")
    t = mdates.date2num(df["time"])
    # AWI SIMBA-type buoys have a sensor every 2 cm along the chain (PANGAEA buoy metadata).
    depth_cm = np.arange(len(cols)) * 2
    im = ax.pcolormesh(t, depth_cm, data, cmap="RdYlBu_r", norm=mcolors.TwoSlopeNorm(vmin=-35, vcenter=-8, vmax=0), shading="nearest")
    ax.invert_yaxis()
    ax.set_ylabel("cm down the chain from the top sensor (2 cm between sensors)", color=INK)
    ax.xaxis_date(); date_axis(ax); ax.grid(False)
    cb = fig.colorbar(im, ax=ax, pad=0.01, ticks=[-35, -25, -15, -8, -6, -4, -2, 0]); cb.set_label("°C", color=INK)
    ax.annotate("Top: air and snow (cold, changing with the weather). Middle: the ice. Bottom: seawater at about -1.8 °C.\nThe boundary between ice and water sinking over time shows the ice growing thicker from below.", xy=(0, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="left", va="top", annotation_clip=False, fontsize=8, color=INK)
    credit(fig)
    fig.savefig(OUT / "Tara ice temp.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def air_chart(df, buoy):
    fig, ax = plt.subplots(figsize=(12, 5.5))
    style(ax, f"Tara Polar Station: air temperature and pressure ({buoy})")
    ax.plot(df["time"], df["air temperature (degC)"], color="#1b6ca8", lw=1.6, label="Air temperature (°C)")
    ax.set_ylabel("Air temperature (°C)", color="#1b6ca8")
    ax2 = ax.twinx()
    ax2.plot(df["time"], df["barometric pressure (hPa)"], color="#d98c1f", lw=1.2, alpha=0.8, label="Air pressure (hPa)")
    ax2.set_ylabel("Air pressure (hPa)", color="#d98c1f")
    date_axis(ax)
    last = df.iloc[-1]
    ax.annotate(f"Latest ({last['time']:%d %b %H:%M} UTC): {last['air temperature (degC)']:.1f} °C, {last['barometric pressure (hPa)']:.0f} hPa", xy=(0, 0), xycoords="axes fraction", xytext=(0, -52), textcoords="offset points", ha="left", va="top", annotation_clip=False, fontsize=9, color=INK)
    credit(fig)
    fig.savefig(OUT / "Tara air.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def ocean_chart(df, buoy):
    df = df.set_index("time").resample("6h").mean(numeric_only=True)
    depths = [10, 20, 50, 75]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    style(a1, f"Tara Polar Station: the ocean under the ice ({buoy})")
    style(a2, "")
    for i, d in enumerate(depths):
        c = ["#9ccbe0", "#5fa8c8", "#2f7ca3", "#13293d"][i]
        if f"temperature_at_{d}m (degC)" in df:
            a1.plot(df.index, df[f"temperature_at_{d}m (degC)"], color=c, lw=1.5, label=f"{d} m")
        if f"salinity_at_{d}m (psu)" in df:
            a2.plot(df.index, df[f"salinity_at_{d}m (psu)"], color=c, lw=1.5, label=f"{d} m")
    a1.set_ylabel("Temperature (°C)", color=INK)
    a2.set_ylabel("Salinity (psu)", color=INK)
    a1.legend(ncol=4, frameon=False, fontsize=9, loc="upper left")
    date_axis(a2)
    credit(fig)
    fig.savefig(OUT / "Tara ocean.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    tracks, status = {}, []
    for buoy in find_buoys():
        try:
            files = load(buoy)
        except Exception as e:
            print(f"[Tara] {buoy} failed: {e}")
            continue
        kind = {"O": "ocean CTD buoy", "T": "thermistor buoy", "S": "snow buoy", "I": "ice mass balance buoy", "R": "radiation station", "P": "position buoy"}.get(re.sub(r"\d", "", buoy)[:1], "buoy")
        pos = next((d for d in (pick(files, "proc"), pick(files, "TS")) if d is not None), next(iter(files.values())))
        pos = pos.dropna(subset=["latitude (deg)", "longitude (deg)"])
        track = pd.DataFrame({"time": pos["time"], "lat": pos["latitude (deg)"], "lon": pos["longitude (deg)"]})
        tracks[buoy] = {"df": pd.concat([track.iloc[::6], track.iloc[[-1]]]).drop_duplicates(), "kind": kind}
        last = pos.iloc[-1]
        status.append({"buoy": buoy, "type": kind, "time": f"{last['time']:%Y-%m-%d %H:%M}",
                       "lat": round(float(last["latitude (deg)"]), 2), "lon": round(float(last["longitude (deg)"]), 2)})
        temp = pick(files, "TEMP")
        if temp is not None:
            ice_temp_chart(temp, buoy)
        ts = pick(files, "TS")
        if ts is not None and "air temperature (degC)" in ts:
            air_chart(ts, buoy)
        ctd = pick(files, "proc")
        if ctd is not None and "salinity_at_10m (psu)" in ctd:
            ocean_chart(ctd, buoy)
        print(f"[Tara] {buoy} ({kind}): latest {status[-1]['time']}")
    if not status:
        print("[Tara] nothing could be read: the charts and the last positions stay as they are")
        return
    drift_chart(tracks)
    (OUT / "tara_status.json").write_text(json.dumps(status, indent=1))


if __name__ == "__main__":
    main()
