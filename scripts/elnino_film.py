"""The numbers behind the film on enso.html (pacific.js and elnino.js): the real Pacific, a picture every five days (Freegrass, 26 December 2026: "i know you can do way better", "make a better story too").
  charts/climate/elnino/film-<name>-cut.webp   along the equator, 118 E to 70 W by one degree, 30 layers of ten metres; the days stand under each other. Red: temperature (4 + value / 9 degrees C, mean of 1 S to 1 N), green: current to the east (128 = 0, 80 steps for 1 m/s), blue: water that comes up (128 = 0, 12 steps for 1 metre a day)
  charts/climate/elnino/film-<name>-top.webp   the surface, 100 E to 70 W by two degrees, 45 N to 35 S by one degree. Red: temperature (value / 8 degrees C), green: height of the sea (128 = 0, 90 steps for 1 metre), blue: rain (10 steps for 1 mm a day)
  charts/climate/elnino/film-<name>.json       the days; the wind along the equator (stress to the east in mN/m2, 2 S to 2 N, every 5 degrees from 130 E to 80 W); how deep the 20-degree line lies
  film-normal.json                             the 20-degree line and the height of the sea along the equator in a normal year, month by month (the mean of nine years between 1991 and 2015)
Sources: NCEP GODAS (ocean, wind stress) and CMAP (rain: satellites and gauges; NOAA CPC), public domain. GODAS: measurements of buoys, floats and ships, filled in by an ocean model.
  python3 elnino_film.py            brings the newest film up to date (in charts/)
  python3 elnino_film.py --all      also makes 1997 and the normal, once; they never change and stand in data/elnino"""
import datetime as dt, io, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import eccodes as ec, netCDF4 as nc, numpy as np
from PIL import Image

OUT, G = Path("climate/elnino"), "https://ftp.cpc.ncep.noaa.gov/godas/pentad/"
FILMS = {"1997": (dt.date(1996, 12, 1), dt.date(1998, 8, 31)), "2026": (dt.date(2025, 12, 1), dt.date(2027, 8, 31))}
LON = np.arange(118, 291); TOPX, TOPY = np.arange(100, 291, 2), np.arange(45, -36, -1); WX = np.arange(130, 281, 5)

def get(url, a=None, b=None, tries=4):
    for k in range(tries):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "ASIF Charts (forum.arctic-sea-ice.net)", **({"Range": f"bytes={a}-{b - 1}"} if a is not None else {})})
            with urllib.request.urlopen(r, timeout=180) as f: q = f.read(); n = f.headers.get("Content-Length")
            if n and len(q) != int(n): raise RuntimeError("cut short")
            return q
        except Exception as e:
            last = e
            if "404" in repr(e): break
            time.sleep(4 * (k + 1))
    raise RuntimeError(f"{url}: {last!r}")
def days(a, b):
    """the pentads that are there, from day a to day b"""
    out = []
    for y in range(a.year, b.year + 1):
        try: t = get(f"{G}{y}/").decode("utf8", "ignore")
        except RuntimeError: continue
        out += [d for q in sorted(set(re.findall(r'godas\.P\.(\d{8})\.grb"', t))) if a <= (d := dt.datetime.strptime(q, "%Y%m%d").date()) <= b]
    return out
def field(m):
    g = ec.codes_new_from_message(m); K = lambda k: ec.codes_get(g, k); v = ec.codes_get_values(g).reshape(K("Nj"), K("Ni")).astype(np.float32); v[np.abs(v) > 1e10] = np.nan; v[v == K("missingValue")] = np.nan; o = K("indicatorOfParameter"), K("level"), v, K("latitudeOfFirstGridPointInDegrees"), K("longitudeOfFirstGridPointInDegrees"); ec.codes_release(g); return o
def pentad(d, light=False):
    """what we need of one file, fetched in pieces: the list beside it says where every map begins"""
    u = f"{G}{d.year}/godas.P.{d:%Y%m%d}.grb"; inv = [l.split(":") for l in get(u + ".inv").decode().splitlines() if l.count(":") > 3]; at = [int(q[1]) for q in inv] + [None]; want = []
    for i, q in enumerate(inv):
        z = re.search(r"(\d+) m below", ":".join(q)); z = int(z.group(1)) if z else None; n = q[3]
        if n in ("POT", "UOGRD", "DZDT") and z is not None and z <= 370 and not (light and n != "POT") or n in ("UFLX", "SSHG"): want.append(i)
    runs = []
    for i in want:
        if runs and runs[-1][1] == i: runs[-1][1] = i + 1
        else: runs.append([i, i + 1])
    F = {}
    for a, b in runs:
        raw = get(u, at[a], at[b] or at[a] + 10 ** 9)
        for i in range(a, b):
            p = raw[at[i] - at[a]:(at[i + 1] - at[a]) if at[i + 1] else None]; c, z, v, la, lo = field(p); F[inv[i][3], z] = (v, la, lo)
    return F
