#!/usr/bin/env python3
"""The ice for the globe: measured from space, not a model (Freegrass, 26 December 2026: "We can't use hycom. We need NSIDC or jaxa, or OSI SAF").
  ice.py days    the ice of every day of the last three months, both poles: University of Bremen, AMSR2, 3.125 km, made 6.25 km here (ice/n20261225.webp, s...); the newest days also at full size (...h.webp)
  ice.py years   the ice on the same date in every year since 1979, and at the lowest and the highest point of every year: NSIDC Sea Ice Index (G02135), 25 km (ice/y/n_today_1979.webp ...)
  ice.py level   the height of the sea against normal, a year, a map every five days: see level()
  ice.py drift   how the ice moves, from HYCOM: see drift()
  ice.py sat     the measured thickness of every winter since 2010: see sat()
  ice.py fires   the hot spots of the last week: see fires()
  ice.py warm    how the Earth warmed up since 1880: see warm()
Every picture is one byte a point: 0 to 250 = 0 to 100% ice. The maps lie on the polar stereographic grid of NSIDC (true at 70 degrees, Hughes 1980 ellipsoid; "x0, y1, d, w, h" in ice.json: left and upper edge and size of a point in km).
On land and at the Pole, where the satellite does not look, a map holds the value of the nearest sea: the page lays its own coast over it. A map that is there already is not made again (the cache of the workflow keeps the folder)."""
import datetime as dt, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from threading import Lock
import numpy as np
from PIL import Image
from scipy import ndimage
from globe import fetch, OUT, now
D = OUT / "ice"; D.mkdir(parents=True, exist_ok=True); DAYS, FINE = 92, 4; lock = Lock()
BREMEN = "https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/"; NSIDC = "https://noaadata.apps.nsidc.org/NOAA/G02135/{p}/daily/"
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
full = lambda a, bad: a[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]      # the nearest place that was measured
def calm(z, hole):
    """The hole at the Pole (about 97 km wide on each side with AMSR2), smoothly from the ice around it: the nearest points gave a star there (30 December 2026)."""
    i, j = np.where(hole)
    if len(i):
        s = np.s_[i.min() - 2:i.max() + 3, j.min() - 2:j.max() + 3]; a, h = z[s].copy(), hole[s]; a[h] = a[ndimage.binary_dilation(h, iterations=2) & ~h].mean()
        for _ in range(3000): a[h] = ((np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 4)[h]
        z[s] = a
    return z
def put(name, a, q=82): b = np.clip(np.round(a * 2.5), 0, 250).astype(np.uint8); Image.fromarray(b).convert("RGB").save(D / name, quality=q, method=6)
def state(**k):
    f = D / "ice.json"; s = json.loads(f.read_text()) if f.exists() else {}; s.update(k); s["run"] = f"{now:%Y-%m-%dT%H}:00Z"; f.write_text(json.dumps(s, separators=(",", ":")))

def days():
    import netCDF4 as nc
    first = (now - dt.timedelta(days=DAYS)).strftime("%Y%m%d"); out, grid = {}, {}
    for H in "ns":
        files = {}
        for y in sorted({now.year, (now - dt.timedelta(days=DAYS)).year}):
            try: files.update({m[1]: m[0] for m in re.finditer(rf"asi-AMSR2-{H}3125-(\d{{8}})-v[\d.]+\.nc", fetch(f"{BREMEN}{H}3125/netcdf/{y}/").decode("utf8", "ignore")) if m[1] >= first})
            except Exception as e: print("no list", H, y, repr(e)[:120])
        have = sorted(files)
        for f in D.glob(f"{H}2*.webp"):
            if f.name[1:9] < first or f.name.endswith("h.webp") and f.name[1:9] not in have[-FINE:]: f.unlink()
        def one(d):
            fine = d in have[-FINE:]
            if (D / f"{H}{d}.webp").exists() and (not fine or (D / f"{H}{d}h.webp").exists()): return d
            try:
                raw = fetch(f"{BREMEN}{H}3125/netcdf/{d[:4]}/{files[d]}", tries=3)
                with lock: x = nc.Dataset("x", memory=raw); z = np.ma.filled(x["z"][:].astype(np.float32), np.nan); X, Y = np.array(x["x"][:]) / 1000, np.array(x["y"][:]) / 1000; x.close()
                if Y[1] > Y[0]: z, Y = z[::-1], Y[::-1]
                bad = ~np.isfinite(z); z = full(z, bad); z = calm(z, bad & (np.hypot(*np.meshgrid(X, Y)) < 130)) if H == "n" else z; z[z < 15] *= np.clip((z[z < 15] - 5) / 10, 0, 1)      # a few percent is clouds and waves, not ice
                k = [round(float(v), 3) for v in (X[0] - 1.5625, Y[0] + 1.5625)]; grid[H] = {"x0": k[0], "y1": k[1], "w": round(z.shape[1] * 3.125, 3), "h": round(z.shape[0] * 3.125, 3)}
                if bad.mean() > .9: raise ValueError("empty")
                if fine: put(f"{H}{d}h.webp", z, 84)
                put(f"{H}{d}.webp", z.reshape(z.shape[0] // 2, 2, z.shape[1] // 2, 2).mean((1, 3))); return d
            except Exception as e: print("left out", H, d, repr(e)[:160], flush=True)
        with ThreadPoolExecutor(3) as pool: out[H] = [d for d in pool.map(one, have) if d]
        print(H, len(out[H]), "days", out[H][-1:], round(sum(f.stat().st_size for f in D.glob(f"{H}2*")) / 1e6, 1), "MB", flush=True)
    s = json.loads((D / "ice.json").read_text()) if (D / "ice.json").exists() else {}; state(days=out, fine={H: out[H][-FINE:] for H in out}, grid={**s.get("grid", {}), **grid})

def years():
    import tifffile
    Y = D / "y"; Y.mkdir(exist_ok=True); got = {}
    def tif(p, d):
        n = f"{p[0].upper()}_{d:%Y%m%d}_concentration_v4.0.tif"; return tifffile.imread(BytesIO(fetch(f"{NSIDC.format(p=p)}geotiff/{d.year}/{d.month:02d}_{MON[d.month - 1]}/{n}", tries=2))).astype(np.float32)
    def near(p, d, far):                                                # until 1987 there is a map every other day, and some days are missing
        for k in [0] + [s * i for i in range(1, far + 1) for s in (-1, 1)]:
            try: return tif(p, d + dt.timedelta(days=k)), d + dt.timedelta(days=k)
            except Exception: pass
        return None, None
    def draw(p, d, name, far=3):
        f = Y / f"{name}.webp"; j = Y / f"{name}.txt"
        if f.exists() and j.exists(): return j.read_text()
        z, t = near(p, d, far)
        if z is None: return None
        bad = z > 1000; land = np.isin(z, (2530, 2540)); hole = z == 2510; z = np.where(z == 2550, np.nan, z / 10); bad |= ~np.isfinite(z)
        if (bad & ~land & ~hole).mean() > .06: print("too much missing", name, t); return None
        z = full(np.where(bad, 0, z), bad)
        if hole.any():                                                  # the hole at the Pole (large until 1987): smoothly from the ice around it
            g = ndimage.binary_dilation(hole, iterations=1); w = np.where(g, float(z[ndimage.binary_dilation(g, iterations=2) & ~g].mean()), z)
            for _ in range(600): w = np.where(g, ndimage.uniform_filter(w, 3), z)
            z = w
        Image.fromarray(np.clip(np.round(z * 2.5), 0, 250).astype(np.uint8)).save(f, lossless=True, method=6); j.write_text(f"{t:%Y-%m-%d}"); return j.read_text()
    for p in ("north", "south"):
        H = p[0]; last = next(d for k in range(1, 12) if near(p, d := (now - dt.timedelta(days=k)).replace(hour=0), 0)[0] is not None)
        L = {}                                                          # the lowest and the highest day of every year, from NSIDC's own daily numbers
        for r in fetch(f"{NSIDC.format(p=p)}data/{H.upper()}_seaice_extent_daily_v4.0.csv").decode().splitlines()[2:]:
            q = r.split(",")
            try: L.setdefault(int(q[0]), []).append((float(q[3]), dt.datetime(int(q[0]), int(q[1]), int(q[2]))))
            except ValueError: pass
        same = lambda y: last.replace(year=y, day=28) if (last.month, last.day) == (2, 29) and y % 4 else last.replace(year=y)
        for f in Y.glob(f"{H}_today_*"):
            if f.stem.split("_")[2] != f"{last:%m%d}": f.unlink()
        jobs = [("today", y, same(y), f"{H}_today_{last:%m%d}_{y}") for y in range(1979, last.year + 1)]
        for y in range(1979, last.year + 1):
            m = [v for v in L.get(y, []) if v[1].month in ((8, 9, 10) if H == "n" else (1, 2, 3))]; M = [v for v in L.get(y, []) if v[1].month in ((2, 3, 4) if H == "n" else (8, 9, 10))]
            over = (last.month > (10 if H == "n" else 3)) or y < last.year; full2 = (last.month > (4 if H == "n" else 10)) or y < last.year
            if m and over: jobs.append(("low", y, min(m)[1], f"{H}_low_{min(m)[1]:%m%d}_{y}"))
            if M and full2: jobs.append(("high", y, max(M)[1], f"{H}_high_{max(M)[1]:%m%d}_{y}"))
        with ThreadPoolExecutor(6) as pool: res = list(pool.map(lambda j: draw(H == "n" and "north" or "south", j[2], j[3]), jobs))
        day = {f"{d:%Y-%m-%d}": v for y in L for v, d in L[y]}
        for (k, y, d, n), t in zip(jobs, res):
            if t: got.setdefault(H, {}).setdefault(k, []).append([y, t, n, day.get(t)])
        print(p, {k: len(v) for k, v in got[H].items()}, last, flush=True)
    G = {"n": {"x0": -3850, "y1": 5850, "w": 7600, "h": 11200}, "s": {"x0": -3950, "y1": 4350, "w": 7900, "h": 8300}}; state(years=got, gridy=G)

def drift():
    """How the ice moves, for the page that lets the measured ice travel (Freegrass, 27 December 2026: "the ice isn't moving with the wind"): the drift of the US Navy's model, from our own maps in asif-hycom, made small.
    drift/n20261225.webp: cells of 72 km on the frame of hycom.py. Red to the right, green up, 0 to 254 = -90 to 90 km a day; blue how much of the cell has ice in the model (1 to 255); smooth, and filled in a little beyond the edge of the ice. The page takes 0.7 of it (FIT in globe.js, tested against the measured ice)"""
    H = "https://freegrasss.github.io/asif-hycom/"; h = json.loads(fetch(H + "hycom.json")); L = D / "drift"; L.mkdir(exist_ok=True); out = {}
    for p, k in (("n", "drift"), ("s", "S_drift")):
        F = h["fields"][k]; want = sorted(set(F["days"])); last = h["now"]; first = (now - dt.timedelta(days=DAYS)).strftime("%Y-%m-%d"); want = [d for d in want if d >= first]
        def one(d):
            f = L / f"{p}{d.replace('-', '')}.webp"
            if f.exists() and d < last and d not in h.get("redo", []) and np.asarray(Image.open(f))[..., 2].any(): return d
            try: a = np.asarray(Image.open(BytesIO(fetch(f"{H}{d}/{k}.webp", tries=2))).convert("RGB")).astype(np.float32)
            except Exception as e: print("left out", p, d, repr(e)[:120]); return d if f.exists() else None
            n = a.shape[0] // 20; ok = (a[..., 2] > 200).astype(np.float32); lo, hi = F["lo"], F["hi"]; box = lambda q: q[:n * 20, :n * 20].reshape(n, 20, n, 20).mean((1, 3)); w = box(ok); v = [box(np.where(ok > 0, (a[..., c] - 2) / 253 * (hi - lo) + lo, 0)) for c in (0, 1)]
            g = lambda q, r: ndimage.gaussian_filter(q, r); near = g(w, .7); far = g(w, 2.5); m = np.clip(near / .3, 0, 1); r = [np.where(near > .02, g(q, .7) / np.maximum(near, .02), 0) * m + np.where(far > .004, g(q, 2.5) / np.maximum(far, .004), 0) * (1 - m) * np.clip(far / .05, 0, 1) for q in v]
            Image.fromarray(np.dstack([np.clip(np.round((q + 90) / 180 * 254), 0, 254) for q in r] + [np.clip(np.round(near * 255), 1, 255)]).astype(np.uint8)).save(f, lossless=True, method=6); return d
        with ThreadPoolExecutor(3) as pool: out[p] = [d.replace("-", "") for d in pool.map(one, want) if d]
        for f in L.glob(f"{p}*.webp"):
            if f.stem[1:] not in out[p]: f.unlink()
    state(drift=out, driftframe={"n": h["frames"][""], "s": h["frames"]["S_"]}); print("drift", {p: [len(v), v[0], v[-1]] for p, v in out.items()}, round(sum(f.stat().st_size for f in L.glob("*")) / 1e6, 2), "MB", flush=True)

def level():
    """The height of the sea against normal (asked for on the forum, 26 December 2026): NOAA CoastWatch, from the radar satellites, near real time, half a degree here, a map every five days for a year.
    Normal is the DTU15 mean sea surface. The whole ocean has risen since then, so the mean of all the oceans over this year ("rise" in ice.json, metres) is taken off: what is left is where the water piles up and where it is low.
    Green in the picture: 255 where it was measured, 0 where not (land, and under the ice)."""
    import netCDF4 as nc
    L = D / "level"; L.mkdir(exist_ok=True); U = "https://coastwatch.noaa.gov/erddap/griddap/noaacwBLENDEDsshDaily.nc?sla[({t})][(89.875):2:(-89.875)][(-179.875):2:(179.875)]"
    epoch = dt.datetime(2026, 1, 1); last = (now - epoch).days // 5 * 5; want = [epoch + dt.timedelta(days=last - 5 * k) for k in range(74)]; K = Path("work_level"); K.mkdir(exist_ok=True)      # always the same days, so a map is fetched once; the newest two are asked again, because a day comes in late
    def one(t):
        f = K / f"{t:%Y%m%d}.npy"
        if f.exists() and t not in want[:2]: return t
        try:
            raw = fetch(U.format(t=f"{t:%Y-%m-%d}T00:00:00Z"), tries=3, t=200)
            with lock:
                x = nc.Dataset("x", memory=raw); a = np.ma.filled(x["sla"][:].astype(np.float32), np.nan)[0]; la = np.array(x["latitude"][:]); real = dt.datetime(1970, 1, 1) + dt.timedelta(seconds=float(x["time"][0])); x.close()
            if la[0] < la[-1]: a = a[::-1]
            if abs((real - t).days) > 3 or np.isfinite(a).mean() < .4: raise ValueError(f"{real} {np.isfinite(a).mean():.2f}")
            np.save(f, np.roll(a, 360, 1)); return t
        except Exception as e: print("left out", t, repr(e)[:140], flush=True); return t if f.exists() else None
    with ThreadPoolExecutor(2) as pool: have = [t for t in pool.map(one, want) if t][::-1]
    if len(have) < 40: raise SystemExit("too few maps of the sea level")
    A = np.stack([np.load(K / f"{t:%Y%m%d}.npy") for t in have]); w = np.cos(np.radians(90 - (np.arange(360) + .5) / 2))[None, :, None] * (np.abs(90 - (np.arange(360) + .5) / 2) < 60)[None, :, None]; ok = np.isfinite(A); rise = float((np.where(ok, A, 0) * w).sum() / (ok * w).sum())
    F = []
    for f in L.glob("*.webp"): f.unlink()
    for t, a in zip(have, A):
        bad = ~np.isfinite(a); q = full(np.where(bad, 0, a), bad) - rise; r = np.clip(np.round((q + .8) / 1.6 * 255), 0, 255).astype(np.uint8); n = f"{t:%Y%m%d}"
        Image.fromarray(np.dstack([r, np.where(bad, 0, 255).astype(np.uint8), r * 0])).save(L / f"{n}l.webp", lossless=True, method=6); F.append([f"{t:%Y-%m-%dT%H}:00Z", n])
    for f in K.glob("*.npy"):
        if f.stem not in {n for _, n in F}: f.unlink()
    state(level={"frames": F, "r": [-.8, .8, 1], "rise": round(rise, 3)}); print("sea level", len(F), F[0][1], F[-1][1], "rise", round(rise, 3), "m, Nino 3.4:", [round(float(np.nanmean(a[170:190, 380:480]) - rise), 2) for a in A[::12]], flush=True)

def warm():
    """How the Earth warmed up, a map a year since 1880: NASA GISTEMP v4 (land and sea, two degrees), against its own normal of 1951 to 1980. The running year is the mean of the months that are there.
    Green: 255 where there are measurements. The number of every year ("frames": year, file, degrees, months) is NASA's own global mean."""
    import gzip, csv, io, netCDF4 as nc
    L = D / "warm"; L.mkdir(exist_ok=True); x = nc.Dataset("x", memory=gzip.decompress(fetch("https://data.giss.nasa.gov/pub/gistemp/gistemp1200_GHCNv4_ERSSTv5.nc.gz", t=300)))
    a = np.ma.filled(x["tempanomaly"][:].astype(np.float32), np.nan); la, lo = np.array(x["lat"][:]), np.array(x["lon"][:]); T = nc.num2date(x["time"][:], x["time"].units); x.close()
    if la[0] < la[-1]: a = a[:, ::-1]
    a = np.roll(a, -int(np.argmax(lo >= 0)), 2); y = np.array([t.year for t in T]); F, tab = [], {}
    text = fetch("https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv").decode()
    for r in csv.reader(io.StringIO(text)):
        if r and r[0].isdigit(): m = [float(v) for v in r[1:13] if v.strip() and "*" not in v]; tab[int(r[0])] = (float(r[13]) if "*" not in r[13] else round(sum(m) / len(m), 2), len(m))
    B = []                                                            # all years of one place together, for the story of a town (story.js): a file for every band of two degrees, a row a year, 180 cells: (degrees + 12) / 24 * 65535 in red and green, blue 255 where there are measurements
    for Y in range(1880, int(y.max()) + 1):
        q = a[y == Y]; n = np.isfinite(q).sum(0); k = tab.get(Y)
        if not k or k[1] < 3: continue
        need = max(2, round(k[1] * .6)); bad = n < need
        with np.errstate(all="ignore"): m = np.where(bad, 0, np.nansum(q, 0) / np.maximum(n, 1))
        k16 = np.clip(np.round((m + 12) / 24 * 65535), 0, 65535).astype(np.uint16); B.append(np.dstack([k16 >> 8, k16 & 255, np.where(bad, 0, 255)]).astype(np.uint8))
        m = full(m, bad); Image.fromarray(np.dstack([np.clip(np.round((m + 6) / 12 * 255), 0, 255), np.where(bad, 0, 255), m * 0]).astype(np.uint8)).save(L / f"{Y}w.webp", lossless=True, method=6); F.append([Y, str(Y), k[0], k[1]])
    B = np.stack(B); [Image.fromarray(B[:, j]).save(L / f"b{j}.webp", lossless=True, method=6) for j in range(90)]
    state(warm={"frames": F, "r": [-6, 6, 1], "bands": 90}); print("warming", len(F), F[0], F[-2:], a.shape, flush=True)

def sat():
    """The thickness as satellites measure it: CryoSat-2, Sentinel-3 and SMOS, made by AWI for ESA (CS2SMOS v300; free with the source named), a week a file, from the middle of October to the middle of April only.
    One map a winter since 2010: on the date of the newest map, and in the first days of April, when the ice is about its thickest. "sat": [first year of the winter, middle day, file, thousand km3, mean thickness in m].
    A byte is the root of the thickness: metres = 5 * (byte / 255) ** 2. The hole at the Pole is filled from the ice around it."""
    import netCDF4 as nc, subprocess
    F = "ftp://ftp.awi.de/sea_ice/product/cryosat2_smos/v300/nh/"; S = D / "sat"; S.mkdir(exist_ok=True); book = json.loads((S / "book.json").read_text()) if (S / "book.json").exists() else {}
    def ftp(u, t=240): r = subprocess.run(["curl", "-s", "-f", "-m", str(t), "--retry", "2", "-A", "ASIF-Charts/1.0 (https://asif-charts.github.io/)", F + u], capture_output=True); return r.stdout if r.returncode == 0 else b""
    def listing(folder):
        out = {}
        for m in re.finditer(r"\S+_(\d{8})_(\d{8})_\w_v\d+_\d+_l4sit\.nc", ftp(folder, 90).decode("utf8", "ignore")): out[(dt.datetime.strptime(m[1], "%Y%m%d") + dt.timedelta(days=3)).date()] = folder + m[0]
        return out
    x, y = np.meshgrid(-3850 + 12.5 * (np.arange(608) + .5), 5850 - 12.5 * (np.arange(896) + .5)); e = .0818191908426; lo = np.arctan2(x, -y) - np.pi / 4; k = np.hypot(x, y) / 12353.62; ph = np.pi / 2 - 2 * np.arctan(k)
    for _ in range(8): ph = np.pi / 2 - 2 * np.arctan(k * ((1 - e * np.sin(ph)) / (1 + e * np.sin(ph))) ** .0409095954)
    q = lambda s: (1 - e * e) * (s / (1 - e * e * s * s) - np.log((1 - e * s) / (1 + e * s)) / (2 * e)); r = 6378.137 * np.sqrt(np.maximum(q(1.) - q(np.sin(ph)), 0)); u, w = r * np.sin(lo), -r * np.cos(lo)      # its own grid: EASE 2.0, equal areas
    def make(day, path):
        n = f"{day:%Y%m%d}"
        if n in book and (S / f"{n}.webp").exists(): return n
        raw = ftp(path)
        if len(raw) < 1e6: raise ValueError("not downloaded")
        d = nc.Dataset("x", memory=raw); g = lambda v: np.ma.filled(np.squeeze(d[v][:]).astype(np.float32), np.nan); a, c, fl, la, ln = g("sea_ice_thickness"), g("sea_ice_concentration"), g("status_flag"), g("lat"), g("lon"); d.close(); N = a.shape[0]
        if np.nanmax(c) > 1.5: c = c / 100
        coast = (ln > -12) & (ln < 31) & (la < 71.5) & ((ln < 10) | (la > 66.2)); a[coast] = np.nan; ok = np.isfinite(a) & np.isfinite(c) & (a > 0); vol, area = float((a[ok] * c[ok]).sum() * 156.25 / 1e6), float(c[ok].sum() * 156.25 / 1e6)
        water = (fl == 2) & (la < 88.5) & ~ok | coast & (fl != 1); a = np.where(ok, a, np.where(water, 0, np.nan)); a = full(np.nan_to_num(a), ~np.isfinite(a))
        way = min(((np.nanmax(np.abs(ln[tuple(p)] - t)) if np.isfinite(ln[tuple(p)]).all() else 999, flip) for flip, p, t in ((False, np.array([N * 3 // 4, N * 3 // 4]), 45), (True, np.array([N // 4, N * 3 // 4]), 45))))      # row 0 is the top of the map or the bottom: read from its own degrees
        if way[0] > 2: raise ValueError(f"the grid lies in another way {way}")
        j, i = N / 2 + u / 12.5 - .5, N / 2 + (w if way[1] else -w) / 12.5 - .5; z = ndimage.map_coordinates(a, [i, j], order=1, mode="nearest"); z[np.hypot(u, w) > N / 2 * 12.5 - 20] = 0
        Image.fromarray(np.clip(np.round(np.sqrt(np.clip(z, 0, 5) / 5) * 255), 0, 255).astype(np.uint8)).convert("RGB").save(S / f"{n}.webp", quality=88, method=6); book[n] = [round(vol, 2), round(vol / area, 2)]; print("sat", n, book[n], way, flush=True); return n
    new = listing("LATEST/"); last = max(new) if new else None; s = json.loads((D / "ice.json").read_text()).get("sat", {}) if (D / "ice.json").exists() else {}; old = {}
    if not last: raise ValueError("AWI does not answer")
    had = s.get("today", [])
    if had and 0 <= (last - dt.date.fromisoformat(had[-1][1])).days < 7: last = dt.date.fromisoformat(had[-1][1])      # the same date in every winter: moved on once a week, so AWI's server is asked little
    def winter(name, mark):                                             # mark(year the winter starts in) = the day we want
        L = []
        for Y in range(2010, last.year + (last.month > 6)):
            want = mark(Y)
            if want > max(new): continue
            if name in s and any(q[0] == Y and q[1][5:] == s[name][-1][1][5:] and (S / f"{q[2]}.webp").exists() for q in s[name]) and abs((want - dt.date.fromisoformat(next(q[1] for q in s[name] if q[0] == Y))).days) < 3: L.append(next(q for q in s[name] if q[0] == Y)); continue
            try:
                got = dict(new) if want >= min(new) else {}
                for d in (want - dt.timedelta(days=3), want + dt.timedelta(days=3)):
                    k = f"{d.year}/{d.month:02d}/"
                    if not got or k in old: old.setdefault(k, None); old[k] = listing(k) if old[k] is None else old[k]; got.update(old[k])
                near = min(got, key=lambda d: abs((d - want).days))
                if abs((near - want).days) > 4: continue
                n = make(near, got[near]); L.append([Y, f"{near}", n, *book[n]])
            except Exception as err: print("left out", name, Y, repr(err)[:160], flush=True)
        return L
    out = {"today": winter("today", lambda Y: dt.date(Y + (last.month < 7), last.month, last.day if (last.month, last.day) != (2, 29) else 28)), "april": winter("april", lambda Y: dt.date(Y + 1, 4, 5))}
    (S / "book.json").write_text(json.dumps(book)); keep = {q[2] for L in out.values() for q in L}
    for f in S.glob("*.webp"):
        if f.stem not in keep: f.unlink()
    state(sat=out); print("thickness", {k: (len(v), v[-1:]) for k, v in out.items()}, flush=True)

def fires():
    """Hot spots of the last seven days, NASA FIRMS (MODIS on Terra and Aqua), as points of half a degree: [[day, [lon, lat, power in MW, ...]], ...]. Oil fields and volcanoes give hot spots too."""
    import csv, io
    C = {}
    for r in csv.DictReader(io.StringIO(fetch("https://firms.modaps.eosdis.nasa.gov/data/active_fire/modis-c6.1/csv/MODIS_C6_1_Global_7d.csv", t=200).decode())):
        if float(r["confidence"]) < 50: continue
        k = (r["acq_date"], int((float(r["longitude"]) + 180) * 2), int((float(r["latitude"]) + 90) * 2)); q = C.setdefault(k, [0, 0, 0, 0]); f = max(1., float(r["frp"])); q[0] += f; q[1] += f * float(r["longitude"]); q[2] += f * float(r["latitude"]); q[3] += 1
    days = sorted({k[0] for k in C}); out = [[d, [v for k, q in C.items() if k[0] == d for v in (round(q[1] / q[0], 1), round(q[2] / q[0], 1), round(q[0]))]] for d in days]
    if len(C) < 500: raise ValueError(f"only {len(C)}")
    (D / "fires.json").write_text(json.dumps(out, separators=(",", ":"))); print("fires", [(d, len(p) // 3) for d, p in out], flush=True)

if __name__ == "__main__":
    for a in sys.argv[1:]:                                              # what fails keeps its last maps: the folder comes from the cache of the workflow
        t0 = time.time()
        try: {"days": days, "years": years, "level": level, "warm": warm, "drift": drift, "sat": sat, "fires": fires}[a]()
        except (Exception, SystemExit) as e: print("FAILED", a, repr(e)[:300], flush=True)
        print(a, round(time.time() - t0), "s", round(sum(f.stat().st_size for f in D.rglob("*") if f.is_file()) / 1e6, 1), "MB", flush=True)
