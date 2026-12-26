#!/usr/bin/env python3
"""The same ice, counted with different borders between the seas (regional.html#masks): five masks laid over one and the same ice record.

Ice: NOAA/NSIDC Climate Data Record of sea ice concentration, 25 km (G02202 version 6), and its near-real-time version (G10016) for the last days.
Masks: data/masks/masks25.npz, made by tools/masks/ (see there): every mask on NSIDC's 25 km grid, all with the same numbers for the seas.
Extent: cells with at least 15% ice; area: those cells times their concentration. A cell that a mask gives to no sea is left out.

Run from inside charts/. Writes masks/now.json (every day of this year and the last). `--history` reads all years once (4 GB, about 20 minutes, in the
test lane) and writes masks/history/<mask>/<sea>.json; do that again in January, when a year is complete, with `--history 2026` for that year only."""
import datetime as dt
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import xarray as xr

ROOT = "https://noaadata.apps.nsidc.org/NOAA/"
FINAL, FAST = ROOT + "G02202_V6/north/", ROOT + "G10016_V4/north/"
OUT, TMP = Path("masks"), Path(tempfile.gettempdir())
MASKS = np.load(Path(__file__).resolve().parent.parent / "data/masks/masks25.npz")
KEYS = [k for k in MASKS.files if k not in ("cell", "sea")]
CELL = MASKS["cell"].astype(float)          # thousand km2
SEAS = range(1, 15)
BAD = ("1984-09-13", "1984-09-14", "1984-09-15")          # a million km2 too much in the climate record for three days; NSIDC, OSI SAF, Bremen and JAXA show nothing of it (found 26 Dec 2026)


def get(url, name):
    f = TMP / name
    for n in range(4):
        r = subprocess.run(["curl", "-s", "-f", "-L", "--max-time", "400", "-A", "ASIF Charts (forum.arctic-sea-ice.net companion site)", "-o", str(f), url])
        if r.returncode == 0:
            return f
        time.sleep(8 * (n + 1))
    raise OSError(f"no answer: {url}")


def folder(url):
    return re.findall(r'href="([^"?]+\.nc)"', get(url, "list.html").read_text(errors="replace"))


def count(ice):
    """{mask: [extent of sea 1, area of sea 1, extent of sea 2, ...]} in thousand km2, or None for a day without a picture."""
    ice = np.where((ice >= 0) & (ice <= 1), ice, np.nan)
    if np.isfinite(ice[MASKS["sea"]]).mean() < .97:
        return None
    on = np.nan_to_num(ice) >= .1495; a = np.where(on, CELL, 0).ravel(); b = (a.reshape(on.shape) * np.nan_to_num(ice)).ravel(); out = {}
    for k in KEYS:
        m = MASKS[k].ravel(); e, s = np.bincount(m, a, 16), np.bincount(m, b, 16)
        out[k] = [int(round(v)) for q in SEAS for v in (e[q], s[q])]
    return out


def read(file):
    with xr.open_dataset(file) as d:
        for t in range(d.sizes["time"]):
            yield str(d["time"].values[t])[:10], count(d["cdr_seaice_conc"].isel(time=t).values)


def history(only=None):
    days = {}
    for name in folder(FINAL + "aggregate/"):
        m = re.match(r"sic_psn25_(\d{4})(\d{4})-(\d{4})1231_", name)
        if m and m[1] == m[3] and (only is None or m[1] == only):
            f = get(FINAL + "aggregate/" + name, "year.nc"); days.update(read(f)); f.unlink(); print(name, len(days), flush=True)
    for k in KEYS:
        for i, s in enumerate(SEAS):
            f = OUT / "history" / k / f"{s}.json"; f.parent.mkdir(parents=True, exist_ok=True); old = json.loads(f.read_text()) if only and f.exists() else {}
            for d, v in days.items():
                y = old.setdefault(d[:4], {"e": [None] * 366, "a": [None] * 366}); n = (dt.date(2000, int(d[5:7]), int(d[8:])) - dt.date(2000, 1, 1)).days       # 29 February has its own place
                if v: y["e"][n], y["a"][n] = v[k][2 * i], v[k][2 * i + 1]
            f.write_text(json.dumps(old, separators=(",", ":")))


