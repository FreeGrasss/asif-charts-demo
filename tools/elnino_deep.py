"""Two more things for enso.html (elnino.js), asked for by Freegrass on 26 December 2026 ("can't we get the data from those forecast models?", "we need to make as much possible"):
  charts/climate/elnino/deep-<year>.webp, deep.json   the temperature along the equator (mean of 2 S to 2 N), 130 E to 80 W, from the surface to 300 metres, month by month (March to August a year later).
       Grey = 4 + value / 9 degrees, 255 is land; the months stand under each other, 30 rows of ten metres each. NOAA NCEP GODAS (public domain): measurements of buoys, floats and ships, filled in by an ocean model
  charts/climate/elnino/next.json                     the forecast of the North American Multi-Model Ensemble (NOAA CPC, public): every run of five models, for Niño 3.4 and Niño 1+2, once a month (about the 8th)
Finished years and a forecast that is there already are not downloaded again."""
import datetime as dt
import json
import re
import tempfile
import time
import urllib.request
from pathlib import Path

import netCDF4 as nc
import numpy as np
from PIL import Image

OUT, PAST, T0 = Path("climate/elnino"), [1982, 1997, 2015], time.time()
GODAS, NMME = "https://downloads.psl.noaa.gov/Datasets/godas/pottmp.{}.nc", "https://ftp.cpc.ncep.noaa.gov/NMME/realtime_anom/"
MODELS = {"CFSv2": "NOAA CFSv2", "CanESM5": "Canada CanESM5", "GEM5.2_NEMO": "Canada GEM5.2", "NCAR_CCSM4": "NCAR CCSM4", "NCAR_CESM1": "NCAR CESM1"}


def get(url, path=None):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ASIF Charts (forum.arctic-sea-ice.net)"}), timeout=180) as r:
                if path is None: return r.read()
                with open(path, "wb") as f:
                    while b := r.read(1 << 20): f.write(b)
                return path
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(8)
        except Exception:
            time.sleep(8)


def section(year, tmp):                         # {month: 30 rows by 151 columns}
    p = get(GODAS.format(year), tmp / "g.nc")
    if not p: return {}
    d = nc.Dataset(p); lat, lon, lev, tim = (np.array(d[k][:]) for k in ("lat", "lon", "level", "time")); j = np.where(np.abs(lat) <= 2.01)[0]; i = np.where((lon >= 129.9) & (lon <= 281))[0]; k = np.where(lev <= 370)[0]; out = {}
    for t in range(len(tim)):
        a = np.ma.filled(d["pottmp"][t, k, j[0]:j[-1] + 1, i[0]:i[-1] + 1].astype(np.float32), np.nan) - 273.15; n = np.isfinite(a).sum(1); a = np.where(n > a.shape[1] / 3, np.nansum(a, 1) / np.maximum(n, 1), np.nan)
        x = np.arange(130, 281); b = np.stack([np.interp(x, lon[i], r, left=np.nan) for r in a]); z = np.arange(5, 305, 10); c = np.stack([np.interp(z, lev[k], b[:, q]) for q in range(151)], 1)
        m = dt.date(1800, 1, 1) + dt.timedelta(days=float(tim[t])); out[f"{m:%Y-%m}"] = np.where(np.isfinite(c), np.clip(np.round((c - 4) * 9), 0, 254), 255).astype(np.uint8)
    d.close(); return out


def deep(now):
    f = OUT / "deep.json"; old = json.loads(f.read_text()) if f.exists() else {}; new = {}
    for y in PAST + [now]:
        path = OUT / f"deep-{y}.webp"; want = [f"{y + (m > 12)}-{(m - 1) % 12 + 1:02d}" for m in range(3, 21)]; have = old.get(str(y), []) if path.exists() else []
        month = f"{dt.date.today():%Y-%m}"; missing = [w for w in want if w not in have and w < month]
        if not missing or y == now and have and dt.date.today().day < 8 and len(missing) < 2: new[str(y)] = have; continue
        maps = {t: np.asarray(Image.open(path).convert("L"))[n * 30:(n + 1) * 30] for n, t in enumerate(have)}
        with tempfile.TemporaryDirectory() as tmp:
            for yy in sorted({int(w[:4]) for w in missing}): maps.update({t: a for t, a in section(yy, Path(tmp)).items() if t in want})
        names = sorted(maps); new[str(y)] = names
        if names: Image.fromarray(np.concatenate([maps[t] for t in names])).save(path, lossless=True, method=6, exact=True)
        print("under the surface", y, len(names), "months, newest", names[-1:], round(time.time() - T0), "s", flush=True)
    f.write_text(json.dumps(new, separators=(",", ":")))


def forecast():
    f = OUT / "next.json"; have = json.loads(f.read_text()) if f.exists() else {"run": "", "models": {}}; res = {}
    runs = sorted(set(re.findall(r'href="(20\d{4})0800/"', (get(NMME + "CFSv2/") or b"").decode())))
    if not runs or runs[-1] == have["run"] and len(have["models"]) == len(MODELS): return print("forecast of", have["run"], "is the newest")
    run = runs[-1]
    with tempfile.TemporaryDirectory() as tmp:
        for m, name in MODELS.items():
            p = get(f"{NMME}{m}/{run}0800/{m}.tmpsfc.{run}.anom.nc", Path(tmp) / "a.nc")
            if not p: continue
            try:
                d = nc.Dataset(p); lat, lon = np.array(d["lat"][:]), np.array(d["lon"][:]); a = np.ma.filled(d["fcst"][:].astype(np.float32), np.nan); a[np.abs(a) > 40] = np.nan; months = [f"{1960 + int(t) // 12}-{int(t) % 12 + 1:02d}" for t in np.round(np.array(d["target"][:]))]; d.close()
                box = lambda s, n, w, e: (lambda q, g: np.nansum(q * g, (2, 3)) / np.nansum(np.isfinite(q) * g, (2, 3)))(a[:, :, (lat >= s) & (lat <= n)][:, :, :, (lon >= w) & (lon <= e)], np.cos(np.radians(lat[(lat >= s) & (lat <= n)]))[:, None])
                q = {"middle": box(-5, 5, 190, 240), "coast": box(-10, 0, 270, 280)}; ok = np.isfinite(q["middle"]).all(1) & np.isfinite(q["coast"]).all(1)
                res[name] = {"months": months, **{k: np.round(v[ok], 2).tolist() for k, v in q.items()}}; print("forecast", run, name, int(ok.sum()), "runs", months[0], months[-1], {k: np.round(np.mean(v[ok], 0), 1).tolist() for k, v in q.items()}, flush=True)
            except Exception as e: print("forecast", name, "failed:", e)
    if len(res) >= 3 or run == have["run"] and len(res) > len(have["models"]): f.write_text(json.dumps({"run": run, "models": {**(have["models"] if run == have["run"] else {}), **res}}, separators=(",", ":")).replace("NaN", "null"))


def main():
    OUT.mkdir(parents=True, exist_ok=True); today = dt.date.today(); idx = OUT / "index.json"; now = json.loads(idx.read_text())["now"] if idx.exists() else today.year if today.month > 5 else today.year - 1
    for f in (forecast, lambda: deep(now)):
        try: f()
        except Exception as e: print("elnino_deep:", type(e).__name__, e)


if __name__ == "__main__":
    main()
