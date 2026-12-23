#!/usr/bin/env python3
"""
Arctic sea ice thickness and volume measured from space: CryoSat-2 and Sentinel-3 (radar, thick ice) merged with SMOS (thin ice).
Asked for on the forum, December 2026. Made by the Alfred Wegener Institute (AWI) for ESA.

One file holds seven days of measurements and is named after its first and last day; here a value carries the date of the middle day.
The files exist from mid October to mid April: over melting ice the method does not work.
Each run reads the new files of this winter (AWI's folder LATEST). The winters before were read once, one file a week:
    python ../scripts/thickness.py --history
Writes, in charts/thickness/:
  volume.csv            date, volume (1000 km3), mean thickness (m), ice area (million km2)
  normal.npz            the mean map of every week, over the winters 2010/11 to 2025/26 (made with --history)
  Thickness.png, Thickness anomaly.png
Volume = thickness x concentration x the area of a grid cell, added up. Run from inside charts/.
"""
import datetime as dt
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import navy
import xarray as xr

OUT = "thickness"
FTP = "ftp://ftp.awi.de/sea_ice/product/cryosat2_smos/v300/nh/"
AGENT = "ASIF-Charts/1.0 (https://freegrasss.github.io/asif-charts-demo/)"
INK, LAND = "#13293d", "#b9b4a8"
CELL = 12.5 * 12.5                                          # km2; the grid has cells of equal area
ROWS = COLS = slice(172, 692)                               # the part of the grid with sea ice in it: 3250 km to every side of the Pole
LANDFLAG, WATER = 1, 2                                     # as they really are in the files: the description in the files has the two the wrong way round
FIRST, LAST = 2010, 2025                                    # the winters (year they start in) of the mean map
WEEKS = [(dt.date(2001, 10, 18) + dt.timedelta(days=7 * k)) for k in range(26)]     # 18 October to 11 April
CREDIT = "Data: CryoSat-2, Sentinel-3 and SMOS, AWI/ESA (CS2SMOS v300). Chart: ASIF Charts"


def log(*a):
    print("[thickness]", *a, flush=True)


def curl(url, t=240, tries=3):
    for i in range(tries):
        r = subprocess.run(["curl", "-s", "-f", "-m", str(t), "-A", AGENT, "--retry", "2", url], capture_output=True)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        if r.returncode in (9, 78):                         # no such folder or file
            return b""
    return b""


def listing(folder):
    """The middle day of every file in a folder, with its name."""
    out = {}
    for line in curl(FTP + folder, 90).decode("utf-8", "replace").splitlines():
        name = line.split()[-1] if line.split() else ""
        m = re.search(r"_(\d{8})_(\d{8})_\w_v\d+_\d+_l4sit\.nc$", name)
        if m:
            a = dt.datetime.strptime(m[1], "%Y%m%d").date()
            out[a + dt.timedelta(days=3)] = folder + name
    return out


def read(path):
    """Thickness (m) and concentration (0 to 1) on the part of the grid that is used."""
    raw = curl(FTP + path)
    if len(raw) < 1e6:
        raise RuntimeError("not downloaded")
    with tempfile.NamedTemporaryFile(suffix=".nc") as f:
        f.write(raw); f.flush()
        with xr.open_dataset(f.name) as d:
            sit = d["sea_ice_thickness"].values[0]
            sic = d["sea_ice_concentration"].values[0]
            if np.nanmax(sic) > 1.5:
                sic = sic / 100
            lat, lon, flag = d["lat"].values, d["lon"].values, d["status_flag"].values[0]
    # a coast can look like ice to the satellite: the ice-free coasts of Norway, Scotland and the Faroes are left out (the Baltic stays)
    coast = (lon > -12) & (lon < 31) & (lat < 71.5) & ((lon < 10) | (lat > 66.2))
    sit = np.where(coast, np.nan, sit)
    ok = np.isfinite(sit) & np.isfinite(sic) & (sit > 0)
    area = float(np.sum(sic[ok]) * CELL / 1e6)
    volume = float(np.sum(sit[ok] * sic[ok]) * CELL / 1e6)  # m x km2 = 0.001 km3; in 1000 km3
    sit = np.where((flag == WATER) & (lat < 89) & ~np.isfinite(sit) | coast & (flag != LANDFLAG), 0, sit)      # open water is 0, land and the hole at the Pole stay empty
    return {"sit": sit[ROWS, COLS], "volume": round(volume, 3), "thickness": round(volume / area, 3), "area": round(area, 3), "land": flag[ROWS, COLS] == LANDFLAG}


def table():
    try:
        return pd.read_csv(f"{OUT}/volume.csv")
    except Exception:
        return pd.DataFrame(columns=["date", "volume", "thickness", "area"])


def write(rows, old):
    new = pd.DataFrame(rows, columns=["date", "volume", "thickness", "area"])
    t = pd.concat([x for x in (old, new) if len(x)]).drop_duplicates("date", keep="last").sort_values("date")
    t.to_csv(f"{OUT}/volume.csv", index=False)
    return t


def half(a):
    """Two by two cells to one: 25 km is enough for a mean map."""
    b = a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2)
    n = np.isfinite(b).sum((1, 3))
    return np.where(n > 1, np.nansum(b, (1, 3)) / np.maximum(n, 1), np.nan)