def scrub():
    """takes the bad days out of the history"""
    for f in (OUT / "history").glob("*/*.json"):
        h = json.loads(f.read_text()); hit = False
        for d in BAD:
            n = (dt.date(2000, int(d[5:7]), int(d[8:])) - dt.date(2000, 1, 1)).days
            for q in "ea":
                if h.get(d[:4], {}).get(q, [None] * 366)[n] is not None: h[d[:4]][q][n] = None; hit = True
        if hit: f.write_text(json.dumps(h, separators=(",", ":")))


def places(keep):
    """Today among all years since 1979, and the average of 2010-2019: per mask and sea, for extent and area: place, ties, years, average."""
    day = max(keep); n = (dt.date(2000, int(day[5:7]), int(day[8:])) - dt.date(2000, 1, 1)).days; place = {}          # today among all years, and the average of 2010-2019
    for k in KEYS:
        place[k] = []
        for i, s in enumerate(SEAS):
            h = json.loads((OUT / "history" / k / f"{s}.json").read_text()); row = []
            for w, q in enumerate("ea"):
                v = {y: h[y][q][n] for y in h if "1978" < y != day[:4] and h[y][q][n] is not None}; now = keep[day][k][2 * i + w]; ten = [v[y] for y in v if "2010" <= y <= "2019"]
                row += [sum(x < now for x in v.values()) + 1, sum(x == now for x in v.values()), len(v) + 1, round(sum(ten) / max(len(ten), 1))]
            place[k].append(row)
    return place


def recent():
    f = OUT / "now.json"; old = json.loads(f.read_text()) if f.exists() else {"days": {}, "final": ""}
    today, days, final = dt.date.today(), old["days"], old["final"]; first = f"{today.year}-01-01"
    have = {}
    for base, sure in ((FAST, 0), (FINAL, 1)):          # the final version wins from the fast one
        for y in {today.year, (today - dt.timedelta(20)).year}:
            try:
                for n in folder(f"{base}daily/{y}/"):
                    d = re.search(r"_(\d{4})(\d\d)(\d\d)_", n)
                    if d: have["-".join(d.groups())] = (f"{base}daily/{y}/{n}", sure)
            except OSError as e:
                print("[masks]", e)
    new = [d for d in sorted(have) if d >= f"{today.year - (today.month < 2)}-01-01" and (d not in days or (have[d][1] and d > final))]
    if len(new) > 60:                                    # the first time: the whole year in one file
        name = [n for n in folder(FINAL + "aggregate/") if re.match(rf"sic_psn25_{today.year}0101-{today.year}", n)][-1]
        got = {d: v for d, v in read(get(FINAL + "aggregate/" + name, "year.nc")) if v}; days.update(got); final = max(got); new = [d for d in new if d > final]
    for d in new:
        try:
            v = next(read(get(have[d][0], "day.nc")))[1]
            if v: days[d] = v; final = max(final, d) if have[d][1] else final
        except Exception as e:
            print(f"[masks] {d}: {e}")
    keep = {d: days[d] for d in sorted(days) if d >= first or d >= str(today - dt.timedelta(45))}
    scrub(); place = places(keep)
    OUT.mkdir(exist_ok=True); f.write_text(json.dumps({"final": final, "place": place, "days": keep}, separators=(",", ":"))); print(f"[masks] {len(new)} new days, newest {max(keep)}, final to {final}")


if __name__ == "__main__":
    if "--history" in sys.argv:
        history((sys.argv + [None])[sys.argv.index("--history") + 1])
    else:
        try:
            recent()
        except Exception as e:
            print(f"[masks] kept the last numbers: {e}")
