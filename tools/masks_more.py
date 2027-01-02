#!/usr/bin/env python3
"""The small charts "All seas at a glance" (regional.html, seas.js). First the official numbers per sea, each with the borders of the institute itself (regional.py and more_ice.py save the files):
  nsi  NSIDC, borders of 2007, means of five days          osi  OSI SAF, borders of 2023          mas  MASIE, its own borders, extent only
Then what we count ourselves, because the institute gives no numbers for those borders:
  cdr     from the map behind NSIDC's official numbers, by masks.py: equal to NSIDC's total, every day (the name is from before 26 December 2026, when it was the climate record)
  masie   where the analysts of the US National Ice Center draw ice, 4 km, NSIDC G02186 (NetCDF), since 2006: ice or no ice, so extent only
  bremen  AMSR2, ASI method, 6.25 km, University of Bremen (NetCDF), since July 2012. Bremen gives no numbers per sea. Its own total is adjusted to older satellites; over 5,261 days ours is 0.03 million
          km2 away on average and 0.25 at most (checked 26 December 2026). The page says so.
The rule (Freegrass, 26 December 2026): "Our Ice numbers have to match the official numbers", and "If it's not possible to get them right, explain it, but don't remove data".

A mask can only be laid over a map, not over a number. For masie and bremen every cell takes the sea of the 25 km cell of data/masks/masks25.npz it lies in; along the coast, where that cell is land, of the nearest sea.
JAXA: its server for the maps (G-Portal) does not answer GitHub's machines.

Run from inside charts/, after masks.py, regional.py and more_ice.py. Writes masks/now-<source>.json (this year, every day) and masks/glance/<source>-<mask>.json (lowest, highest and the
average of the 2010s for every day of the year; changes once a year). `--history bremen` or `--history masie` reads all earlier years once, in the test lane
(4 GB each), and writes masks/<source>/<mask>/<sea>.json, like masks/history/; in January `--history bremen 2026` for one year."""
import base64
import concurrent.futures as cf
import datetime as dt
import json
import re
import sys
import zipfile
from pathlib import Path

import netCDF4
import numpy as np
from scipy.ndimage import distance_transform_edt

from masks import KEYS, OUT, SEAS, TMP, get

FILE = np.load(Path(__file__).resolve().parent.parent / "data/masks/masks25.npz")
MASKS = {k: FILE[k] for k in FILE.files}          # read it once, before the work is shared out over several hands: they cannot read one file together

BREMEN = "https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/n6250/netcdf/"
MASIE = "https://noaadata.apps.nsidc.org/NOAA/G02186/netcdf/4km/"
FIRST = {"bremen": 2012, "masie": 2006}
E = .081816153


def names(url):
    return re.findall(r'href="([^"?/]+\.(?:nc|zip))"', get(url, f"list{abs(hash(url))}.html").read_text(errors="replace"))


def tq(p):
    s = E * np.sin(p); return np.tan(np.pi / 4 - p / 2) / ((1 - s) / (1 + s)) ** (E / 2)


def mq(p):
    return np.cos(p) / np.sqrt(1 - (E * np.sin(p)) ** 2)


def seas_of(x, y, true_lat, lon0):
    """x, y in metres on a polar stereographic map -> {mask: sea of every cell}, and the scale of the map there."""
    a, p0 = 6378137., np.radians(true_lat); r = np.hypot(x, y); t = np.maximum(r, 1) * tq(p0) / (a * mq(p0)); p = np.pi / 2 - 2 * np.arctan(t)
    for _ in range(6): s = E * np.sin(p); p = np.pi / 2 - 2 * np.arctan(t * ((1 - s) / (1 + s)) ** (E / 2))
    scale = np.where(r < 1000, mq(p0) / tq(p0) * np.sqrt((1 + E) ** (1 + E) * (1 - E) ** (1 - E)) / 2, r / (a * np.maximum(mq(p), 1e-9)))
    lon = np.arctan2(x, -y) + np.radians(lon0 + 45); q = a * mq(np.radians(70)) * tq(p) / tq(np.radians(70)); X, Y = q * np.sin(lon), -q * np.cos(lon)        # on NSIDC's grid
    c, w = np.floor((X + 3850000) / 25000).astype(int), np.floor((5850000 - Y) / 25000).astype(int); h, b = MASKS["sea"].shape; ok = (c >= 0) & (c < b) & (w >= 0) & (w < h)
    sea = np.zeros((h, b), bool); sea[:] = MASKS["sea"]; d, near = distance_transform_edt(~sea, return_indices=True); out = {}
    for k in KEYS:
        full = np.where(d <= 3, MASKS[k][near[0], near[1]], 0); v = np.zeros(x.shape, np.uint8); v[ok] = full[w[ok], c[ok]]; out[k] = v
    return out, scale, np.degrees(p)


