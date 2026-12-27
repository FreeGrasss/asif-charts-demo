"""The age of the ice for the globe: the same week of March and of September of every year since 1984. By hand, every January, in the test lane of asif-charts-demo (it needs the NASA login), from the charts folder:
python agemaps.py ; the folder age goes into the folder age of this repository. Uses ice_age.py and icesat2.py of the website, and ice.py from here.
A byte: 0 no ice, 25 ice without a known age (NSIDC's concentration, 15% and more), 51 up to 1 year, 102, 153, 204, 255 older than 4 years. The grid is NSIDC's polar grid at 12.5 km, the same frame as the maps of the years."""
import sys, json, tempfile, datetime as dt
from pathlib import Path
sys.path[:0] = ["../scripts", "../tools"]
import numpy as np, pandas as pd, xarray as xr
from PIL import Image
from scipy import ndimage
import icesat2, ice_age as A, ice
OUT = Path("age"); OUT.mkdir(exist_ok=True); X0, Y1, NX, NY, C = -3850., 5850., 608, 896, 12.5; e = .0818191908426
x, y = np.meshgrid(X0 + C * (np.arange(NX) + .5), Y1 - C * (np.arange(NY) + .5)); rho = np.hypot(x, y); lo = np.degrees(np.arctan2(x, -y)) - 45; lo = (lo + 540) % 360 - 180
k = rho / 12353.62; ph = np.pi / 2 - 2 * np.arctan(k)
for _ in range(8): ph = np.pi / 2 - 2 * np.arctan(k * ((1 - e * np.sin(ph)) / (1 + e * np.sin(ph))) ** .0409095954)      # 12353.62 is the scale of the page's own formula
la = np.degrees(ph); s = np.sin(ph); f = lambda s: (1 - e * e) * (s / (1 - e * e * s * s) - np.log((1 - e * s) / (1 + e * s)) / (2 * e)); r = 6378.137 * np.sqrt(np.maximum(f(1.) - f(s), 0)); u, w = r * np.sin(np.radians(lo)), -r * np.cos(np.radians(lo))
def index(lat, lon):
    n = lat.shape[0]; best = None
    for t in range(8):                                                  # which way round the file lies is read from its own degrees, never guessed
        a, b = [(u, w), (u, -w), (-u, w), (-u, -w), (w, u), (w, -u), (-w, u), (-w, -u)][t]; i, j = np.floor(n / 2 - b / C).astype(int), np.floor(n / 2 + a / C).astype(int); ok = (i >= 0) & (j >= 0) & (i < n) & (j < n); i, j = i.clip(0, n - 1), j.clip(0, n - 1); q = ok & (la > 55) & (la < 88) & np.isfinite(lat[i, j])
        off = max(np.abs(lat[i, j] - la)[q].max(), (np.abs((lon[i, j] - lo + 540) % 360 - 180) * np.cos(np.radians(la)))[q].max()) if q.any() else 99
        if best is None or off < best[0]: best = off, i, j, ok
    assert best[0] < .4, best[0]; return best
def nsidc(d):
    import tifffile
    from io import BytesIO
    for g in (0, -1, 1, -2, 2):
        t = d + dt.timedelta(days=g)
        try: z = tifffile.imread(BytesIO(ice.fetch(f"{ice.NSIDC.format(p='north')}geotiff/{t.year}/{t.month:02d}_{ice.MON[t.month - 1]}/N_{t:%Y%m%d}_concentration_v4.0.tif", tries=2))).astype(float); return np.kron(np.where(z > 1000, np.where(z == 2510, 1000, 0), z), np.ones((2, 2))) >= 150
        except Exception as err: print(t, repr(err)[:100])
    return None
icesat2.netrc(); links = A.files(); print(len(links), min(links), max(links), flush=True); L = {"march": [], "september": []}
for Y in sorted(links):
    p = Path(tempfile.gettempdir()) / "age.nc"
    for _ in range(3):
        try: A.get(links[Y], p); ds = xr.open_dataset(p); a = ds["age_of_sea_ice"].values.astype(np.uint8); T = [pd.Timestamp(str(q)[:10]) for q in ds["time"].values]; lat, lon = ds["latitude"].values, ds["longitude"].values; ds.close(); break
        except Exception as err: print(Y, repr(err)[:150], flush=True); a = None
    if a is None: continue
    for name, mark in (("march", 74), ("september", 260)):
        c = [(abs(d.dayofyear - mark), i) for i, d in enumerate(T) if abs(d.dayofyear - mark) <= 7 and ((a[i] >= 1) & (a[i] < 20)).sum() > 1000]
        if not c: continue
        i = min(c)[1]; m = a[i]; d = T[i].date(); old = round(float(((m >= 5) & (m < 20)).sum() * A.CELL), 3); allice = round(float(((m >= 1) & (m < 20)).sum() * A.CELL), 3)
        off, I, J, ok = index(lat, lon); v = np.where(ok, m[I, J], 0); land = ok & (v >= 20); known = np.where(v >= 5, 5, v) * 51; known[land] = 0
        z = nsidc(d)
        if z is not None: known = np.where((known == 0) & z & ~land, 25, known)
        far, q = ndimage.distance_transform_edt(land, return_indices=True); near = known[tuple(q)]; near = np.where((far > 3) & (near > 0), 25, near);         # narrow straits lie on land in this grid: close to the coast the age beside it, further on "not known"
        Image.fromarray(near.astype(np.uint8)).save(OUT / f"{name[0]}{Y}.webp", lossless=True, method=6)
        L[name].append([Y, f"{d}", f"{name[0]}{Y}", old, allice]); print(L[name][-1], round(off, 2), flush=True)
(OUT / "age.json").write_text(json.dumps(L, separators=(",", ":")))
