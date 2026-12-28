"""The summer of 2012 for the globe (test/story.js, "The summer that broke everything"; Freegrass, 28 December 2026: "the biggest story of them all"). Run once in the test lane of asif-charts-demo. Writes summer/:
 d<mmdd>.webp   the ice, every third day from 1 June to 25 September, NSIDC Sea Ice Index (G02135 v4, 25 km), the same grid and scale as the yearly maps of ice.py
 p<mmdd>.webp   NASA's real pictures of the storm, 4 to 9 August (MODIS on Terra, Worldview Snapshots), 180 W to 180 E, 90 to 60 N
 summer.json    days [n, date, file, extent of that day in million km2]; low: every day of 2012, 2007 and the mean of 1981 to 2010; storm: the lowest pressure every six hours (NCEP/NCAR reanalysis, NOAA PSL) [hours since 2 August, longitude, latitude, hPa]"""
import io, json, pathlib, datetime, requests, numpy as np, pandas as pd, tifffile, xarray as xr
from PIL import Image
from scipy import ndimage
O = pathlib.Path("summer"); O.mkdir(exist_ok=True); S = requests.Session(); M = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(); full = lambda a, bad: a[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]
N = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/"; c = pd.read_csv(io.StringIO(S.get(N + "data/N_seaice_extent_daily_v4.0.csv", timeout=90).text), skiprows=[1], skipinitialspace=True); c.columns = [q.strip() for q in c.columns]; c["d"] = pd.to_datetime(c[["Year", "Month", "Day"]].rename(columns=str.lower)); E = c.set_index("d").Extent; days = []
D = [datetime.date(2012, 6, 1) + datetime.timedelta(k) for k in range(0, 117, 3)]; low = E["2012"].idxmin().date(); print("lowest", low, E["2012"].min(), "five days", E.rolling(5).mean()["2012"].idxmin(), E.rolling(5).mean()["2012"].min()); D = sorted(set(D) | {low})
for d in D:
    r = S.get(f"{N}geotiff/{d.year}/{d.month:02d}_{M[d.month - 1]}/N_{d:%Y%m%d}_concentration_v4.0.tif", timeout=90)
    if not r.ok: print(d, r.status_code); continue
    z = tifffile.imread(io.BytesIO(r.content)).astype(np.float32); hole = z == 2510; bad = z > 1000; z = full(np.where(bad, 0, z / 10), bad)
    if hole.any():
        g = ndimage.binary_dilation(hole, iterations=1); w = np.where(g, float(z[ndimage.binary_dilation(g, iterations=2) & ~g].mean()), z)
        for _ in range(600): w = np.where(g, ndimage.uniform_filter(w, 3), z)
        z = w
    Image.fromarray(np.clip(np.round(z * 2.5), 0, 250).astype(np.uint8)).save(O / f"d{d:%m%d}.webp", lossless=True, method=6); days.append([len(days), f"{d.day} {d:%B} 2012", f"d{d:%m%d}", round(float(E[pd.Timestamp(d)]), 2)])
print(len(days), days[0], days[-1])
doy = lambda s: {int(t.dayofyear): round(float(v), 2) for t, v in s.items()}; m = E["1981":"2010"]; line = {"y2012": doy(E["2012"]), "y2007": doy(E["2007"]), "mean": {int(k): round(float(v), 2) for k, v in m.groupby(m.index.dayofyear).mean().items()}}
low9 = E.groupby(E.index.year).min(); print(low9.nsmallest(6)); print("August loss", E["2012-08-31"] - E["2012-08-01"], "2-10 Aug", E["2012-08-01":"2012-08-12"].round(2).to_dict())
storm = []
try:
    pathlib.Path("slp.nc").write_bytes(S.get("https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/surface/slp.2012.nc", timeout=600).content); a = xr.open_dataset("slp.nc").slp.sel(time=slice("2012-08-02", "2012-08-14T18")) / 100; lo, la = a.lon.values, a.lat.values; at = None; L, B = np.meshgrid(lo, la); xyz = lambda x, y: np.stack([np.cos(np.deg2rad(y)) * np.cos(np.deg2rad(x)), np.cos(np.deg2rad(y)) * np.sin(np.deg2rad(x)), np.sin(np.deg2rad(y))], -1); G = xyz(L, B)
    f = a.sel(time="2012-08-06T18").values.copy(); f[B < 70] = 9999; j, i = np.unravel_index(f.argmin(), f.shape); T = list(a.time.values); k0 = T.index(np.datetime64("2012-08-06T18")); P = {k0: (lo[i], la[j], f[j, i])}
    for step in (1, -1):
        p = P[k0]; k = k0 + step
        while 0 <= k < len(T):
            f = a.values[k].copy(); f[np.degrees(np.arccos(np.clip(G @ xyz(p[0], p[1]), -1, 1))) > 6] = 9999; j, i = np.unravel_index(f.argmin(), f.shape); j2 = slice(max(0, j - 1), j + 2); w = np.clip(f[j, i] + 3 - f[j2][:, [(i - 1) % len(lo), i, (i + 1) % len(lo)]], 0, None); v = (G[j2][:, [(i - 1) % len(lo), i, (i + 1) % len(lo)]] * w[..., None]).sum((0, 1)); v /= np.linalg.norm(v); p = (np.degrees(np.arctan2(v[1], v[0])), np.degrees(np.arcsin(v[2])), f[j, i]); P[k] = p; k += step
    storm = [[6 * k, round(float((P[k][0] + 180) % 360 - 180), 1), round(float(P[k][1]), 1), round(float(P[k][2]))] for k in sorted(P)]; print(storm)
except Exception as e: print("storm", repr(e)[:300])
for d in range(4, 10):
    u = f"https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=2012-08-{d:02d}&BBOX=60,-180,90,180&CRS=EPSG:4326&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&WRAP=day&FORMAT=image/jpeg&WIDTH=4096&HEIGHT=683"; r = S.get(u, timeout=180); print(d, r.status_code, r.headers.get("content-type"), len(r.content))
    if r.ok and "image" in r.headers.get("content-type", ""): Image.open(io.BytesIO(r.content)).convert("RGB").save(O / f"p08{d:02d}.webp", quality=80, method=6)
(O / "summer.json").write_text(json.dumps({"box": [-180, 90, 180, 60], "days": days, "low": line, "storm": storm, "photo": [[d - 4, f"{d} August 2012", f"p08{d:02d}"] for d in range(4, 10)]}, separators=(",", ":"))); print(sum(f.stat().st_size for f in O.iterdir()))
