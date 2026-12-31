#!/usr/bin/env python3
"""The numbers for the globe (globe.html in asif-charts-demo), the whole world on a grid of one degree, as pictures without loss.
  globe.py weather   NOAA GFS, every 3 hours, two days back and five ahead: <time>.webp (red temperature, green and blue the wind),
                     <time>a, b and c.webp: moist and felt, clouds and heat, gusts and storms (SETS; the forecast of NOAA only), <time>d, k, m, n and q.webp: high in the sky, 700 hPa, 850 hPa (temperature and wind), 500 hPa (height and wind), 70 hPa (wind) and 10 hPa (temperature and wind); 850 and 500 from ECMWF too,
                     <time>j.webp (the wind at 250 hPa, and moisture), <time>v.webp (the vapour that the wind carries: atmospheric rivers; NOAA only), <time>p.webp (pressure in two bytes), <time>r.webp (rain and snow falling, snow on the ground)
  globe.py past      the same maps of NOAA GFS for the days behind us, in the folder past, one degree only. A map that is made is never made again: the workflow keeps the folder in its cache, and every
                     run adds what is new and up to NEW older maps, until there are DAYS days. Highs and lows come from past/centres.json
  globe.py ecmwf | gdps | ukmo   the same maps from ECMWF (open data, the copy at Google), Canada's GDPS and the UK Met Office, in a folder of that name
  globe.py anom      sea temperature against normal, from NOAA's OISST: a year, a map every three days (anom/)
  globe.py sea       the period of the highest waves from NOAA's GFS-Wave every 3 hours (sea/<time>w.webp, half a degree), currents and water temperature from NOAA's RTOFS, a map a day (sea/<time>c.webp, a quarter of a degree)
  globe.py deep      the currents at eight depths, from 100 to 5500 metres, once a day, from the same RTOFS (deep/)
  globe.py air       NASA GEOS-CF, once a day, five days ahead: methane, CO2, carbon monoxide, ozone, NO2, SO2, smoke and dust, a picture each
Row 0 is the most northern row, column 0 begins at Greenwich. The folder h beside the weather maps holds the same in half a degree, for who zooms in. What a byte means is in weather.json and air.json ("r": range, "p": power). Highs and lows are followed from map to map here."""
import datetime as dt, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
OUT = Path("site"); OUT.mkdir(parents=True, exist_ok=True); SITE = "https://freegrasss.github.io/asif-globe/"; BACK, AHEAD, STEP = 48, 120, 3
def fetch(url, start=None, length=None, t=120, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "ASIF Charts (forum.arctic-sea-ice.net companion site)"})
            if start is not None:
                req.add_header("Range", f"bytes={start}-{start + length - 1}")
            with urllib.request.urlopen(req, timeout=t) as r:
                data = r.read()
            if start is None or len(data) == length:
                return data
            last = RuntimeError("short answer")
        except Exception as e:
            last = e
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url}: {last!r}")
now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, minute=0, second=0, microsecond=0)
byte = lambda a, lo, hi, p=1: np.clip(np.round(np.clip((a - lo) / (hi - lo), 0, 1) ** (1 / p) * 255), 0, 255).astype(np.uint8)
save = lambda name, *c: Image.fromarray(np.dstack(c) if len(c) > 1 else c[0]).save(OUT / name, lossless=True, quality=90, method=6)

# ---------------------------------------------------------------- weather
GFS = {("TMP", "2 m above ground"): "t", ("UGRD", "10 m above ground"): "u", ("VGRD", "10 m above ground"): "v", ("ICEC", "surface"): "ice", ("UGRD", "250 mb"): "ju", ("VGRD", "250 mb"): "jv",
       ("PWAT", "entire atmosphere (considered as a single layer)"): "w", ("PRMSL", "mean sea level"): "p", ("PRATE", "surface"): "r", ("SNOD", "surface"): "s", ("HGT", "surface"): "z",
       ("TMP", "850 mb"): "t8", ("UGRD", "850 mb"): "u8", ("VGRD", "850 mb"): "v8", ("HGT", "500 mb"): "h5", ("UGRD", "500 mb"): "u5", ("VGRD", "500 mb"): "v5", ("UGRD", "70 mb"): "u7", ("VGRD", "70 mb"): "v7", ("TMP", "10 mb"): "t1", ("UGRD", "10 mb"): "u1", ("VGRD", "10 mb"): "v1"}
GFS.update({("TMP", "700 mb"): "t7", ("UGRD", "700 mb"): "u3", ("VGRD", "700 mb"): "v3"})
MORE = {("RH", "2 m above ground"): "rh", ("DPT", "2 m above ground"): "dew", ("APTMP", "2 m above ground"): "feel", ("TCDC", "entire atmosphere"): "cloud", ("DLWRF", "surface"): "down", ("TMP", "surface"): "skin",
        ("GUST", "surface"): "gust", ("CAPE", "surface"): "cape", ("CWAT", "entire atmosphere (considered as a single layer)"): "cw"}      # only for the forecast, not for the past (room)
SETS = [("a", "rh", "dew", "feel"), ("b", "cloud", "down", "skin"), ("c", "gust", "cape", "cw")]; MEAN = ("DLWRF",)      # DLWRF is only there as a mean of the last hours
SKY = [("d", "t7", "u3", "v3", "t", "w8"), ("k", "t8", "u8", "v8", "t", "w8"), ("m", "h5", "u5", "v5", "h5", "w5"), ("n", None, "u7", "v7", "t1", "w7"), ("q", "t1", "u1", "v1", "t1", "w1")]      # the letter of the file, its fields, and their ranges in R
R = {"ivt": (-1900, 1900, 1), "t": (-70, 50, 1), "u": (-50, 50, 1), "j": (-120, 120, 1), "w8": (-80, 80, 1), "w5": (-110, 110, 1), "w7": (-120, 120, 1), "w1": (-180, 180, 1), "h5": (450, 610, 1), "t1": (-100, 20, 1), "rh": (0, 100, 1), "dew": (-70, 40, 1), "feel": (-90, 60, 1), "cloud": (0, 100, 1), "down": (50, 500, 1), "skin": (-80, 70, 1), "gust": (0, 60, 1), "cape": (0, 5000, 2), "cw": (0, 3, 2), "acc": (0, 60, 2), "w": (0, 75, 1), "r": (0, 20, 2), "s": (0, 3, 2), "p": (850, 1106, 1), "per": (0, 25, 1), "anom": (-6, 6, 1), "cur": (-3, 3, 2), "sst": (-2, 34, 1), "salt": (5, 40, .4)}
ORDER = [("temp", "t"), ("wind", "u"), ("jet", "ju"), ("rain", "r"), ("acc", "acc"), ("water", "w"), ("river", "qu"), ("press", "p"), ("snow", "s"), ("t850", "t8"), ("z500", "h5"), ("w70", "u7"), ("w10", "u1"), ("t10", "t1"), ("t700", "t7"), ("humid", "rh"), ("dew", "dew"), ("feel", "feel"), ("cloud", "cloud"), ("down", "down"), ("skin", "skin"), ("gust", "gust"), ("cape", "cape"), ("cloudwater", "cw")]
CUT = {}
def share(lo, step, n, a, b, m, turn=False):
    """how much of every cell of the source (centres lo + k * step) lies in each of m equal cells from a to b"""
    key = (round(lo, 5), round(step, 5), n, a, b, m, turn)
    if key not in CUT:
        d = (b - a) / m; e = a + d * np.arange(m); f, g = np.minimum(e, e + d)[:, None], np.maximum(e, e + d)[:, None]; c = lo + step * np.arange(n); h = abs(step) / 2; w = np.zeros((m, n))
        for q in ((-720, -360, 0, 360, 720) if turn else (0,)): w += np.clip(np.minimum(g, c + q + h) - np.maximum(f, c + q - h), 0, None)
        CUT[key] = w.astype(np.float32)
    return CUT[key]