class Grid:
    """Reads one map: concentration 0 to 1, NaN where the map says nothing."""
    def __init__(self, src, file):
        self.src = src
        with netCDF4.Dataset(file) as d:
            x, y = np.array(d["x"][:], float), np.array(d["y"][:], float)
        self.i, self.j = (slice(None), slice(None)) if src == "bremen" else (np.flatnonzero(np.abs(y) < 5.9e6), np.flatnonzero(np.abs(x) < 5.9e6))
        if src != "bremen": self.i, self.j = slice(self.i[0], self.i[-1] + 1), slice(self.j[0], self.j[-1] + 1)
        X, Y = np.meshgrid(x[self.j], y[self.i]); self.seas, k, la = seas_of(X, Y, *((70, -45) if src == "bremen" else (60, -80)))
        self.cell = (6.25 ** 2 if src == "bremen" else 16) / k ** 2 / 1000; self.top = la > 84; self.in_sea = np.any([v > 0 for v in self.seas.values()], 0)
        self.pick = np.flatnonzero(self.in_sea.ravel()); self.flat = {k: v.ravel()[self.pick] for k, v in self.seas.items()}; self.size = self.cell.ravel()[self.pick]; self.top = self.top.ravel()[self.pick]

    def read(self, file):
        with netCDF4.Dataset(file) as d:
            if self.src == "bremen": v = np.ma.filled(d["z"][:].astype(np.float32), np.nan) / 100
            else: q = d["sea_ice_extent"]; q.set_auto_maskandscale(False); v = (np.asarray(q[0, self.i, self.j] if q.ndim == 3 else q[self.i, self.j]) == 3).astype(np.float32)
        return v.ravel()[self.pick]

    def cells(self):
        """Bremen's files come with two different coastlines (seen in 2026: some days count a strip along the coast as ice). So always the same cells: those that
        have a value in the files of 20 to 22 December 2026, the narrow version. Kept in masks/bremen/cells.json."""
        f = OUT / "bremen" / "cells.json"
        if not f.exists():
            on = np.zeros(len(self.pick), bool)
            for d in (20, 21, 22): q = get(f"{BREMEN}2026/asi-AMSR2-n6250-202612{d}-v5.4.nc", f"cells{d}.nc"); on |= np.isfinite(self.read(q))
            f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps({"n": len(on), "bits": base64.b64encode(np.packbits(on)).decode()}))
        j = json.loads(f.read_text()); return np.unpackbits(np.frombuffer(base64.b64decode(j["bits"]), np.uint8))[:j["n"]].astype(bool)

    def count(self, file):
        v = self.read(file)
        if self.src == "bremen":
            if not hasattr(self, "on"): self.on = self.cells() | self.top
            v = np.where((v >= 0) & (v <= 1.001), v, np.nan); hole = self.top & np.isnan(v); v[hole] = 1 if self.size[hole].sum() < 200 else np.nan                 # the satellite does not see the last half degree round the Pole, and on some days a little more; there is no land north of 84 degrees
            if np.isfinite(v[self.on]).mean() < .97: return None                                           # a day with holes in it
            v[~self.on] = np.nan
        v = np.nan_to_num(v); a = np.where(v >= .1495, self.size, 0); b = a * v
        if a.sum() < 2000: return None
        out = {}
        for k in KEYS:
            e, s = np.bincount(self.flat[k], a, 16), np.bincount(self.flat[k], b, 16); out[k] = [int(round(z)) if w == 0 or self.src == "bremen" else None for n in SEAS for w, z in ((0, e[n]), (1, s[n]))]
        return out


GRID = {}


def one(src, file):
    if src not in GRID: GRID[src] = Grid(src, file)
    return GRID[src].count(file)


def fetch_one(job):
    src, url, day = job
    try:
        f = get(url, url.rsplit("/", 1)[1])
        try: return day, one(src, f)
        finally: f.unlink()
    except Exception as e:
        print(f"[masks] {src} {day}: {e}", flush=True); return day, None


