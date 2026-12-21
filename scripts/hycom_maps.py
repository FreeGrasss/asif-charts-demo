"""The classic HYCOM maps, back: thickness, drift and concentration from the US Navy's
ice-ocean model (ESPC-D V02: HYCOM + CICE), plus 30-day animations.

Based on Freegrass's hycom_map_generator.py (same source, same thickness colours),
without cartopy: the lat/lon grid is projected to a north polar view here.

Writes (run from inside charts/):
  hycom/HYCOM thickness.png       ice thickness, latest day
  hycom/HYCOM concentration.png   ice concentration, latest day
  hycom/HYCOM thickness <7 days | 30 days | 90 days | 1 year>.mp4 (+ .gif for the short ones), listed in hycom/animations.json
Daily fields are kept in hycom/days/ (cached between runs by the workflow, not in git).
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr

URL = "https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice"
OUT = Path("hycom")
DAYS = OUT / "days"
INK, OCEAN, LAND = "#13293d", "#1d3d5c", "#c9c2b4"
CREDIT = "Model: US Navy ESPC-D V02 (HYCOM + CICE) via HYCOM.org · Map: ASIF Charts, after Freegrass"
LAT0 = 45.0
STRIDE = 3          # every 3rd point: 0.12 x 0.24 degrees, plenty for a map
KEEP = 370          # days kept for the animations (a full year, filled in a few days per run)
R = 6371.0
LIM = 3700
THICK = plt.get_cmap("nipy_spectral_r")
# Finer steps where most of the ice is (0-2 m), coarser for the thick ice: the old Navy maps also used bands.
BOUNDS = [0, 0.1, 0.25, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0]
NORM = mcolors.BoundaryNorm(BOUNDS, THICK.N, extend="max")


def open_ds():
    for attempt in range(4):
        try:
            return xr.open_dataset(URL, decode_times=False)
        except Exception as e:
            print(f"[hycom_maps] connect attempt {attempt + 1}: {str(e)[:120]}")
            time.sleep(30 * (attempt + 1))
    raise RuntimeError("HYCOM server not reachable")


def when(ds, i):
    return pd.Timestamp("2000-01-01") + pd.Timedelta(hours=float(ds["time"].values[i]))


def noon_indices(ds, n):
    """Index of the 12:00 UTC field for each of the last n days that are not forecasts."""
    hours = ds["time"].values
    now = (pd.Timestamp.utcnow().tz_localize(None) - pd.Timestamp("2000-01-01")) / pd.Timedelta(hours=1)
    past = np.where(hours <= now)[0]
    out = {}
    for i in past[::-1]:
        t = when(ds, i)
        if t.hour == 12 and t.date() not in out:
            out[t.date()] = i
        if len(out) >= n:
            break
    return dict(sorted(out.items()))


def grab(ds, var, i, i0):
    for attempt in range(4):
        try:
            return ds[var].isel(time=i, lat=slice(i0, None, STRIDE), lon=slice(None, None, STRIDE)).values.astype(np.float32)
        except Exception as e:
            print(f"[hycom_maps] {var} attempt {attempt + 1}: {str(e)[:100]}")
            time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"could not read {var}")


def fetch_days(ds, budget):
    DAYS.mkdir(parents=True, exist_ok=True)
    lat = ds.lat.values
    i0 = int(np.searchsorted(lat, LAT0))
    np.save(DAYS / "lat.npy", lat[i0::STRIDE]); np.save(DAYS / "lon.npy", ds.lon.values[::STRIDE])
    want = noon_indices(ds, KEEP)
    started = time.time()
    for day, i in list(want.items())[::-1]:          # newest first, then further back in time
        f = DAYS / f"{day}.npz"
        if f.exists():
            continue
        if budget <= 0 or time.time() - started > 8 * 60:    # leave time to draw
            break
        budget -= 1
        t0 = time.time()
        np.savez_compressed(f, **{v: grab(ds, v, i, i0).astype(np.float16) for v in ("sih", "sic", "siu", "siv")})
        print(f"[hycom_maps] saved {day} in {time.time() - t0:.0f}s")
    for f in sorted(DAYS.glob("20*.npz"))[:-KEEP]:
        f.unlink()


def projection():
    lat, lon = np.load(DAYS / "lat.npy"), np.load(DAYS / "lon.npy")
    LON, LAT = np.meshgrid(lon, lat)
    r = 2 * R * np.tan(np.deg2rad(90 - LAT) / 2)
    a = np.deg2rad(LON + 45)    # Greenland and Canada bottom left, Siberia top right, as on the old Navy maps
    return r * np.sin(a), -r * np.cos(a), a


def canvas(title, size=(9, 8.4)):
    fig, ax = plt.subplots(figsize=size)
    ax.set_facecolor(OCEAN)
    ax.set_xlim(-LIM, LIM); ax.set_ylim(-LIM, LIM); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=INK, pad=10)
    return fig, ax


def draw_land(ax, x, y, c):
    ax.pcolormesh(x, y, np.where(np.isnan(c), 1, np.nan), cmap=mcolors.ListedColormap([LAND]), shading="auto", rasterized=True)


def thickness_frame(d, x, y, day, size=(9, 8.4), note=True):
    h, c = d["sih"].astype(float), d["sic"].astype(float)
    fig, ax = canvas(f"Sea ice thickness, US Navy HYCOM/CICE | {day:%d %b %Y}", size)
    draw_land(ax, x, y, c)
    im = ax.pcolormesh(x, y, np.where(np.nan_to_num(c) >= 0.15, h, np.nan), cmap=THICK, norm=NORM,
                       shading="auto", rasterized=True)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, shrink=.8, ticks=BOUNDS[:-1:2] + [5.0], spacing="uniform")
    cb.set_label("Ice thickness (m)", color=INK)
    fig.text(0.98, 0.015, CREDIT, ha="right", fontsize=7, style="italic", color=INK)
    if note:
        fig.text(0.02, 0.015, "Dark blue: open water. Grey: land.", ha="left", fontsize=8, color=INK)
    return fig


def drift_frame(d, x, y, a, day, size=(9, 9.6)):
    c = d["sic"].astype(float)
    u, v = d["siu"].astype(float), d["siv"].astype(float)
    ice = np.nan_to_num(c) >= 0.15
    vx, vy = u * np.cos(a) - v * np.sin(a), u * np.sin(a) + v * np.cos(a)
    speed = np.hypot(u, v) * 86.4   # km/day
    fig, ax = canvas(f"Sea ice drift, US Navy HYCOM/CICE | {day:%d %b %Y}", size)
    draw_land(ax, x, y, c)
    im = ax.pcolormesh(x, y, np.where(ice, speed, np.nan), cmap="YlOrRd", vmin=0, vmax=30, shading="auto", rasterized=True)
    s = 18
    xs, ys = x[::s, ::s], y[::s, ::s]
    m = ice[::s, ::s] & (np.abs(xs) < LIM) & (np.abs(ys) < LIM)
    n = np.hypot(vx, vy)[::s, ::s]
    ax.quiver(xs[m], ys[m], (vx[::s, ::s] / np.maximum(n, 1e-6))[m], (vy[::s, ::s] / np.maximum(n, 1e-6))[m],
              color=INK, scale=55, width=0.0022, headwidth=4, alpha=.8)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, shrink=.8, extend="max")
    cb.set_label("Ice drift speed (km per day)", color=INK)
    fig.text(0.98, 0.015, CREDIT, ha="right", fontsize=7, style="italic", color=INK)
    fig.text(0.02, 0.015, "Arrows: drift direction. Colour: speed.", ha="left", fontsize=8, color=INK)
    return fig


def concentration_frame(d, x, y, day):
    c = d["sic"].astype(float)
    fig, ax = canvas(f"Sea ice concentration, US Navy HYCOM/CICE | {day:%d %b %Y}")
    draw_land(ax, x, y, c)
    ice = mcolors.LinearSegmentedColormap.from_list("ice", ["#3a78a8", "#8fbfdc", "#dcecf5", "#ffffff"])
    im = ax.pcolormesh(x, y, np.where(np.nan_to_num(c) >= 0.15, c * 100, np.nan), cmap=ice, vmin=15, vmax=100,
                       shading="auto", rasterized=True)
    fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02, shrink=.8).set_label("Ice concentration (%)", color=INK)
    fig.text(0.98, 0.015, CREDIT, ha="right", fontsize=7, style="italic", color=INK)
    return fig


# name, days back, use every n-th day, also as GIF (for the forum)
PERIODS = [("7 days", 7, 1, True), ("30 days", 30, 1, True), ("90 days", 90, 2, False), ("1 year", 365, 5, False)]


def animate(files, x, y, a):
    """One animation per period that has enough days. The list goes to hycom/animations.json for the page."""
    made = []
    last = pd.Timestamp(files[-1].stem)
    for name, days, step, gif in PERIODS:
        chosen = [f for f in files if (last - pd.Timestamp(f.stem)).days < days][::-1][::step][::-1]
        span = (last - pd.Timestamp(chosen[0].stem)).days + 1
        if len(chosen) < 5 or (days > 30 and span < days * 0.4):      # not enough history collected yet
            continue
        tmp = OUT / "_frames"
        shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
        for k, f in enumerate(chosen):
            fig = thickness_frame(np.load(f), x, y, pd.Timestamp(f.stem), (7, 6.6), note=False)
            fig.savefig(tmp / f"{k:03d}.png", dpi=110, facecolor="white")
            plt.close(fig)
        base = OUT / f"HYCOM thickness {name}"
        rate = "4" if len(chosen) <= 31 else "8"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", rate, "-i", str(tmp / "%03d.png"),
                        "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", f"{base}.mp4"], check=True)
        if gif:   # complete frames, so forums show it right
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "4", "-i", str(tmp / "%03d.png"),
                            "-vf", "split[a][b];[a]palettegen=max_colors=128:reserve_transparent=0:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=none",
                            "-gifflags", "-offsetting-transdiff", "-loop", "0", f"{base}.gif"], check=True)
        shutil.rmtree(tmp, ignore_errors=True)
        made.append({"name": name, "video": f"{base.name}.mp4", "gif": f"{base.name}.gif" if gif else "",
                     "from": f"{pd.Timestamp(chosen[0].stem):%Y-%m-%d}", "to": f"{last:%Y-%m-%d}", "frames": len(chosen)})
        print(f"[hycom_maps] {base.name}: {len(chosen)} frames, {made[-1]['from']} to {made[-1]['to']}")
    (OUT / "animations.json").write_text(json.dumps(made, indent=1))


def main():
    OUT.mkdir(exist_ok=True)
    budget = int(os.environ.get("HYCOM_MAP_DAYS", "12"))   # new days to download per run
    try:
        ds = open_ds()
        fetch_days(ds, budget)
    except Exception as e:
        print(f"[hycom_maps] download failed, using the days we have: {e}")
    files = sorted(DAYS.glob("20*.npz"))
    if not files:
        print("[hycom_maps] no days available yet")
        return
    x, y, a = projection()
    d, day = np.load(files[-1]), pd.Timestamp(files[-1].stem)
    for name, make in [("HYCOM thickness.png", lambda: thickness_frame(d, x, y, day)),
                       ("HYCOM concentration.png", lambda: concentration_frame(d, x, y, day))]:
        try:
            fig = make()
            fig.savefig(OUT / name, dpi=140, bbox_inches="tight", facecolor="white")
            plt.close(fig)
        except Exception as e:
            print(f"[hycom_maps] {name} failed: {e}")
    if len(files) >= 5 and shutil.which("ffmpeg"):
        try:
            animate(files, x, y, a)
        except Exception as e:
            print(f"[hycom_maps] animations failed: {e}")
    print(f"[hycom_maps] latest {day:%Y-%m-%d}, {len(files)} days cached")


if __name__ == "__main__":
    main()