def cells(f, per):
    """f = (numbers, first latitude, step, first longitude, step) to cells of 1/per degree, every cell the mean of what lies in it; what is missing (nan) stays out of the mean"""
    a, la, dla, lo, dlo = f; A, B = share(la, dla, a.shape[0], 90, -90, 180 * per), share(lo, dlo, a.shape[1], 0, 360, 360 * per, True); ok = np.isfinite(a); a = np.where(ok, a, 0).astype(np.float32)
    if ok.all(): q = A @ a @ B.T; return q / (A.sum(1)[:, None] * B.sum(1)[None])
    n = A @ ok.astype(np.float32) @ B.T; full = A.sum(1)[:, None] * B.sum(1)[None]
    with np.errstate(all="ignore"): return np.where(n > .3 * full, (A @ a @ B.T) / n, np.nan)
def grib(data):
    import eccodes as e
    g = e.codes_new_from_message(data); K = lambda k: e.codes_get(g, k); v = e.codes_get_values(g).reshape(K("Nj"), K("Ni")); v = np.where(v == K("missingValue"), np.nan, v); s = 1 if K("jScansPositively") else -1
    f = v, K("latitudeOfFirstGridPointInDegrees"), s * K("jDirectionIncrementInDegrees"), K("longitudeOfFirstGridPointInDegrees"), K("iDirectionIncrementInDegrees"); e.codes_release(g); return f
def two(p, fine):                                                       # pressure in two bytes; the fine maps in steps of 1/32 hPa, a lot smaller
    w = np.clip(np.round((p - 850) * 256), 0, 65535).astype(np.uint16); w = (w + 4) & 0xfff8 if fine else w; return (w >> 8).astype(np.uint8), (w & 255).astype(np.uint8)
def write(folder, n, raw, fine=True):
    """raw: name -> field, in the units of R. Writes the maps of one degree and of half a degree, gives back those of one degree"""
    out = {}
    for per, sub in ((1, folder), (2, folder + "h/"))[:1 + fine]:
        (OUT / sub).mkdir(parents=True, exist_ok=True); g = {k: np.nan_to_num(cells(f, per)) for k, f in raw.items()}; o = np.zeros((180 * per, 360 * per), np.uint8); out = out or g; b = lambda k, r: byte(g[k], *R[r]) if k in g else o
        save(sub + n + ".webp", b("t", "t"), b("u", "u"), b("v", "u"))
        if "ju" in g or "w" in g: save(sub + n + "j.webp", b("ju", "j"), b("jv", "j"), b("w", "w"))
        if "qu" in g: save(sub + n + "v.webp", b("qu", "ivt"), b("qv", "ivt"), o)
        for f, a, u, v, ra, rw in SKY:
            if u in g and (per == 1 or f in "dkm"): save(sub + n + f + ".webp", b(a, ra) if a else o, b(u, rw), b(v, rw))      # so high up the air is smooth: no finer maps of 70 and 10 hPa
        for f, *q in SETS:
            if q[0] in g: save(sub + n + f + ".webp", *(b(x, x) for x in q))
        save(sub + n + "p.webp", *two(g["p"], per > 1), o)
        if "r" in g: save(sub + n + "r.webp", b("r", "r"), b("s", "s"), b("acc", "acc"))
    return out
def far(a, b): p, q = np.radians(a[:2]), np.radians(b[:2]); return 6371 * np.arccos(np.clip(np.sin(p[1]) * np.sin(q[1]) + np.cos(p[1]) * np.cos(q[1]) * np.cos(p[0] - q[0]), -1, 1))
def centres(p, land):
    """highs and lows: the lowest or highest spot within 1000 km, clearly deeper or higher than around it, not over high land (there the pressure at sea level is only a sum on paper)"""
    big = np.vstack([np.roll(p, 180, 1)[:12][::-1], p, np.roll(p, 180, 1)[-12:][::-1]]); big = np.hstack([big[:, -60:], big, big[:, :60]]); from math import cos, radians; out = []
    k = np.array([1, 2, 1]) / 4
    for _ in range(3): big[1:-1] = k[0] * big[:-2] + k[1] * big[1:-1] + k[2] * big[2:]; big[:, 1:-1] = k[0] * big[:, :-2] + k[1] * big[:, 1:-1] + k[2] * big[:, 2:]
    for y in range(8, 172):
        la = 89.5 - y; h = 7; w = min(58, int(h / max(.12, cos(radians(la))))); Y = y + 12
        for sign, kind in ((1, "L"), (-1, "H")):
            row = sign * big[Y, 60:420]; near = row <= np.minimum(np.minimum(sign * big[Y - 1, 60:420], sign * big[Y + 1, 60:420]), np.minimum(sign * big[Y, 59:419], sign * big[Y, 61:421]))
            for x in np.where(near)[0]:
                box = sign * big[Y - h:Y + h + 1, 60 + x - w:61 + x + w]; v = sign * big[Y, 60 + x]
                if v > box.min() + 1e-9: continue
                edge = np.concatenate([box[0], box[-1], box[:, 0], box[:, -1]]).min() - v
                if edge < (4 if kind == "L" else 2.5) or land[y, x] > 1300 or (kind == "H" and p[y, x] < 1020) or (kind == "L" and p[y, x] > 1008): continue
                out.append([kind, x + .5, la, float(p[y, x])])
    return out
def follow(maps):
    """the same centre in the next map: the nearest of its kind within 550 km (3 hours); one map may be missed"""
    tracks = []
    for i, m in enumerate(maps):
        free = list(m); live = sorted((far(c[1:3], t["at"][-1][1:3]), a, b) for a, t in enumerate(tracks) if i - t["at"][-1][0] <= 2 for b, c in enumerate(m) if c[0] == t["k"]); A, B = set(), set()
        for d, a, b in live:
            if d > 550 or a in A or b in B: continue
            tracks[a]["at"].append([i, m[b][1], m[b][2], m[b][3]]); A.add(a); B.add(b)
        tracks += [{"k": c[0], "at": [[i, *c[1:]]]} for b, c in enumerate(m) if b not in B]
    keep = [t for t in tracks if t["at"][-1][0] - t["at"][0][0] >= 5]
    for t in keep:                                                      # a calm path: the mean of five maps, on the ball
        a = np.array(t["at"]); lo, la = np.radians(a[:, 1]), np.radians(a[:, 2]); v = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]; s = np.array([v[max(0, j - 2):j + 3].mean(0) for j in range(len(v))]); s /= np.linalg.norm(s, axis=1)[:, None]
        t["at"] = [[int(q[0]), round(float(np.degrees(np.arctan2(c[1], c[0]))) % 360, 1), round(float(np.degrees(np.arcsin(c[2]))), 1), round(q[3])] for q, c in zip(a, s)]
    return keep