def listing(src, year):
    """{day: address} of the single files of a year."""
    out = {}
    for n in names((BREMEN if src == "bremen" else MASIE) + f"{year}/"):
        m = re.search(r"-(\d{4})(\d\d)(\d\d)-v", n) if src == "bremen" else re.search(r"_(\d{4})(\d{3})_4km", n)
        if m: out[f"{m[1]}-{m[2]}-{m[3]}" if src == "bremen" else str(dt.date(int(m[1]), 1, 1) + dt.timedelta(int(m[2]) - 1))] = (BREMEN if src == "bremen" else MASIE) + f"{year}/{n}"
    return out


def many(src, jobs, hands):
    with cf.ProcessPoolExecutor(hands) as pool: return {d: v for d, v in pool.map(fetch_one, [(src, u, d) for d, u in sorted(jobs.items())], chunksize=4) if v}


def history(src, only=None):
    days = {}; now = dt.date.today().year
    if src == "bremen": one(src, get(BREMEN + "2026/asi-AMSR2-n6250-20261222-v5.4.nc", "first.nc"))          # finds the cells before the work is shared out
    for y in range(FIRST[src], now) if not only else [int(only)]:
        if src == "bremen" and y < 2025:
            f = get(BREMEN + f"asi-AMSR2-n6250-{y}.zip", "year.zip")
            with zipfile.ZipFile(f) as z:
                for n in sorted(z.namelist()):
                    m = re.search(r"-(\d{4})(\d\d)(\d\d)-v", n)
                    if not (m and n.endswith(".nc")): continue
                    p = TMP / "one.nc"; p.write_bytes(z.read(n))
                    try: v = one(src, p)
                    except Exception as e: print(n, e); v = None
                    if v: days[f"{m[1]}-{m[2]}-{m[3]}"] = v
            f.unlink()
        else: days.update(many(src, listing(src, y), 3 if src == "bremen" else 4))
        print(src, y, len(days), flush=True)
    days = clean(days)
    for k in KEYS:
        for i, s in enumerate(SEAS):
            f = OUT / src / k / f"{s}.json"; f.parent.mkdir(parents=True, exist_ok=True); old = json.loads(f.read_text()) if only and f.exists() else {}
            for d, v in days.items():
                y = old.setdefault(d[:4], {"e": [None] * 366, **({"a": [None] * 366} if src == "bremen" else {})}); n = nth(d); y["e"][n] = v[k][2 * i]
                if src == "bremen": y["a"][n] = v[k][2 * i + 1]
            f.write_text(json.dumps(old, separators=(",", ":")))


