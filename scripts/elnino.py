"""The four great El Niños for enso.html (elnino.js): the sea temperature anomaly of 1982, 1997, 2015 and this one, day by day of the year beside each other, and the water at two
places (Niño 1+2 at the coast of Peru, Niño 3.4 in the middle) week by week. Asked for by Freegrass, 25 December 2026.
  charts/climate/elnino/<year>.webp   maps of one degree, 70 S to 70 N, under each other (numbers as greys: value = grey / 10 - 12; made in steps of ten days, 1 March to the end of August a year later)
  charts/climate/elnino/index.json    the dates in each file, and the two weekly series
Data: NOAA OISST v2.1 (public domain); normal is 1971 to 2000, NOAA's own choice in the files. The weekly numbers are NOAA CPC's (normal 1991 to 2020). Finished years are made once."""
import datetime as dt
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import netCDF4 as nc
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from ocean_enso import weekly_regions

OUT, PAST = Path("climate/elnino"), [1982, 1997, 2015]
BASE = "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr"
STEP, NEAR, T0 = 10, (-2, 2), time.time()      # a map every ten days, the mean of two days around it


def day(d):
    for tail in (["_preliminary", ""] if (dt.date.today() - d).days < 20 else ["", "_preliminary"]):
        for k in range(2):
            try:
                with urllib.request.urlopen(urllib.request.Request(f"{BASE}/{d:%Y%m}/oisst-avhrr-v02r01.{d:%Y%m%d}{tail}.nc", headers={"User-Agent": "ASIF Charts (forum.arctic-sea-ice.net)"}), timeout=90) as r:
                    return r.read()
            except urllib.error.HTTPError:
                break
            except Exception:
                time.sleep(4)


def field(raw):                                 # a quarter of a degree to one degree; the sea only
    x = nc.Dataset("x", memory=raw); a = np.ma.filled(np.squeeze(x["anom"][:]).astype(np.float32), np.nan); x.close()
    b = a[80:640].reshape(140, 4, 360, 4)       # 70 S to 70 N, longitude 0 to 360
    ok = np.isfinite(b); n = ok.sum((1, 3)); return np.where(n > 0, np.where(ok, b, 0).sum((1, 3)) / np.maximum(n, 1), np.nan)


def spread(f):                                  # the numbers of the sea run on under the land, so that nothing pale stands along the coast
    for _ in range(12):
        hole = np.isnan(f)
        if not hole.any(): break
        p = np.pad(f, ((1, 1), (0, 0)), constant_values=np.nan); q = np.stack([p[:-2], p[2:], np.roll(f, 1, 1), np.roll(f, -1, 1)]); ok = np.isfinite(q); n = ok.sum(0)
        f = np.where(hole & (n > 0), np.where(ok, q, 0).sum(0) / np.maximum(n, 1), f)
    return np.nan_to_num(f)


def film(year, old):
    path, days = OUT / f"{year}.webp", []; d, end = dt.date(year, 3, 1), min(dt.date(year + 1, 8, 31), dt.date.today() - dt.timedelta(days=4))
    while d <= end: days.append(d); d += dt.timedelta(days=STEP)
    have = {}
    if path.exists() and old:
        im = np.asarray(Image.open(path).convert("L")); have = {t: im[i * 140:(i + 1) * 140] for i, t in enumerate(old)}
        for t in list(have)[-2:] if year not in PAST else []: del have[t]      # the newest days are made again: the first version is preliminary
    todo = [t for t in days if t.isoformat() not in have]
    if not todo: return old
    with ThreadPoolExecutor(4) as pool: raw = dict(zip([t + dt.timedelta(days=e) for t in todo for e in NEAR], pool.map(day, [t + dt.timedelta(days=e) for t in todo for e in NEAR])))
    for t in todo:
        f = [field(raw[t + dt.timedelta(days=e)]) for e in NEAR if raw.get(t + dt.timedelta(days=e))]
        if f: have[t.isoformat()] = np.clip(np.round((np.mean([spread(x) for x in f], 0) + 12) * 10), 0, 254).astype(np.uint8)[::-1]      # north on top
    names = sorted(have)
    if not names: return old
    Image.fromarray(np.concatenate([have[t] for t in names])).save(path, lossless=True, method=6, exact=True)
    print(year, len(names), "of", len(days), "maps", path.stat().st_size // 1000, "KB", round(time.time() - T0), "s", flush=True); return names


def main():
    OUT.mkdir(parents=True, exist_ok=True); idx = OUT / "index.json"; old = json.loads(idx.read_text()) if idx.exists() else {"maps": {}}
    w = weekly_regions(); now = w.index[-1].year if w.index[-1].month >= 6 else w.index[-1].year - 1; maps = {}
    for y in [now] + PAST: maps[str(y)] = film(y, old["maps"].get(str(y), []))
    weeks = {str(y): [[f"{d:%Y-%m-%d}", round(float(r["Niño 1+2"]), 1), round(float(r["Niño 3.4"]), 1)] for d, r in w[(w.index >= f"{y}-03-01") & (w.index < f"{y + 1}-09-01")].iterrows()] for y in PAST + [now]}
    idx.write_text(json.dumps({"now": now, "maps": maps, "weeks": weeks}, separators=(",", ":")))


if __name__ == "__main__":
    main()
