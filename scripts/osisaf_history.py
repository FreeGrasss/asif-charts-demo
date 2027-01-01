#!/usr/bin/env python3
"""OSI SAF's own daily maps of sea ice concentration since 1978, counted with the five masks of masks.py. One time, by hand: workflow "OSI SAF history (by hand)".

From OSI SAF's FTP server, the place its product pages point to (CC BY 4.0, EUMETSAT OSI SAF), one file after the other over one connection:
  1978 to 2020  climate data record OSI-450-a1  /reprocessed/ice/conc/v3p1
  2021 to 2024  its extension OSI-430-a         /reprocessed/ice/conc-cont-reproc/v3p0
  from 2025     OSI-438 (AMSR2)                 /reprocessed/ice/conc-cont-reproc-amsr/v3p0 (OSI-430-a stopped in October 2025)
25 km on an equal-area grid: every cell is 625 km2. A cell takes the sea of the cell of data/masks/masks25.npz it lies in; along the coast of the nearest sea.
A day with less than 97% of its sea cells filled in is left out, never counted as no ice.

Usage: python osisaf_history.py <folder> <first year> <last year>. Writes <folder>/years/<year>.json ({day: {mask: [extent, area, extent, ...]}}, thousand km2) and
<folder>/maps/osisaf_<year>.npz: the maps themselves in half percents (0 to 200, 255 = land or nothing), for the release "osisaf-maps", so nobody has to fetch them again."""
import datetime as dt
import ftplib
import io
import json
import re
import sys
import time
from pathlib import Path

import netCDF4
import numpy as np
from scipy.ndimage import distance_transform_edt

M = np.load(Path(__file__).resolve().parent.parent / "data/masks/masks25.npz")
KEYS = [k for k in M.files if k not in ("cell", "sea")]
E = .081816153


def seas(lat, lon):
    """{mask: sea of every cell} for cells given by latitude and longitude."""
    p, l = np.radians(lat), np.radians(lon + 45); s = E * np.sin(p); t = np.tan(np.pi / 4 - p / 2) / ((1 - s) / (1 + s)) ** (E / 2)
    p0 = np.radians(70.); s0 = E * np.sin(p0); t0 = np.tan(np.pi / 4 - p0 / 2) / ((1 - s0) / (1 + s0)) ** (E / 2); m0 = np.cos(p0) / np.sqrt(1 - s0 ** 2)
    q = 6378137. * m0 * t / t0; x, y = q * np.sin(l), -q * np.cos(l); c, w = np.floor((x + 3850000) / 25000).astype(int), np.floor((5850000 - y) / 25000).astype(int)
    sea = M["sea"].astype(bool); h, b = sea.shape; ok = (c >= 0) & (c < b) & (w >= 0) & (w < h) & (lat > 25); d, near = distance_transform_edt(~sea, return_indices=True); out = {}
    for k in KEYS:
        full = np.where(d <= 3, M[k][near[0], near[1]], 0); v = np.zeros(lat.shape, np.uint8); v[ok] = full[w[ok], c[ok]]; out[k] = v
    return out


class Server:
    def __init__(self): self.f = None

    def ask(self, what):
        for n in range(6):
            try:
                if not self.f: self.f = ftplib.FTP("osisaf.met.no", timeout=90); self.f.login("anonymous", "asif-charts"); self.f.voidcmd("TYPE I")
                return what(self.f)
            except ftplib.error_perm as e:
                if str(e).startswith("550"): return None                      # there is no such folder
                err = e
            except (OSError, EOFError, ftplib.Error) as e: err = e
            print("[osisaf] again:", err, flush=True); self.f = None; time.sleep(20 * (n + 1))
        raise SystemExit("[osisaf] the server does not answer")

    def names(self, folder): return self.ask(lambda f: [x.rsplit("/", 1)[-1] for x in f.nlst(folder)]) or []

    def file(self, path):
        def go(f): b = io.BytesIO(); f.retrbinary("RETR " + path, b.write); return b.getvalue()
        return self.ask(go)


def base(y): return "/reprocessed/ice/" + ("conc/v3p1" if y <= 2020 else "conc-cont-reproc/v3p0" if y <= 2024 else "conc-cont-reproc-amsr/v3p0")


SEA = {}


def count(data):
    with netCDF4.Dataset("day.nc", memory=data) as d:
        ice = np.ma.filled(d["ice_conc"][0].astype(float), np.nan) / 100; land = (np.ma.filled(d["status_flag"][0], 0) & 1).astype(bool)
        if not SEA: SEA.update(seas(np.asarray(d["lat"][:]), np.asarray(d["lon"][:])))
    ice[(ice < 0) | (ice > 1.0001)] = np.nan; some = np.any([SEA[k] > 0 for k in KEYS], 0) & ~land
    grid = np.where(np.isnan(ice), 255, np.round(np.nan_to_num(ice) * 200)).astype(np.uint8)
    if np.isfinite(ice[some]).mean() < .97: return None, grid
    v = np.nan_to_num(ice); a = np.where(v >= .15, .625, 0); b = a * v; out = {}
    for k in KEYS:
        m = SEA[k].ravel(); e, s = np.bincount(m, a.ravel(), 16), np.bincount(m, b.ravel(), 16); out[k] = [int(round(z)) for n in range(1, 15) for z in (e[n], s[n])]
    out["all"] = [int(round(a.sum())), int(round(b.sum()))]
    return out, grid


def year(server, y, to):
    f = to / "years" / f"{y}.json"; f.parent.mkdir(parents=True, exist_ok=True); (to / "maps").mkdir(exist_ok=True); days, maps, bad = {}, {}, []; t0 = time.time()
    for mo in range(1, 13):
        for n in sorted(server.names(f"{base(y)}/{y}/{mo:02d}")):
            m = re.match(r"ice_conc_nh_ease2-250_i?cdr-v3p\d(?:-amsr)?_(\d{4})(\d\d)(\d\d)1200\.nc$", n)
            if not m: continue
            d = "-".join(m.groups()); data = server.file(f"{base(y)}/{y}/{mo:02d}/{n}")
            try: v, maps[d] = count(data)
            except Exception as e: print(f"[osisaf] {d}: {e}", flush=True); bad.append(d); continue
            if v: days[d] = v
            else: bad.append(d)
    if not days: return print(f"[osisaf] {y}: nothing there")
    f.write_text(json.dumps({"days": days, "left_out": bad}, separators=(",", ":"))); ds = sorted(maps); np.savez_compressed(to / "maps" / f"osisaf_{y}.npz", days=np.array(ds), ice=np.stack([maps[d] for d in ds]))
    print(f"[osisaf] {y}: {len(days)} days, left out {bad}, {(time.time() - t0) / 60:.0f} minutes", flush=True)


if __name__ == "__main__":
    s, to = Server(), Path(sys.argv[1])
    for y in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
        if not (to / "years" / f"{y}.json").exists(): year(s, y, to)