def history():
    todo = []
    with ThreadPoolExecutor(3) as pool:
        folders = [f"{y + (m < 7)}/{m:02d}/" for y in range(FIRST, LAST + 1) for m in (10, 11, 12, 1, 2, 3, 4)]
        found = {}
        for d in pool.map(listing, folders):
            found.update(d)
        log(len(found), "files from", min(found), "to", max(found))
        for y in range(FIRST, LAST + 1):
            for k, w in enumerate(WEEKS):
                day = dt.date(y + (w.year > 2001), w.month, w.day)
                near = [x for x in (day, day + dt.timedelta(1), day - dt.timedelta(1), day + dt.timedelta(2), day - dt.timedelta(2)) if x in found]
                if near:
                    todo.append((k, near[0], found[near[0]]))
        log(len(todo), "to read")
        shape = ((ROWS.stop - ROWS.start) // 2,) * 2
        total, count, rows = np.zeros((26, *shape)), np.zeros((26, *shape)), []

        def one(q):
            try:
                return q, read(q[2])
            except Exception as e:
                return q, e
        for i in range(0, len(todo), 30):
            for (k, day, path), r in pool.map(one, todo[i:i + 30]):
                if isinstance(r, Exception):
                    log(path, r); continue
                rows.append((day.isoformat(), r["volume"], r["thickness"], r["area"]))
                water = half(r["sit"])                        # open water counts as 0: a mean over all winters, also those without ice there
                total[k] += np.nan_to_num(water); count[k] += np.isfinite(water)
            write(rows, table())
            log(len(rows), "read, last", rows[-1])
    mean = np.where(count > 0, total / np.maximum(count, 1), np.nan)
    np.savez_compressed(f"{OUT}/normal.npz", mean=np.where(np.isfinite(mean), (mean * 100).round(), -1).astype(np.int16), count=count.astype(np.int8))
    log("mean map:", count.max((1, 2)))


def draw(field, land, title, name, cmap, norm, label, note, grey):          # grey: the map of the difference; otherwise thickness, in the colours of navy.py
    fig, ax = plt.subplots(figsize=(8.6, 9.0))
    fig.subplots_adjust(top=0.94, bottom=0.12, left=0.02, right=0.98)
    ax.set_facecolor("#eaf3f8" if grey else navy.SEA)
    ax.imshow(np.where(land, 1, np.nan), cmap=mcolors.ListedColormap([LAND if grey else navy.LAND]), interpolation="nearest", extent=(0, 1, 0, 1))
    im = ax.imshow(np.ma.masked_invalid(field), cmap=cmap, norm=norm, interpolation="nearest", extent=(0, 1, 0, 1))
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=INK, pad=10)
    bar = fig.add_axes([0.2, 0.085, 0.6, 0.016])
    ticks = norm.boundaries if grey else navy.TICKS
    c = fig.colorbar(im, cax=bar, orientation="horizontal", ticks=ticks)
    c.set_ticklabels([f"{x:+g}".replace("-", "\u2212") if grey else f"{x:g}" if x > .1 else "0" for x in ticks])
    c.set_label(label, fontsize=9, color=INK)
    fig.text(0.02, 0.012, note, fontsize=8, color=INK)
    fig.text(0.98, 0.012, CREDIT, ha="right", fontsize=7, style="italic", color=INK)
    fig.savefig(f"{OUT}/{name}", dpi=150, facecolor="white")
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    if "--history" in sys.argv:
        history()
    old = table()
    have = set(old["date"])
    files = listing("LATEST/")
    if not files:
        log("the server at AWI did not answer: everything stays as it was")
        return
    new = [d for d in sorted(files) if d.isoformat() not in have][-80:]
    rows, last = [], None
    for d in new or sorted(files)[-1:]:
        try:
            last = (d, read(files[d]))
            rows.append((d.isoformat(), last[1]["volume"], last[1]["thickness"], last[1]["area"]))
        except Exception as e:
            log(files[d], e)
    if last is None and files:                               # nothing new: draw the newest map again, so that a change in the drawing shows at once
        try:
            last = (max(files), read(files[max(files)]))
        except Exception as e:
            log("the newest map could not be read again:", e)
    t = write(rows, old)
    log(f"{len(new)} new days; {len(t)} in the table, to {t['date'].max()}: {t.iloc[-1].to_dict()}")
    if last is None:
        return
    day, r = last
    when = f"{day - dt.timedelta(days=3):%-d %b} to {day + dt.timedelta(days=3):%-d %b %Y}"
    draw(np.where(r["sit"] > .02, r["sit"], np.nan), r["land"], f"Sea ice thickness measured from space | {when}", "Thickness.png", navy.CMAP, navy.NORM,
         "Thickness of the ice, m", f"Mean {r['thickness']:.2f} m, volume {r['volume']:.1f} thousand km³", False)
    mean = usual(day)
    if mean is not None:
        now = half(r["sit"])
        diff = np.where((now > .05) | (mean > .05), now - mean, np.nan)
        steps = [-1.5, -1, -.75, -.5, -.25, -.1, .1, .25, .5, .75, 1, 1.5]
        draw(diff, r["land"], f"Thicker or thinner than usual | {when}", "Thickness anomaly.png", plt.get_cmap("RdBu", 13), mcolors.BoundaryNorm(steps, 13, extend="both"),
             f"Difference in m from the mean of this date, winters {FIRST}/{FIRST - 1999} to {LAST}/{LAST - 1999}", "Red: thinner. Blue: thicker", True)


def usual(day):
    """The mean map for a date, between the two nearest weeks."""
    try:
        with np.load(f"{OUT}/normal.npz") as z:
            m = z["mean"].astype(float)
    except Exception:
        return None
    m[m < 0] = np.nan
    k = (dt.date(2001 + (day.month < 7), day.month, min(day.day, 28 if day.month == 2 else 31)) - WEEKS[0]).days / 7
    if k < -1 or k > 26:
        return None
    k = min(max(k, 0), 24.999)
    a = int(k)
    return (m[a] * (a + 1 - k) + m[a + 1] * (k - a)) / 100


if __name__ == "__main__":
    main()
