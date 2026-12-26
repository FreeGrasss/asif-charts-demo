#!/usr/bin/env python3
"""The same ice, counted with different borders between the seas (regional.html#masks): five masks laid over one and the same ice map.

Ice: the daily concentration map of NSIDC's Sea Ice Index (G02135 version 4, GeoTIFF, 25 km). This is the map behind NSIDC's official numbers, so everything counted here must add up to them:
every day the total of the whole map is laid beside NSIDC's own daily extent, and a day that is more than 2,000 km2 off is left out (Freegrass, 26 December 2026: "The numbers have to be right").
Until then we counted the climate record (G02202), which is made in another way and sees more ice. Never go back to it for numbers per sea.
Extent: the cells with at least 15% ice, and the hole around the Pole. Area: those cells times their concentration, without the hole, as NSIDC does.
Masks: data/masks/index25.npz, made by tools/masks/ (see there; index.py last): every mask on NSIDC's 25 km grid, all with the same numbers for the seas. A cell that a mask gives to no sea is left out.

Run from inside charts/. Writes masks/now.json (every day of this year). `--history` reads all years once (15,000 small files, in the test lane) and writes
masks/history/<mask>/<sea>.json; do that again in January, when a year is complete, with `--history 2026` for that year only."""
import concurrent.futures as cf
import csv
import datetime as dt
import io
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import tifffile

ROOT = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/"
OUT, TMP = Path("masks"), Path(tempfile.gettempdir())
FILE = np.load(Path(__file__).resolve().parent.parent / "data/masks/index25.npz")
MASKS = {k: FILE[k] for k in FILE.files}
KEYS = [k for k in MASKS if k not in ("cell", "sea")]
CELL = MASKS["cell"].astype(float)          # thousand km2
SEAS = range(1, 15)
MONTH = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
ROOM = 2                                    # thousand km2 that the total may differ from NSIDC's, which is rounded to a thousand


def get(url, name):
    f = TMP / name
    for n in range(4):
        r = subprocess.run(["curl", "-s", "-f", "-L", "--max-time", "400", "-A", "ASIF Charts (forum.arctic-sea-ice.net companion site)", "-o", str(f), url])
        if r.returncode == 0:
            return f
        time.sleep(4 * (n + 1))
    raise OSError(f"no answer: {url}")


def official():
    """{day: NSIDC's own extent in thousand km2}"""
    out = {}
    for r in csv.reader(io.StringIO(get(ROOT + "data/N_seaice_extent_daily_v4.0.csv", "official.csv").read_text())):
        try: out[f"{int(r[0])}-{int(r[1]):02d}-{int(r[2]):02d}"] = float(r[3]) * 1000
        except (ValueError, IndexError): pass
    return {d: v for d, v in out.items() if v > 0}


def count(q):
    """the map (tenths of a percent; 2510 the hole at the Pole, 2530 coast, 2540 land, 2550 missing) -> {mask: [extent of sea 1, area of sea 1, extent of sea 2, ...]}, and the total extent, in thousand km2"""
    q = q.astype(float); hole = q == 2510; on = ((q >= 150) & (q <= 1000)) | hole; a = np.where(on, CELL, 0); b = np.where(on & ~hole, CELL * q / 1000, 0); a, b, out = a.ravel(), b.ravel(), {}
    for k in KEYS:
        m = MASKS[k].ravel(); e, s = np.bincount(m, a, 16), np.bincount(m, b, 16); out[k] = [int(round(v)) for q_ in SEAS for v in (e[q_], s[q_])]
    return out, float(a.sum())


def one(job):
    """(day, NSIDC's number) -> the day counted, or None and why"""
    d, own = job; name = f"N_{d.replace('-', '')}_concentration_v4.0.tif"
    try: f = get(f"{ROOT}geotiff/{d[:4]}/{d[5:7]}_{MONTH[int(d[5:7]) - 1]}/{name}", name)
    except OSError: return d, None, "no map"
    try: v, total = count(tifffile.imread(f))
    except Exception as e: return d, None, repr(e)[:80]
    finally: f.unlink(missing_ok=True)
    return (d, v, "") if abs(total - own) <= ROOM else (d, None, f"counted {total:.0f}, NSIDC says {own:.0f}")


def many(jobs, hands=4):
    days, out = {}, {}
    with cf.ProcessPoolExecutor(hands) as pool:
        for n, (d, v, why) in enumerate(pool.map(one, jobs, chunksize=8)):
            if v: days[d] = v
            else: out[d] = why
            if n % 1000 == 999: print(d, len(days), "counted,", len(out), "left out", flush=True)
    return days, out


def nth(d):
    return (dt.date(2000, int(d[5:7]), int(d[8:10])) - dt.date(2000, 1, 1)).days          # 29 February has its own place


def history(only=None):
    own = official(); now = str(dt.date.today().year); days, out = many([(d, v) for d, v in sorted(own.items()) if (d[:4] == only if only else d[:4] < now)])
    print(len(days), "days counted, every one equal to NSIDC's number; left out:", out)
    for k in KEYS:
        for i, s in enumerate(SEAS):
            f = OUT / "history" / k / f"{s}.json"; f.parent.mkdir(parents=True, exist_ok=True); old = json.loads(f.read_text()) if only and f.exists() else {}
            for d, v in days.items():
                y = old.setdefault(d[:4], {"e": [None] * 366, "a": [None] * 366}); n = nth(d); y["e"][n], y["a"][n] = v[k][2 * i], v[k][2 * i + 1]
            f.write_text(json.dumps(old, separators=(",", ":")))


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
    f = OUT / "now.json"; old = json.loads(f.read_text()) if f.exists() else {}; own = official(); today = dt.date.today(); start = str(min(dt.date(today.year, 1, 1), today - dt.timedelta(45)))
    have, was = (old.get("days", {}), old.get("own", {})) if old.get("source") == "G02135" else ({}, {})
    new = [(d, v) for d, v in sorted(own.items()) if d >= start and (d not in have or abs(was.get(d, 0) - v) > .5)]          # new days, and days that NSIDC has changed
    days, out = many(new) if new else ({}, {}); days = {**{d: v for d, v in have.items() if d >= start and d in own and d not in dict(new)}, **days}
    if not days: raise OSError(f"no days: {out}")
    days = dict(sorted(days.items())); f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps({"source": "G02135", "place": places(days), "own": {d: own[d] for d in days}, "days": days}, separators=(",", ":"))); print(f"[masks] {len(new)} days read, newest {max(days)}, left out {out}")


if __name__ == "__main__":
    if "--history" in sys.argv:
        history((sys.argv + [None])[sys.argv.index("--history") + 1])
    else:
        try:
            recent()
        except Exception as e:
            print(f"[masks] kept the last numbers: {e}")