def band(f, a, b, X):
    v, la, lo = f; y = la + np.arange(v.shape[0]) / 3; m = v[(y >= a - .01) & (y <= b + .01)]
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore"); q = np.nanmean(m, 0)
    x = lo + np.arange(360); i = (X - lo) % 360; j = np.floor(i).astype(int); w = i - j; A, B = q[j % 360], q[(j + 1) % 360]; return np.where(np.isfinite(A) & np.isfinite(B), A * (1 - w) + B * w, np.where(np.isfinite(A), A, B))
def layers(F, n, a, b, X, Z=np.arange(5, 300, 10)):
    z = sorted(k[1] for k in F if k[0] == n); M = np.stack([band(F[n, k], a, b, X) for k in z]); out = np.full((len(Z), len(X)), np.nan)
    for i in range(len(X)):
        ok = np.isfinite(M[:, i])
        if ok.sum() > 1: out[:, i] = np.interp(Z, np.array(z)[ok], M[ok, i], right=np.nan)
        elif ok.any(): out[0, i] = M[ok, i][0]
    return out
def d20(T):
    """how deep the water becomes colder than 20 degrees, in metres"""
    out = []
    for c in T.T:
        j = np.flatnonzero(c < 20); out.append(None if not np.isfinite(c[0]) or not len(j) else 0 if j[0] == 0 else round(float(j[0] * 10 - 5 + 10 * (c[j[0] - 1] - 20) / (c[j[0] - 1] - c[j[0]])), 1))
    return out
def surface(f):
    v, la, lo = f; y = np.clip(((TOPY - la) * 3).round().astype(int), 1, v.shape[0] - 2); out = np.full((len(TOPY), len(TOPX)), np.nan, np.float32)
    import warnings; warnings.simplefilter("ignore")
    for j, r in enumerate(y):
        s = v[r - 1:r + 2]
        for i, x in enumerate(TOPX): k = np.array([(int(np.floor(x - lo)) + e) % 360 for e in (0, 1)]); out[j, i] = np.nanmean(s[:, k])
    return out
def fill(a):
    """the land gets the value of the sea beside it, so that a smooth picture has no false edge there"""
    a = a.copy()
    for _ in range(60):
        bad = ~np.isfinite(a)
        if not bad.any(): break
        p = np.pad(a, 1, constant_values=np.nan); q = np.stack([p[1:-1, :-2], p[1:-1, 2:], p[:-2, 1:-1], p[2:, 1:-1]])
        import warnings; warnings.simplefilter("ignore"); a[bad] = np.nanmean(q, 0)[bad]
    return np.nan_to_num(a)