GFS_URL = "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{r:%Y%m%d}/{r:%H}/{w}".format; zero = now.replace(hour=now.hour // 3 * 3)
def newest(url, every=6, back=6):
    """the newest run that is there; url(run) is something that only a complete run has"""
    run = now.replace(hour=now.hour // every * every)
    for _ in range(back):
        try: fetch(url(run), tries=2, t=60); return run
        except Exception as e: print("not there:", url(run)[-90:], repr(e)[-120:], flush=True); run -= dt.timedelta(hours=every)
    raise RuntimeError("no run found")
def step_of(t, run, every=6, spin=3):                                   # what has been comes from the first hours of older runs
    r = run if t > run else t - dt.timedelta(hours=spin); r = r.replace(hour=r.hour // every * every); return r, int((t - r).total_seconds() // 3600)
def pieces(url, want):                                                  # only the wanted fields of a GRIB file at NOAA
    rows = [l.split(":") for l in fetch(url + ".idx").decode().splitlines()]; got = {}
    for i, q in enumerate(rows):
        k = want.get((q[3], q[4]))
        if k and k not in got and (" ave " not in q[5] or q[3] in MEAN): a = int(q[1]); got[k] = grib(fetch(url, a, int(rows[i + 1][1]) - a))
    return got
gfs = lambda r, s: GFS_URL(r=r, w=f"atmos/gfs.t{r:%H}z.pgrb2.0p25.f{s:03d}")
scale = lambda f, k, plus=0: (f[0] * k + plus, *f[1:])
def high():                                                             # how high the land is, for the highs and lows
    r = newest(lambda r: gfs(r, 0) + ".idx"); return np.nan_to_num(cells(pieces(gfs(r, 0), {("HGT", "surface"): "z"})["z"], 1))
def make(folder, run, read, src, workers=6):
    """every 3 hours, two days back and five ahead; a map that can't be read is left out"""
    land = high()
    def one(h):
        t = zero + dt.timedelta(hours=h); n = f"{t:%Y%m%d%H}"
        try: raw = read(t); g = write(folder, n, raw)
        except Exception as e: print("left out", t, repr(e)[:160], flush=True); return None
        return f"{t:%Y-%m-%dT%H}:00Z", n, centres(g["p"].astype(float).copy(), land), [k for k, q in ORDER if q in raw], {k: (round(float(np.nanmin(a)), 2), round(float(np.nanmax(a)), 2)) for k, a in g.items()}
    with ThreadPoolExecutor(workers) as pool: rows = list(pool.map(one, range(-BACK, AHEAD + 1, STEP)))
    hl = follow([r[2] if r else [] for r in rows]); at = {i: j for j, i in enumerate(i for i, r in enumerate(rows) if r)}; good = [r for r in rows if r]
    if len(good) < 45: raise SystemExit(f"{src}: only {len(good)} maps, not used")
    for q in hl: q["at"] = [[at[c[0]], *c[1:]] for c in q["at"] if c[0] in at]
    (OUT / folder / "weather.json").write_text(json.dumps({"now": f"{zero:%Y-%m-%dT%H}:00Z", "run": f"{run:%Y-%m-%dT%H}:00Z", "src": src, "r": R, "fine": 1, "layers": [k for k, _ in ORDER if all(k in r[3] for r in good)], "frames": [r[:2] for r in good], "hl": [q for q in hl if len(q["at"]) > 1]}, separators=(",", ":")))
    print(src, run, len(good), "maps", len(hl), "centres; last map:", good[-1][4]); [print("  ", sub, round(sum(f.stat().st_size for f in (OUT / sub).glob("2*.webp")) / 1e6, 1), "MB") for sub in (folder or ".", folder + "h")]
LEVELS = (1000, 950, 900, 850, 800, 750, 700, 650, 600, 550, 500, 400, 300)
def vapour(r, s):
    """The water vapour that the wind carries, east and north, in kg per metre per second: humidity times wind, added up over the pressure levels from the ground
    to 300 hPa and divided by gravity (IVT, the measure for atmospheric rivers; scale of Ralph and others 2019, doi 10.1175/BAMS-D-18-0023.1). From the maps of half a degree."""
    g = pieces(GFS_URL(r=r, w=f"atmos/gfs.t{r:%H}z.pgrb2.0p50.f{s:03d}"), {("PRES", "surface"): "ps", **{(q, f"{l} mb"): (q, l) for q in ("SPFH", "UGRD", "VGRD") for l in LEVELS}})
    if len(g) != 1 + 3 * len(LEVELS): raise RuntimeError(f"vapour: {len(g)} fields")
    ps = g["ps"][0]; out = {}
    for k, w in (("qu", "UGRD"), ("qv", "VGRD")):
        total = 0
        for low, up in zip(LEVELS, LEVELS[1:]):                          # a level under the ground does not count
            thick = np.clip(ps - up * 100, 0, (low - up) * 100); total = total + thick * (g["SPFH", low][0] * g[w, low][0] + g["SPFH", up][0] * g[w, up][0]) / 2
        out[k] = ((total + np.clip(ps - 1e5, 0, None) * g["SPFH", 1000][0] * g[w, 1000][0]) / 9.80665, *g["ps"][1:])
    return out
def fell(r, s):
    """what fell in the last three hours, in mm. NOAA adds it up in boxes of six hours: halfway the box it is there as it is, at the end of the box the first half goes off"""
    def box(s):
        rows = [l.split(":") for l in fetch(gfs(r, s) + ".idx").decode().splitlines()]; got = {}
        for i, q in enumerate(rows):
            if q[3] == "APCP" and q[5].endswith("hour acc fcst"): a, b = q[5].split()[0].split("-"); got.setdefault(int(a), (int(q[1]), int(rows[i + 1][1])))
        return got
    get = lambda s, p: grib(fetch(gfs(r, s), p[0], p[1] - p[0])); now3 = box(s)
    if s - 3 in now3: return get(s, now3[s - 3])
    f, g = get(s, now3[s - 6]), get(s - 3, box(s - 3)[s - 6]); return (np.clip(f[0] - g[0], 0, None), *f[1:])
def noaa(t, run, more=False):
    r, s = step_of(t, run); g = pieces(gfs(r, s), {**GFS, **(MORE if more else {})}); g.pop("z"); g["t"], g["p"], g["r"] = scale(g["t"], 1, -273.15), scale(g["p"], .01), scale(g["r"], 3600)
    g["h5"] = scale(g["h5"], .1); g.update({k: scale(g[k], 1, -273.15) for k in ("t7", "t8", "t1", "dew", "feel", "skin") if k in g}); g.update(vapour(r, s)); g["acc"] = fell(r, s); return g
def shore():                                                            # where GFS has land, a quarter of a degree
    if "land" not in CUT: q = newest(lambda r: gfs(r, 0) + ".idx"); CUT["land"] = pieces(gfs(q, 0), {("LAND", "surface"): "l"})["l"][0] > .5
    return CUT["land"]
def icy(ice):
    """The ice, a quarter of a degree. On land there is none, and a sharp step from ice to none at the coast would draw an ice edge along every shore: so the land beside the sea gets the ice of the sea next to it, and the page draws no edge on land
    (Freegrass, 25 December 2026: "people will think that the ice edge on the ocean is further out too"). """
    a = np.where(shore(), np.nan, np.nan_to_num(ice[0])); return byte(np.nan_to_num(spread(cells((a, *ice[1:]), 4), 14)), 0, 1)
DAYS, NEW, MADE = 92, 240, "2: with what fell in three hours"      # another MADE: everything of the past is made again
def past():
    run = newest(lambda r: gfs(r, 12) + ".idx"); box = OUT / "past"; box.mkdir(exist_ok=True); book = box / "centres.json"; note = box / "made.txt"; have = json.loads(book.read_text()) if book.exists() and note.exists() and note.read_text() == MADE else {}; note.write_text(MADE); land = high(); t0 = time.time()
    last = run.replace(hour=run.hour // 3 * 3); want = [last - dt.timedelta(hours=3 * k) for k in range(DAYS * 8)]; keep = {f"{t:%Y%m%d%H}" for t in want}; letters = ["", "j", "v", "p", "r"] + [q[0] for q in SKY]
    for f in box.glob("2*.webp"):
        if f.name[:10] not in keep: f.unlink()
    have = {n: c for n, c in have.items() if n in keep and all((box / f"{n}{q}.webp").exists() for q in letters + ["i"] * (n[8:] == "12"))}
    def one(t):
        n = f"{t:%Y%m%d%H}"
        if time.time() - t0 > 1300: return None
        try: raw = noaa(t, run); ice = raw.pop("ice"); t.hour == 12 and save(f"past/{n}i.webp", icy(ice)); g = write("past/", n, raw, False); return n, centres(g["p"].astype(float).copy(), land)
        except Exception as e: print("left out", t, repr(e)[:160], flush=True); return None
    todo = [t for t in want if f"{t:%Y%m%d%H}" not in have][:NEW]
    with ThreadPoolExecutor(6) as pool: made = [q for q in pool.map(one, todo) if q]
    def again(f):                                                       # the ice of before 25 December was a degree coarse
        t = dt.datetime.strptime(f.name[:10], "%Y%m%d%H"); q, k = step_of(t, run)
        try: save(f"past/{f.name}", icy(pieces(gfs(q, k), {("ICEC", "surface"): "ice"})["ice"]))
        except Exception as e: print("ice left out", t, repr(e)[:120], flush=True)
    coarse = [f for f in box.glob("2*i.webp") if Image.open(f).width != 1440]
    with ThreadPoolExecutor(6) as pool: list(pool.map(again, coarse))
    print("ice made again:", len(coarse), flush=True)
    have.update(made); book.write_text(json.dumps(have, separators=(",", ":"))); names = []
    for t in want:                                                      # without a hole of more than half a day: what lies behind such a hole waits until it is filled
        n = f"{t:%Y%m%d%H}"
        if n in have: names.append((t, n))
        elif names and (names[-1][0] - t).total_seconds() > 12 * 3600: break
    names.reverse()
    if len(names) < 16: raise SystemExit("too few maps of the past")
    (box / "weather.json").write_text(json.dumps({"now": f"{zero:%Y-%m-%dT%H}:00Z", "run": f"{run:%Y-%m-%dT%H}:00Z", "src": "NOAA GFS", "r": R, "layers": [k for k, q in ORDER if q not in MORE.values()], "ice": [n for _, n in names if n[8:] == "12"], "frames": [[f"{t:%Y-%m-%dT%H}:00Z", n] for t, n in names], "hl": follow([have[n] for _, n in names])}, separators=(",", ":")))
    print("new", len(made), "of", len(todo), "| from", names[0][1], "to", names[-1][1], len(names), "maps |", round(sum(f.stat().st_size for f in box.iterdir()) / 1e6), "MB,", round(time.time() - t0), "s")
def places():
    """the cells of a quarter of a degree with a town (GeoNames, more than 15,000 people) or a capital in it"""
    text = fetch("https://asif-charts.github.io/data/places.txt").decode(); P = [(float(q[3]), float(q[4])) for q in (l.split("|") for l in text.splitlines()) if len(q) > 4 and len(q[2]) == 2]; P += [(c[1], c[2]) for c in json.loads(fetch("https://asif-charts.github.io/data/borders.json"))["cities"]]
    C = np.array(sorted({(int(np.clip(round((90 - la) * 4), 0, 720)), int(round(lo % 360 * 4)) % 1440) for lo, la in P})); return C
def point(f, q): a, la, dla, lo, dlo = f; return np.nan_to_num(a[np.clip(np.round((90 - q[:, 0] / 4 - la) / dla).astype(int), 0, a.shape[0] - 1), np.round((q[:, 1] / 4 - lo) / dlo).astype(int) % a.shape[1]])
class Near:
    """keeps the numbers of the towns while the maps are made; nothing here may stop the maps"""
    def __init__(self, folder):
        self.folder, self.rows, self.C = folder, {}, None
        try: self.C = places()
        except Exception as e: print("no places", repr(e)[:200], flush=True)
    def add(self, t, g):
        if self.C is not None: self.rows[t] = {k: point(g[k], self.C) for k in ("t", "u", "v", "acc") if k in g}
    def save(self):
        try: self.C is not None and towns(self.C, self.rows, self.folder)
        except Exception as e: print("no towns this time", repr(e)[:200], flush=True)
def towns(C, rows, folder=""):
    """The weather of five days for every town and capital (Freegrass, 27 December 2026: "When I click on brussels or amsterdam, I'm not getting the same awesome weather pop up"). Of every cell of a quarter of a degree with
    a place in it one row in towns/<x>_<y>.webp (tiles of ten degrees, x from Greenwich east, y from the North Pole): first the number of the cell (y * 1440 + x, in three bytes), then for every map temperature + 100 in
    steps of 1/256 degree (two bytes; 0 = missing) and wind in quarters of m/s, then again for every map where the wind comes from (of 255), what fell in three hours (root, 60 mm = 255), nothing. The page looks it up itself."""
    y, x = C.T; T = sorted(t for t in rows if len(rows[t]) == 4); n = len(T); A = np.zeros((len(C), 1 + 2 * n, 3), np.uint8); i = y * 1440 + x; A[:, 0] = np.stack([i >> 16, i >> 8 & 255, i & 255], 1)
    for k, t in enumerate(T):
        g = rows[t]; w = np.clip(np.round((g["t"] + 100) * 256), 1, 65535).astype(int); A[:, 1 + k] = np.stack([w >> 8, w & 255, np.clip(np.round(np.hypot(g["u"], g["v"]) * 4), 0, 255)], 1); A[:, 1 + n + k] = np.stack([np.round(np.degrees(np.arctan2(-g["u"], -g["v"])) % 360 / 360 * 255), np.round(np.sqrt(np.clip(g["acc"], 0, 60) / 60) * 255), 0 * g["u"]], 1)
    D = OUT / folder / "towns"; D.mkdir(parents=True, exist_ok=True); [f.unlink() for f in D.glob("*.webp")]
    for a, b in sorted({(int(q), int(r)) for q, r in zip(x // 40, np.minimum(y // 40, 17))}): m = (x // 40 == a) & (np.minimum(y // 40, 17) == b); Image.fromarray(A[m]).save(D / f"{a}_{b}.webp", lossless=True, method=4)
    (D / "towns.json").write_text(json.dumps({"frames": [f"{t:%Y-%m-%dT%H}:00Z" for t in T]})); print("towns", len(C), "cells", n, "maps", round(sum(f.stat().st_size for f in D.iterdir()) / 1e6, 1), "MB", flush=True)
def weather():
    run = newest(lambda r: gfs(r, AHEAD + 12) + ".idx"); near = Near("")
    def read(t):
        g = noaa(t, run, True); ice = g.pop("ice")
        if t == zero: save("ice.webp", icy(ice))
        near.add(t, g); return g
    make("", run, read, "NOAA GFS")
    near.save()

# ---------------------------------------------------------------- other models
EC = lambda r, s: f"https://storage.googleapis.com/ecmwf-open-data/{r:%Y%m%d}/{r:%H}z/ifs/0p25/oper/{r:%Y%m%d%H}0000-{s}h-oper-fc"
def ec(r, s, want):                                                     # want: (name, level) -> our name
    out = {}
    for l in fetch(EC(r, s) + ".index").decode().splitlines():
        q = json.loads(l); k = want.get((q["param"], q.get("levelist", "")))
        if k: out[k] = grib(fetch(EC(r, s) + ".grib2", q["_offset"], q["_length"]))
    return out
def ecmwf():
    run = newest(lambda r: EC(r, AHEAD + 12) + ".index"); near = Near("ecmwf")
    def read(t):
        r, s = step_of(t, run); before = ec(r, s - 3, {("tp", ""): "q"})["q"][0] if s > 3 else 0; g = ec(r, s, {("tp", ""): "acc", ("2t", ""): "t", ("10u", ""): "u", ("10v", ""): "v", ("u", "250"): "ju", ("v", "250"): "jv", ("tcwv", ""): "w", ("msl", ""): "p", ("tprate", ""): "r", ("sd", ""): "s", ("rsn", ""): "d", ("t", "850"): "t8", ("u", "850"): "u8", ("v", "850"): "v8", ("t", "700"): "t7", ("u", "700"): "u3", ("v", "700"): "v3", ("gh", "500"): "h5", ("u", "500"): "u5", ("v", "500"): "v5"}); g["t7"], g["t8"], g["h5"] = scale(g["t7"], 1, -273.15), scale(g["t8"], 1, -273.15), scale(g["h5"], .1)
        g["t"], g["p"], g["r"] = scale(g["t"], 1, -273.15), scale(g["p"], .01), scale(g["r"], 3600); g["acc"] = (np.clip(g["acc"][0] - before, 0, None) * 1000, *g["acc"][1:]); d = g.pop("d")[0]; g["s"] = (g["s"][0] * 1000 / np.clip(np.nan_to_num(d, nan=300), 50, 900), *g["s"][1:]); near.add(t, g); return g      # snow as deep as it lies, not as water
    make("ecmwf/", run, read, "ECMWF"); near.save()
def gdps():
    def url(r, s, w): return f"https://dd.weather.gc.ca/{r:%Y%m%d}/WXO-DD/model_gdps/15km/{r:%H}/{s:03d}/{r:%Y%m%dT%H}Z_MSC_GDPS_{w}_LatLon0.15_PT{s:03d}H.grib2"
    run = newest(lambda r: url(r, AHEAD + 12, "Pressure_MSL"), 12, 4); names = {"t": "AirTemp_AGL-2m", "u": "WindU_AGL-10m", "v": "WindV_AGL-10m", "ju": "WindU_IsbL-0250", "jv": "WindV_IsbL-0250", "p": "Pressure_MSL", "r": "PrecipRate_Sfc", "s": "SnowDepth_Sfc"}
    def read(t):
        r, s = step_of(t, run, 12); g = {k: grib(fetch(url(r, s, w))) for k, w in names.items()}; g["t"], g["p"], g["r"] = scale(g["t"], 1, -273.15), scale(g["p"], .01), scale(g["r"], 3600); return g
    make("gdps/", run, read, "Canada GDPS", 4)
def ukmo():
    import netCDF4 as nc
    def url(r, s, w): t = r + dt.timedelta(hours=s); return f"https://met-office-atmospheric-model-data.s3.amazonaws.com/global-deterministic-10km/{r:%Y%m%dT%H}00Z/{t:%Y%m%dT%H}00Z-PT{s:04d}H00M-{w}.nc"
    run = newest(lambda r: url(r, AHEAD + 12, "pressure_at_mean_sea_level"), 12, 4)
    def field(r, s, w):
        d = nc.Dataset("x", memory=fetch(url(r, s, w))); v = next(x for x in d.variables.values() if x.ndim == 2 and x.shape[1] > 999); la, lo = d["latitude"][:], d["longitude"][:]; f = np.ma.filled(v[:].astype(np.float32), np.nan), float(la[0]), float(la[-1] - la[0]) / (len(la) - 1), float(lo[0]), float(lo[-1] - lo[0]) / (len(lo) - 1); d.close(); return f
    lock = __import__("threading").Lock()                               # the netCDF library can do only one file at a time
    def read(t):
        r, s = step_of(t, run); data = {}
        with lock: g = {k: field(r, s, w) for k, w in {"t": "temperature_at_screen_level", "p": "pressure_at_mean_sea_level", "r": "precipitation_rate", "f": "wind_speed_at_10m", "d": "wind_direction_at_10m"}.items()}
        f, d = g.pop("f"), np.radians(g.pop("d")[0]); g["u"], g["v"] = (-f[0] * np.sin(d), *f[1:]), (-f[0] * np.cos(d), *f[1:]); g["t"], g["p"], g["r"] = scale(g["t"], 1, -273.15), scale(g["p"], .01), scale(g["r"], 3.6e6); return g
    make("ukmo/", run, read, "UK Met Office", 2)

# ---------------------------------------------------------------- the sea
signed = lambda a, m, p: np.clip(np.round(128 + 127 * np.sign(a) * np.clip(np.abs(a) / m, 0, 1) ** (1 / p)), 1, 255)
def spread(a, n=6):                                                     # give the land beside the sea the value of the sea, so that a smooth picture has no false edge there
    a = a.copy()
    for _ in range(n):
        q = np.pad(a, 1, constant_values=np.nan); q[1:-1, 0], q[1:-1, -1] = a[:, -1], a[:, 0]; near = np.stack([q[:-2, 1:-1], q[2:, 1:-1], q[1:-1, :-2], q[1:-1, 2:]]); ok = np.isfinite(near); k = ok.sum(0); hole = ~np.isfinite(a) & (k > 0); a[hole] = (np.where(ok, near, 0).sum(0) / np.maximum(k, 1))[hole]
    return a
def sea():
    (OUT / "sea").mkdir(exist_ok=True)
    # the peak wave period (Freegrass, 25 December 2026): long waves run ahead of the storm that made them, right across an ocean. Colours only: moving lines for waves were tried and did not work
    waves, wr = [], None; url = lambda r, s: GFS_URL(r=r, w=f"wave/gridded/gfswave.t{r:%H}z.global.0p25.f{s:03d}.grib2")
    try:
        wr = newest(lambda r: url(r, AHEAD + 12) + ".idx")
        def wave(h):
            t = zero + dt.timedelta(hours=h)
            try: T = cells(pieces(url(*step_of(t, wr)), {("PERPW", "surface"): "T"})["T"], 2)
            except Exception as e: print("left out", t, repr(e)[:160], flush=True); return None
            n = f"{t:%Y%m%d%H}"; save(f"sea/{n}w.webp", byte(np.nan_to_num(spread(T, 3)), *R["per"])); return f"{t:%Y-%m-%dT%H}:00Z", n, round(float(np.nanmax(T)), 1)
        with ThreadPoolExecutor(6) as pool: waves = [r for r in pool.map(wave, range(-BACK, AHEAD + 1, STEP)) if r]
        print("waves", len(waves), "longest", max(r[2] for r in waves), "s", round(sum(f.stat().st_size for f in OUT.glob("sea/*w.webp")) / 1e6, 1), "MB", flush=True)
    except Exception as e: print("no waves this time", repr(e)[:200], flush=True); waves = []
    # currents and water temperature: NOAA's ocean model RTOFS, one run a day, a twelfth of a degree, brought back to a quarter. (ECMWF has currents too, but none under the ice.)
    import netCDF4 as nc; from scipy.spatial import cKDTree
    rt = lambda r, s: f"https://nomads.ncep.noaa.gov/pub/data/nccf/com/rtofs/prod/rtofs.{r:%Y%m%d}/rtofs_glo_2ds_f{s:03d}_prog.nc"; day = now.replace(hour=0); cr = None
    for _ in range(4):
        try: fetch(rt(day, 156), 0, 8, t=60, tries=2); cr = day; break
        except Exception as e: print("not there:", day, repr(e)[-120:]); day -= dt.timedelta(days=1)
    noon = zero.replace(hour=12); land = None; days = []; near = None; ball = lambda la, lo: np.stack([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))], -1)
    for k in range(-3, 7) if cr else ():
        t = noon + dt.timedelta(days=k)
        if not (-BACK - 24 < (t - zero).total_seconds() / 3600 < AHEAD + 24): continue
        r = min(cr, t.replace(hour=0)); s = int((t - r).total_seconds() // 3600)
        try: d = nc.Dataset("x", memory=fetch(rt(r, s), t=300, tries=3))
        except Exception as e: print("left out", t, repr(e)[:160], flush=True); continue
        if near is None:                                                # which points of the model lie in which cell; close to the Pole, where the cells are tiny, the nearest four
            la, lo = np.ma.filled(d["Latitude"][:], np.nan).astype(float).ravel(), np.ma.filled(d["Longitude"][:], np.nan).astype(float).ravel() % 360; cell = np.clip(((90 - la) * 4).astype(int), 0, 719) * 1440 + np.clip((lo * 4).astype(int), 0, 1439); top = 48
            far_n = np.flatnonzero(la > 77); y, x = np.mgrid[0:top, 0:1440]; dist, idx = cKDTree(ball(la[far_n], lo[far_n])).query(ball(90 - (y.ravel() + .5) / 4, (x.ravel() + .5) / 4), 4); near = far_n[idx]
        def bring(name):
            q = np.ma.filled(np.squeeze(d[name][:]).astype(float), np.nan).ravel(); q[np.abs(q) > 100] = np.nan; ok = np.isfinite(q); n = np.bincount(cell, ok, 720 * 1440); out = np.bincount(cell, np.where(ok, q, 0), 720 * 1440); whole = np.bincount(cell, minlength=720 * 1440)
            with np.errstate(all="ignore"): out = np.where(n >= .5 * np.maximum(whole, 1), out / n, np.nan).reshape(720, 1440); p = q[near]; m = np.isfinite(p).sum(1); out[:top] = np.where(m > 1, np.nansum(p, 1) / np.maximum(m, 1), np.nan).reshape(top, 1440)
            return out
        U, V, S = bring("u_velocity"), bring("v_velocity"), bring("sst"); salt = next((k for k in ("sss", "salinity") if k in d.variables), None); salt = bring(salt) if salt else None; d.close(); ok = np.isfinite(U) & np.isfinite(V)
        n = f"{t:%Y%m%d%H}"
        if salt is not None: save(f"sea/{n}s.webp", byte(np.nan_to_num(spread(salt, 6), nan=5), *R["salt"])); print("salt", " ".join(f"{v:.1f}" for v in np.nanpercentile(salt, [0, 1, 50, 99, 100])), flush=True)
        save(f"sea/{n}c.webp", *(np.where(ok, signed(q, 3, 2), 0).astype(np.uint8) for q in (np.nan_to_num(U), np.nan_to_num(V))), byte(np.nan_to_num(spread(S, 6), nan=-2), *R["sst"])); days.append([f"{t:%Y-%m-%dT%H}:00Z", n]); print("currents", n, "run", f"{r:%d}", s, "fastest", round(float(np.nanmax(np.hypot(U, V))), 2), "sea", round(float(ok.mean()), 3), "water", round(float(np.nanmin(S)), 1), round(float(np.nanmax(S)), 1), flush=True)
        if land is None: land = ok; save("sea/land.webp", (~ok * 255).astype(np.uint8))
    print("currents", round(sum(f.stat().st_size for f in OUT.glob("sea/*c.webp")) / 1e6, 1), "MB"); run = cr
    if not days: raise SystemExit("no currents this time: the old ones stay (carry.py)")
    (OUT / "sea" / "sea.json").write_text(json.dumps({"run": f"{run:%Y-%m-%dT%H}:00Z", "crun": f"{cr:%Y-%m-%dT%H}:00Z", "r": {k: R[k] for k in ("cur", "sst", "per", "salt")}, "salt": int(any(OUT.glob("sea/*s.webp"))), "wrun": f"{wr:%Y-%m-%dT%H}:00Z" if wr else "", "waves": [r[:2] for r in waves], "currents": days}, separators=(",", ":")))

# ---------------------------------------------------------------- the currents deep in the sea
DEEP = (100, 400, 1000, 2000, 3000, 4000, 5000, 5500)
# the warmth and the salt at the same depths (Freegrass, 31 December 2026: "There no depth for ocean temps on the globe, only for currents. And can we get salinity too at depth?"): what a byte means, per depth. Two maps only, the first and the last day, because deep down hardly anything changes in five days, and room is short
TS = {100: ((-2, 31, 1.5), (30, 40, .8)), 400: ((-2, 22, 1.7), (33, 39.5, 1)), 1000: ((-2, 15, 1.8), (33.8, 37, 1))}; TSD = ((-1.5, 4.5, 1), (34.4, 35.1, 1))
class Far:
    """a file on the web that h5py can read: what we need is fetched in a few large pieces, because NOMADS allows 120 questions a minute"""
    def __init__(self, url):
        self.url, self.at, self.have, self.asked = url, 0, [], 0
        q = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ASIF Charts (forum.arctic-sea-ice.net companion site)"}); self.size = int(urllib.request.urlopen(q, timeout=60).headers["Content-Length"])
    def bring(self, a, n): n = min(n, self.size - a); self.have.append((a, fetch(self.url, a, n, t=300))); self.asked += 1; time.sleep(.5)
    def read(self, n=-1):
        n = self.size - self.at if n < 0 else min(n, self.size - self.at); a = self.at
        for _ in range(2):
            for b, d in reversed(self.have):
                if b <= a and a + n <= b + len(d): self.at += n; return d[a - b:a - b + n]
            self.bring(a, max(n, 1 << 20))
    def readinto(self, b): d = self.read(len(b)); b[:len(d)] = d; return len(d)
    def seek(self, o, how=0): self.at = o if how == 0 else self.at + o if how == 1 else self.size + o; return self.at
    def tell(self): return self.at
    def readable(self): return True
    def seekable(self): return True
    def writable(self): return False
    def flush(self): pass
def deep():
    """the currents at eight depths, a map a day, from NOAA's RTOFS (deep/<time>c<depth>.webp, a quarter of a degree; deep/land<depth>.webp: where the sea is not that deep). Made once for every run: the workflow keeps the folder in its cache"""
    import h5py; from scipy.spatial import cKDTree
    base = "https://nomads.ncep.noaa.gov/pub/data/nccf/com/rtofs/prod/"; name = lambda r, s, v: f"{base}rtofs.{r:%Y%m%d}/rtofs_glo_3dz_{'n024' if not s else f'f{s:03d}'}_daily_3z{v}io.nc"; day = now.replace(hour=0); run = None; F = OUT / "deep"; F.mkdir(exist_ok=True)
    for _ in range(4):
        try: Far(name(day, 120, "v")); run = day; break
        except Exception as e: print("not there:", day, repr(e)[-120:]); day -= dt.timedelta(days=1)
    if not run: raise SystemExit("no deep currents this time")
    old = json.loads((F / "deep.json").read_text()) if (F / "deep.json").exists() else {}
    if old.get("run") == f"{run:%Y-%m-%dT%H}:00Z" and old.get("depths") == list(DEEP) and old.get("ts"): print("these are there already:", run); return
    for f in F.glob("*"): f.unlink()
    cell = near = None; top = 48; days = []; land = {}; ball = lambda la, lo: np.stack([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))], -1)
    for s in range(0, 121, 24):
        q = {}
        try:
            for v in "uv":
                w = Far(name(run, s, v)); h = h5py.File(w, "r"); d = h[v]; Z = [float(z) for z in h["Depth"][:]]; t = dt.datetime(1900, 12, 31) + dt.timedelta(days=float(h["MT"][0]))
                if cell is None: la, lo = (np.asarray(h[k][:], float).ravel() for k in ("Latitude", "Longitude")); lo %= 360; cell = np.clip(((90 - la) * 4).astype(int), 0, 719) * 1440 + np.clip((lo * 4).astype(int), 0, 1439); far_n = np.flatnonzero(la > 77); y, x = np.mgrid[0:top, 0:1440]; near = far_n[cKDTree(ball(la[far_n], lo[far_n])).query(ball(90 - (y.ravel() + .5) / 4, (x.ravel() + .5) / 4), 4)[1]]; whole = np.maximum(np.bincount(cell, minlength=720 * 1440), 1)
                where = {}                                                  # the pieces of the file that hold our depths, neighbours taken together
                for i in range(d.id.get_num_chunks()): c = d.id.get_chunk_info(i); where.setdefault(c.chunk_offset[1], []).append((c.byte_offset, c.size))
                got = None
                for z in DEEP:
                    i = Z.index(float(z)); g = i // d.chunks[1]; L = sorted(where[i // d.chunks[1] * d.chunks[1]]); a, b = L[0][0], L[0][0]
                    if g != got:                                            # two depths can lie in the same pieces
                        w.have = [p for p in w.have if len(p[1]) < 3e6]; got = g
                        for o, n in L:
                            if o - b > 4e6: w.bring(a, b - a); a = o
                            b = o + n
                        w.bring(a, b - a)
                    f = np.asarray(d[0, i], float).ravel(); f[np.abs(f) > 50] = np.nan
                    ok = np.isfinite(f); n = np.bincount(cell, ok, 720 * 1440); out = np.bincount(cell, np.where(ok, f, 0), 720 * 1440)
                    with np.errstate(all="ignore"): out = np.where(n >= .5 * whole, out / n, np.nan).reshape(720, 1440); p = f[near]; m = np.isfinite(p).sum(1); out[:top] = np.where(m > 1, np.nansum(p, 1) / np.maximum(m, 1), np.nan).reshape(top, 1440)
                    q[v, z] = out
                print(t, v, "pieces", w.asked, flush=True); h.close()
        except Exception as e: print("left out", s, repr(e)[:200], flush=True); continue
        n = f"{t:%Y%m%d%H}"
        for z in DEEP:
            U, V = q["u", z], q["v", z]; ok = np.isfinite(U) & np.isfinite(V); a, b = (np.where(ok, signed(np.nan_to_num(k), 3, 2), 0).astype(np.uint8) for k in (U, V)); save(f"deep/{n}c{z}.webp", a, b, np.zeros_like(a)); land[z] = ok; sp = np.hypot(U, V)[ok]; print(z, "m: fastest", round(float(sp.max()), 2), "99%", round(float(np.quantile(sp, .99)), 3), "mean", round(float(sp.mean()), 3), "water", round(float(ok.mean()), 3), flush=True)
        days.append([f"{t:%Y-%m-%dT%H}:00Z", n])
    if len(days) < 2: raise SystemExit("too few deep maps")
    ts = []
    for s in (0, 120):
        q = {}
        try:
            for v in "ts":
                w = Far(name(run, s, v)); h = h5py.File(w, "r"); d = next(h[k] for k in h if getattr(h[k], "ndim", 0) == 4); Z = [float(z) for z in h["Depth"][:]]; t = dt.datetime(1900, 12, 31) + dt.timedelta(days=float(h["MT"][0]))
                where = {}
                for i in range(d.id.get_num_chunks()): c = d.id.get_chunk_info(i); where.setdefault(c.chunk_offset[1], []).append((c.byte_offset, c.size))
                got = None
                for z in DEEP:
                    i = Z.index(float(z)); g = i // d.chunks[1]; L = sorted(where[g * d.chunks[1]]); a, b = L[0][0], L[0][0]
                    if g != got:
                        w.have = [p for p in w.have if len(p[1]) < 3e6]; got = g
                        for o, n in L:
                            if o - b > 4e6: w.bring(a, b - a); a = o
                            b = o + n
                        w.bring(a, b - a)
                    f = np.asarray(d[0, i], float).ravel(); f[(np.abs(f) > 60) | (f < -4)] = np.nan; ok = np.isfinite(f); n = np.bincount(cell, ok, 720 * 1440); out = np.bincount(cell, np.where(ok, f, 0), 720 * 1440)
                    with np.errstate(all="ignore"): out = np.where(n >= .5 * whole, out / n, np.nan).reshape(720, 1440); p = f[near]; m = np.isfinite(p).sum(1); out[:top] = np.where(m > 1, np.nansum(p, 1) / np.maximum(m, 1), np.nan).reshape(top, 1440)
                    q[v, z] = out
                print(t, d.name, "pieces", w.asked, flush=True); h.close()
        except Exception as e: print("no warmth and salt", s, repr(e)[:200], flush=True); continue
        n = f"{t:%Y%m%d%H}"
        for z in DEEP:
            T, S = q["t", z], q["s", z]; (rt, rs) = TS.get(z, TSD); ok = np.isfinite(T); save(f"deep/{n}t{z}.webp", byte(np.nan_to_num(spread(T, 4), nan=rt[0]), *rt), byte(np.nan_to_num(spread(S, 4), nan=rs[0]), *rs), np.zeros_like(ok, np.uint8))
            print(z, "m: water", " ".join(f"{v:.2f}" for v in np.nanpercentile(T, [0, 1, 50, 99, 100])), "salt", " ".join(f"{v:.2f}" for v in np.nanpercentile(S, [0, 1, 50, 99, 100])), "the Arctic", " ".join(f"{np.nanmean(k[:40]):.2f}" for k in (T, S)), flush=True)
        ts.append([f"{t:%Y-%m-%dT%H}:00Z", n])
    for z, ok in land.items(): save(f"deep/land{z}.webp", (~ok * 255).astype(np.uint8))
    (F / "deep.json").write_text(json.dumps({"run": f"{run:%Y-%m-%dT%H}:00Z", "depths": DEEP, "r": {"cur": R["cur"]}, "ts": ts, "tr": {str(z): TS.get(z, TSD) for z in DEEP}, "frames": days}, separators=(",", ":"))); print("deep", round(sum(f.stat().st_size for f in F.glob("*")) / 1e6, 1), "MB")

# ---------------------------------------------------------------- gases, smoke and dust
NASA = "https://opendap.nccs.nasa.gov/dods/gmao/geos-cf/v2/fcst/"; GHG, COL = "ghg_inst_3hr_glo_L1440x721_v72", "xgc_tavg_1hr_glo_L1440x721_slv"
GAS = {"ch4": (GHG, ("xch4",), 1e9, None, 1), "co2": (GHG, ("xco2",), 1e6, None, 1), "co": (COL, ("totcol_co",), 1e-3, (.4, 5, 1.5), 0), "o3": (COL, ("totcol_o3",), 1, (100, 500, 1), 0),
       "no2": (COL, ("totcol_no2",), 1, (0, 30, 2), 0), "so2": (COL, ("totcol_so2",), 1, (0, 60, 2.5), 0), "smoke": (COL, ("aod550_bc", "aod550_oc"), 1, (0, 1.5, 2), 0), "dust": (COL, ("aod550_dust",), 1, (0, 2, 2), 0)}
def air():
    import netCDF4 as nc
    def tries(f, n=4):
        for k in range(n):
            try: return f()
            except Exception as e:
                if k == n - 1: raise
                print("  again:", repr(e)[:120]); time.sleep(20 * (k + 1))
    def web(n):
        try: return urllib.request.urlopen(urllib.request.Request(SITE + n, headers={"User-Agent": "ASIF Charts"}), timeout=60).read()
        except Exception:                                               # the first run in this repository: the pictures are still at the old address (this line can go in January 2027)
            return urllib.request.urlopen(urllib.request.Request("https://freegrasss.github.io/asif-gifs/globe/" + n, headers={"User-Agent": "ASIF Charts"}), timeout=60).read()
    def keep(old):
        whole = []
        for f in old["frames"]:                                         # an hour that is not there for every gas is left out
            try: got = {g: tries(lambda g=g: web(f"{g}{f[1]}.webp"), 2) for g in old["gas"]}
            except Exception as e: print("left out", f, repr(e)[:90]); continue
            for g, b in got.items(): (OUT / f"{g}{f[1]}.webp").write_bytes(b)
            whole.append(f)
        old["frames"] = whole
        if len(whole) < 10: raise SystemExit("the old gases are not complete")
        (OUT / "air.json").write_text(json.dumps(old, separators=(",", ":"))); print("kept the run of", old["run"])
    try: old = json.loads(web("air.json"))
    except Exception: old = None
    try:
        d = {k: tries(lambda k=k: nc.Dataset(NASA + k + ".latest")) for k in (GHG, COL)}; T = {k: [dt.datetime(*x.timetuple()[:5]) for x in nc.num2date(v["time"][:], v["time"].units)] for k, v in d.items()}; run = f"{T[GHG][0]:%Y-%m-%dT%H}:00Z"
        if old and old["run"] == run: return keep(old)                  # nothing new: don't ask NASA for it again
        times = T[GHG]; gas = {}; places = {}
        for k in (GHG, COL):                                            # where each of these hours lies in the file: always the same number of steps apart (the second file is a mean per hour, at half past)
            q = [int(np.argmin([abs((x - t).total_seconds()) for x in T[k]])) for t in times]; step = int(np.median(np.diff(q))); mid = len(q) // 2; places[k] = [q[mid] + (i - mid) * step for i in range(len(q))]
        use = [i for i in range(len(times)) if all(0 <= places[k][i] < len(T[k]) for k in places)]; times = [times[i] for i in use]; places = {k: [v[i] for i in use] for k, v in places.items()}; print("hours", len(times), "of", len(T[GHG]), {k[:3]: (str(v[0]), str(v[-1]), len(v)) for k, v in T.items()}, flush=True)
        for g, (src, names, k, r, _) in GAS.items():
            t0 = time.time(); at = places[src]; step = at[1] - at[0]; maps = []
            for i in range(0, len(times), 5):
                part = at[i:i + 5]
                def ask(): return sum(np.ma.filled(d[src][n][part[0]:part[-1] + 1:max(1, step), ::2, ::2].astype(float), np.nan) for n in names)
                a = tries(ask) * k; a = a[:len(part)]; assert len(a) == len(part), "an hour is missing"; a = a[:, :360][:, ::-1]; a = np.roll(a, -360, 2)              # north up, from Greenwich
                maps += list(np.nanmean(a.reshape(len(a), 180, 2, 360, 2), (2, 4)))
            m = np.array(maps); q = np.nanpercentile(m, [0, .5, 5, 50, 95, 99.5, 100])
            if r is None: s = 10 if g == "ch4" else 1; r = (float(np.floor(q[2 if g == "ch4" else 1] / s) * s), float(np.ceil(q[5] / s) * s), .55 if g == "ch4" else 1)   # methane: more colours for the north, where the numbers lie close together
            for t, a in zip(times, m): save(f"{g}{t:%Y%m%d%H}.webp", byte(np.nan_to_num(a, nan=r[0]), *r))
            gas[g] = r; print(g, "range", r, "seen", q.round(2), round(time.time() - t0), "s", round(sum(f.stat().st_size for f in OUT.glob(g + "2*.webp")) / 1e6, 2), "MB", flush=True)
        (OUT / "air.json").write_text(json.dumps({"run": run, "gas": gas, "frames": [[f"{t:%Y-%m-%dT%H}:00Z", f"{t:%Y%m%d%H}"] for t in times]}, separators=(",", ":")))
    except Exception as e:
        print("NASA did not answer:", repr(e)[:200])
        if old and (now - dt.datetime.fromisoformat(old["run"][:16])).days < 4: keep(old)
def anom():
    """Sea temperature anomaly (Freegrass, 25 December 2026: "then we can see el nino"). NOAA's OISST v2.1, from satellites, buoys and ships, a quarter of a degree; normal is 1971 to 2000, NOAA's own choice in these files.
    A year, a map every three days, each the mean of the days around it (nine days, the middle counts most): single days are restless, and then the film jumps ("horrible", Freegrass).
    A day is first "preliminary" and made again after two weeks. The days themselves stay in work_anom (the cache of the workflow); only the means are published."""
    import netCDF4 as nc
    D, K = OUT / "anom", Path("work_anom"); D.mkdir(exist_ok=True); K.mkdir(exist_ok=True); today = now.replace(hour=0); base = "https://www.ncei.noaa.gov/data/sea-surface-temperature-optimum-interpolation/v2.1/access/avhrr"; lock = __import__("threading").Lock(); t0 = time.time()
    def day(d):                                                         # a day as bytes; "p" in the name: preliminary
        n = f"{d:%Y%m%d}"; good, first = K / f"{n}.png", K / f"{n}p.png"; age = (today - d).days
        if good.exists(): return good
        if first.exists() and age < 17: return first
        for early in ((True, False) if age < 14 else (False, True)):
            try: raw = fetch(f"{base}/{d:%Y%m}/oisst-avhrr-v02r01.{n}{'_preliminary' * early}.nc", tries=2); break
            except Exception: pass
        else: return first if first.exists() else None
        with lock: x = nc.Dataset("x", memory=raw); a = np.ma.filled(np.squeeze(x["anom"][:]).astype(np.float32), np.nan); la, lo = np.array(x["lat"][:]), np.array(x["lon"][:]); x.close()
        f = first if early else good; Image.fromarray(byte(np.nan_to_num(spread(cells((a, float(la[0]), float(la[1] - la[0]), float(lo[0]), float(lo[1] - lo[0])), 2), 4)), *R["anom"])).save(f)
        if not early and first.exists(): first.unlink()
        return f
    last = next((d for k in range(1, 15) if day(d := today - dt.timedelta(days=k))), None)
    if not last: raise SystemExit("no sea temperatures this time: the old ones stay (carry.py)")
    days = [last - dt.timedelta(days=k) for k in range(371)]
    with ThreadPoolExecutor(6) as pool: have = {d: f for d, f in zip(days, pool.map(day, days)) if f}
    for f in K.glob("*.png"):
        if f not in have.values(): f.unlink()
    for f in D.glob("*"): f.unlink()
    F, box = [], None; back = lambda q: q / 255 * 12 - 6
    for k in range(363, -1, -3):
        t = last - dt.timedelta(days=k); near = [(5 - abs(e), have[t + dt.timedelta(days=e)]) for e in range(-4, 5) if t + dt.timedelta(days=e) in have]
        if len(near) < 3: continue
        m = sum(w * np.asarray(Image.open(f)).astype(np.float32) for w, f in near) / sum(w for w, _ in near); n = f"{t:%Y%m%d}"; save(f"anom/{n}a.webp", np.round(m).astype(np.uint8)); F.append([f"{t:%Y-%m-%dT12}:00Z", n, 0, round(float(back(m[170:190, 380:480]).mean()), 2)])      # the last: the mean of Nino 3.4
    if len(F) < 60: raise SystemExit("too few days")
    (D / "anom.json").write_text(json.dumps({"run": F[-1][0], "r": {"anom": R["anom"]}, "frames": F}, separators=(",", ":"))); print("sea temperature", len(have), "days,", len(F), "maps", F[0][1], F[-1][1], "Nino 3.4", [q[3] for q in F[::10]], F[-1][3], round(sum(f.stat().st_size for f in D.glob("*")) / 1e6, 1), "MB,", round(time.time() - t0), "s", flush=True)

if __name__ == "__main__": {"weather": weather, "past": past, "air": air, "sea": sea, "deep": deep, "anom": anom, "ecmwf": ecmwf, "gdps": gdps, "ukmo": ukmo}[sys.argv[1]]()
