"""The kelp forest of San Diego from space, for the story "The forest under the sea" (Freegrass, 28 December 2026, from the news on the forum). Run in the test lane of asif-charts-demo, by hand; look again every summer. Writes kelp/:
 y<year>.webp   the picture with the most kelp of every year since 1986 (Landsat 5, 7, 8 and 9, Collection 2, USGS and NASA, read through Microsoft's Planetary Computer), natural colours, with the kelp that floats at the surface painted yellow
 m<date>.webp   the same for clear days of 2026
 kelp.json      years [year, date in words, file, km2, clear pictures of that year]; days of 2026; all: every clear picture [date, km2]
Our own count, and always called that: kelp at the surface reflects infrared, water does not. A cell counts when infrared minus red is clearly above the water around it, in the open sea up to 3.6 km from Point Loma and La Jolla. Kelp that stays under water, for instance at high tide or in a strong current, is not seen, so a year is what was seen at the most. Years with fewer than three clear pictures are left out"""
import requests, numpy as np, rasterio, json, time, datetime, pathlib
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling as RS
from rasterio.transform import from_bounds as fb
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage
from PIL import Image
O = pathlib.Path("kelp"); O.mkdir(exist_ok=True); W, S, E, N = -117.46, 32.60, -117.06, 32.90; H = 1100; WD = int(H * (E - W) / (N - S) * np.cos(np.radians(32.75))); px = (N - S) * 111 / H; km2 = px * px; P = "https://planetarycomputer.microsoft.com/api/"; tok = lambda: requests.get(P + "sas/v1/token/landsat-c2-l2", timeout=60).json()["token"]; T0 = tok(); F = []
for y in range(1986, 2027):
    q = {"collections": ["landsat-c2-l2"], "bbox": [-117.30, 32.64, -117.24, 32.86], "datetime": f"{y}-01-01T00:00:00Z/{y}-12-31T00:00:00Z", "query": {"eo:cloud_cover": {"lt": 25}, "landsat:wrs_path": {"eq": "040"}}, "limit": 200}
    for t in range(3):
        try: F += requests.post(P + "stac/v1/search", json=q, timeout=90).json()["features"]; break
        except Exception: time.sleep(4)
F = [f for f in F if f["properties"]["platform"] != "landsat-7" or f["properties"]["datetime"] < "2003-06"]; print(len(F), "pictures")
def bands(f, names, tk=None):
    B = {}
    for b in names:
        with rasterio.open(f["assets"][b]["href"] + "?" + (tk or T0)) as d, WarpedVRT(d, crs="EPSG:4326", transform=fb(W, S, E, N, WD, H), width=WD, height=H, resampling=RS.nearest if b == "qa_pixel" else RS.bilinear) as v: a = v.read(1); B[b] = a.astype(np.uint16) if b == "qa_pixel" else np.where(a > 0, a * 2.75e-5 - .2, np.nan).astype(np.float32)
    return B
def one(f):
    for t in range(2):
        try: B = bands(f, ("nir08", "red", "qa_pixel")); return f, B["nir08"], B["red"], B["qa_pixel"]
        except Exception as e: err = repr(e)
    return f, err
X9, Y9 = np.meshgrid(np.linspace(W, E, WD), np.linspace(N, S, H)); a9, b9 = int((-117.36 - W) / (E - W) * WD), int((-117.18 - W) / (E - W) * WD)
with ThreadPoolExecutor(10) as X:
    first = [r for r in X.map(one, F[::9]) if len(r) > 2]; med = np.nanmedian(np.stack([r[1] for r in first]), 0); land = ndimage.binary_opening(med > .09); lab, n = ndimage.label(land); big = lab == 1 + np.argmax(ndimage.sum(land, lab, range(1, n + 1))); dist = ndimage.distance_transform_edt(~big) * px; west = np.zeros_like(big)
    for j in range(H): c = np.where(big[j, :b9 + 60])[0]; west[j, :c[0] if len(c) else (int((-117.235 - W) / (E - W) * WD) if Y9[j, 0] < 32.67 else 0)] = 1
    zone = (dist > .12) & (dist < 3.6) & west & (((Y9 > 32.635) & (Y9 < 32.735)) | ((Y9 > 32.785) & (Y9 < 32.86))); print("zone km2", round(zone.sum() * km2, 1)); L = []; masks = {}
    for r in X.map(one, F):
        if len(r) < 3: print("left out", r[0]["id"], r[1][:60]); continue
        f, nir, red, qa = r; cl = np.isnan(nir) | (((qa >> 3) & 3) > 0) | (((qa >> 1) & 1) > 0); w = float(np.nanmedian(nir[zone]))
        if cl[zone].mean() > .1 or w > .06: continue
        k = nir - red; k0 = np.where(cl | big, np.nan, k)[zone]; bg = np.nanmedian(k0); sd = np.nanpercentile(np.abs(k0 - bg), 50) * 1.48; m = ndimage.binary_opening(zone & ~cl & (k - bg > max(.02, 4 * sd if sd < .01 else .04))); d = f["properties"]["datetime"][:10]; masks[d] = (f, m); L.append((d, round(float(m.sum() * km2), 2)))
L.sort(); by = {}; [by.setdefault(q[0][:4], []).append(q) for q in L]; T0 = tok(); say = lambda d: (lambda t: f"{t.day} {t:%B} {t.year}")(datetime.date.fromisoformat(d))
def draw(d, name):
    f, m = masks[d]; B = bands(f, ("red", "green", "blue")); a = np.nan_to_num(np.dstack([B["red"], B["green"], B["blue"]]), nan=0); sea = ~big & (dist > .05); lo = [np.percentile(a[..., c][sea], 3) for c in range(3)]; a = np.dstack([(a[..., c] - lo[c] + v) for c, v in enumerate((.004, .014, .026))]); a = np.clip(a / .24, 0, 1) ** .62; s = ndimage.gaussian_filter(m.astype(np.float32), .8)[..., None]; s = np.clip(s * 1.6, 0, 1); a = a * (1 - s * .92) + np.array([1, .80, .16]) * s * .92
    Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(O / f"{name}.webp", quality=84, method=6)
Y = []
for y in sorted(by):
    if len(by[y]) < 3: print(y, "only", len(by[y])); continue
    d, v = max(by[y], key=lambda q: q[1]); draw(d, "y" + y); Y.append([int(y), say(d), "y" + y, v, len(by[y])])
D = []
for i, d in enumerate([d for d, v in L if d >= "2026-05-01"]): draw(d, "m" + d.replace("-", "")); D.append([i, say(d), "m" + d.replace("-", ""), dict(L)[d]])
(O / "kelp.json").write_text(json.dumps({"box": [W, N, E, S], "years": Y, "days": D, "all": L}, separators=(",", ":"))); print(Y); print(D); print(sum(q.stat().st_size for q in O.iterdir()))