RAIN = {}
def rain(d):
    """mm a day, CMAP: satellites and rain gauges. Until 2017 from the archive at NOAA PSL, after that the quick version of NOAA CPC"""
    k = min(72, (d.timetuple().tm_yday - 1 - (d.year % 4 == 0 and d.month > 2)) // 5); key = "old" if d.year < 2018 else d.year
    if key not in RAIN:
        if key == "old": q = nc.Dataset("x", memory=get("https://downloads.psl.noaa.gov/Datasets/cmap/enh/precip.pentad.mean.nc")); RAIN[key] = np.ma.filled(q["precip"][730:1606].astype(np.float32), np.nan)[:, ::-1]      # 1989 to 2000, from south to north
        else: RAIN[key] = np.frombuffer(get(f"https://ftp.cpc.ncep.noaa.gov/precip/cmap/pentad_rt/cmap_pen_rt_v0011_out.lnx.{d.year}"), "<f4").reshape(-1, 72, 144)
    k += 73 * (d.year - 1989) if key == "old" else 0
    if k >= len(RAIN[key]): return None
    a = np.where(RAIN[key][k] < 0, np.nan, RAIN[key][k]); y, x = np.meshgrid((TOPY + 88.75) / 2.5, (TOPX - 1.25) / 2.5, indexing="ij"); j, i = np.floor(y).astype(int), np.floor(x).astype(int); v, u = y - j, x - i; g = lambda b, c: np.nan_to_num(a[np.clip(b, 0, 71), c % 144]); return (g(j, i) * (1 - u) + g(j, i + 1) * u) * (1 - v) + (g(j + 1, i) * (1 - u) + g(j + 1, i + 1) * u) * v
b8 = lambda a: np.clip(np.round(a), 0, 255).astype(np.uint8)
def film(name):
    a, b = FILMS[name]; f = OUT / f"film-{name}.json"; old = json.loads(f.read_text()) if f.exists() else {"days": []}; have = [dt.date.fromisoformat(q["d"]) for q in old["days"]]; new = [d for d in days(a, b) if d not in have]; print(name, len(have), "there,", len(new), "new", flush=True)
    if not new: return
    def one(d):
        try: F = pentad(d); T = layers(F, "POT", -1, 1, LON) - 273.15; return d, T, layers(F, "UOGRD", -1, 1, LON), layers(F, "DZDT", -1, 1, LON), surface(F["POT", min(k[1] for k in F if k[0] == "POT")]) - 273.15, surface(next(v for k, v in F.items() if k[0] == "SSHG")), band(next(v for k, v in F.items() if k[0] == "UFLX"), -2, 2, WX)
        except Exception as e: print("left out", d, repr(e)[:200], flush=True)
    cuts, tops, rows = [], [], []; last = None
    with ThreadPoolExecutor(4) as pool:
        for r in pool.map(one, new):
            if not r: continue
            d, T, U, W, S, H, X = r; c = rain(d); last = c if c is not None else last; c = last if last is not None else np.zeros(S.shape)
            land = ~np.isfinite(T); cuts.append(np.dstack([np.where(land, 255, np.minimum(b8((np.nan_to_num(T) - 4) * 9), 254)), b8(128 + 80 * np.nan_to_num(U)), b8(128 + 12 * 86400 * np.nan_to_num(W))]).astype(np.uint8)); tops.append(np.dstack([b8(fill(S) * 8), b8(128 + 90 * fill(H)), b8(c * 10)]))
            rows.append({"d": d.isoformat(), "wind": [None if not np.isfinite(v) else round(float(v) * 1000, 1) for v in X], "z20": d20(T)})
            if len(rows) % 10 == 1: print(d, "T", round(float(np.nanmin(T)), 1), round(float(np.nanmax(T)), 1), "u", round(float(np.nanmin(U)), 2), round(float(np.nanmax(U)), 2), "w m/day", round(float(np.nanmin(W)) * 86400, 1), round(float(np.nanmax(W)) * 86400, 1), "ssh", round(float(np.nanmin(H)), 2), round(float(np.nanmax(H)), 2), "rain", round(float(np.nanmax(c))), round(time.time() - T0), "s", flush=True)
    if not rows: return
    for part, L in (("cut", cuts), ("top", tops)):
        g = OUT / f"film-{name}-{part}.webp"; A = np.concatenate(([np.asarray(Image.open(g).convert("RGB"))] if have else []) + L); Image.fromarray(A).save(g, lossless=True, quality=100, method=6); print(g, A.shape, round(g.stat().st_size / 1e6, 2), "MB")
    f.write_text(json.dumps({"made": dt.date.today().isoformat(), "lon": [int(LON[0]), int(LON[-1])], "windlon": [int(v) for v in WX], "days": old["days"] + rows}, separators=(",", ":")))
def normal():
    def light(d):
        try: return pentad(d, True)
        except Exception as e: print("left out", d, repr(e)[:120], flush=True)
    Z, H = [[] for _ in range(12)], [[] for _ in range(12)]; L = [d for y in range(1991, 2016, 3) for m in range(1, 13) for d in [min(days(dt.date(y, m, 1), dt.date(y, m, 28)) or [None], key=lambda q: abs(q.day - 15) if q else 99)] if d]
    with ThreadPoolExecutor(4) as pool:
        for d, F in zip(L, pool.map(light, L)):
            if not F: continue
            Z[d.month - 1].append([np.nan if v is None else v for v in d20(layers(F, "POT", -1, 1, LON) - 273.15)]); H[d.month - 1].append(band(next(v for k, v in F.items() if k[0] == "SSHG"), -1, 1, LON))
    import warnings; warnings.simplefilter("ignore"); r = lambda q, n: [None if not np.isfinite(v) else round(float(v), n) for v in np.nanmean(q, 0)]
    (OUT / "film-normal.json").write_text(json.dumps({"years": "nine years, 1991 to 2015", "z20": [r(q, 1) for q in Z], "ssh": [r(q, 3) for q in H]}, separators=(",", ":"))); print("normal", len(L), round(time.time() - T0), "s", flush=True)
if __name__ == "__main__":
    T0 = time.time(); OUT.mkdir(parents=True, exist_ok=True)
    if "--all" in sys.argv: film("1997")
    if "--all" in sys.argv or "--normal" in sys.argv: normal()
    film("2026")