def clean(days):
    """Leaves out a day on which a strip of the satellite map is missing: the total then jumps by more than a quarter of a million km2 away from the days around it."""
    ds = sorted(days); sums = [sum(days[d]["nsidc2007"][::2]) for d in ds]; out = {}
    for i, d in enumerate(ds):
        near = sorted(sums[max(0, i - 3):i + 4])
        if len(near) < 4 or abs(sums[i] - near[len(near) // 2]) < 250: out[d] = days[d]
        else: print(f"[masks] {d} left out: {sums[i]} against {near[len(near) // 2]}")
    return out


def nth(d):
    return (dt.date(2000, int(d[5:7]), int(d[8:10])) - dt.date(2000, 1, 1)).days


def recent(src, all_=False):
    f = OUT / f"now-{src}.json"; days = json.loads(f.read_text())["days"] if f.exists() else {}; today = dt.date.today(); start = str(min(dt.date(today.year, 1, 1), today - dt.timedelta(45)))
    have = {}
    for y in sorted({int(start[:4]), today.year}):
        try: have.update({d: u for d, u in listing(src, y).items() if d >= start})
        except OSError as e: print("[masks]", e)
    new = [d for d in sorted(have) if d not in days or d == max(days)]                                          # the newest day once more: it is sometimes improved
    new = new if all_ else new[-40:]; days.update(many(src, {d: have[d] for d in new}, 3)); days = {d: days[d] for d in sorted(days) if d >= start}
    days = clean(days)
    if not days: raise OSError("no days")
    day, n, place = max(days), nth(max(days)), {}
    for k in KEYS:
        place[k] = []
        for i, s in enumerate(SEAS):
            h = json.loads((OUT / src / k / f"{s}.json").read_text()); row = []
            for w, q in enumerate("ea"):
                v = [h[y][q][n] for y in h if y != day[:4] and q in h[y] and h[y][q][n] is not None]; now = days[day][k][2 * i + w]
                row += [sum(x < now for x in v) + 1, sum(x == now for x in v), len(v) + 1, 0] if v and now is not None else [None] * 4
            place[k].append(row)
    f.write_text(json.dumps({"place": place, "days": days}, separators=(",", ":"))); print(f"[masks] {src}: {len(new)} days read, newest {day}")


OSI = ["central_arctic", "canadian_archipelago", "beaufort_sea", "chukchi_sea", "bering_sea", "east_siberian_sea", "laptev_sea", "kara_sea", "barents_sea", "greenland_sea", "baffin_bay", "gulf_of_st_lawrence", "hudson_bay", "sea_of_okhotsk"]


OFFICIAL = {"osi": ("regional/regional_seas_osisaf.csv", "nsidc2023"), "nsi": ("regional/regional_seas_nsidc_5day_average.csv", "nsidc2007"), "mas": ("regional/regional_seas_masie.csv", "masie")}


def official(src):
    """The numbers per sea that OSI SAF, NSIDC and MASIE publish themselves (regional.py saves them), each with its own mask, in the form of the others. NSIDC's are means of five days."""
    file, mask = OFFICIAL[src]
    import csv
    years, days = {}, {}; start = str(min(dt.date(dt.date.today().year, 1, 1), dt.date.today() - dt.timedelta(45))); num = lambda v: None if v in ("", "nan", None) else round(float(v) / 1000)
    with open(file) as f:
        for r in csv.DictReader(f):
            v = [num(r.get(f"{n}_{q}_km2", "")) for n in OSI for q in ("extent", "area")]; d = r["date"]
            if sum(x or 0 for x in v[::2]) < 2000: continue                          # a day without a measurement stands there as 0
            for q in (0, 1):
                y = years.setdefault(d[:4], {"e": [[None] * 366 for _ in SEAS], "a": [[None] * 366 for _ in SEAS]})
                for i in range(14): y["ea"[q]][i][nth(d)] = v[2 * i + q]
            if d >= start and v[::2].count(None) <= (src == "mas"): days[d] = {mask: v}
    day = max(days); n = nth(day); place = []
    for i in range(14):
        row = []
        for w, q in enumerate("ea"):
            v = [years[y][q][i][n] for y in years if "1978" < y != day[:4] and years[y][q][i][n] is not None]; now = days[day][mask][2 * i + w]; row += [sum(x < now for x in v) + 1, sum(x == now for x in v), len(v) + 1, 0] if v and now is not None else [None] * 4
        place.append(row)
    (OUT / f"now-{src}.json").write_text(json.dumps({"place": {mask: place}, "days": days}, separators=(",", ":"))); print(f"[masks] {src}: newest", day)
    return years


def glance(src):
    """Lowest, highest and the average of the 2010s for every day of the year, all seas of a mask in one file. Written again only when it changes."""
    own = official(src) if src in OFFICIAL else None
    for k in [OFFICIAL[src][1]] if own else KEYS:
        out, span = {}, None
        for q in "ea":
            rows = []
            for s in SEAS:
                h = {y: {q: own[y][q][s - 1]} for y in own} if own else json.loads((OUT / ("history" if src == "cdr" else src) / k / f"{s}.json").read_text()); ys = [y for y in h if "1978" < y < str(dt.date.today().year) and q in h[y] and (src != "mas" or q == "e")]
                if not ys: continue
                span = [min(ys), max(ys)]
                a = np.array([h[y][q] for y in ys], float); a[:, 59] = np.where(np.isnan(a[:, 59]), (a[:, 58] + a[:, 60]) / 2, a[:, 59])                  # 29 February: in other years the middle of its neighbours
                few = np.isfinite(a).sum(0) < 3; ten = a[[("2010" <= y <= "2019") for y in ys]]
                with np.errstate(all="ignore"):
                    import warnings; warnings.simplefilter("ignore"); rows.append([[None if few[i] or np.isnan(v[i]) else int(round(v[i])) for i in range(366)] for v in (np.nanmin(a, 0), np.nanmax(a, 0), np.nanmean(ten, 0))])
            if rows: out[q] = rows
        text = json.dumps({"years": span, **out}, separators=(",", ":")); f = OUT / "glance" / f"{src}-{k}.json"; f.parent.mkdir(exist_ok=True)
        if not f.exists() or f.read_text() != text: f.write_text(text)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--history": history(*a[1:]); recent(a[1], True); glance(a[1])
    else:
        for s in ("nsi", "osi", "mas", "cdr", "bremen", "masie"):
            try:
                if s in FIRST and not (OUT / s).exists(): continue                        # its history has not been counted yet
                if s in FIRST: recent(s)
                glance(s)
            except Exception as e: print(f"[masks] {s}: kept the last numbers: {e}")
