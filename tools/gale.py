"""The great storm of August 2012, hour by hour, for the story "The summer of 2012" (Freegrass, 28 December 2026: "The storm isn't moving"). Run once in the test lane of asif-charts-demo, with globe.py beside it (its own functions make the maps). Writes gale/:
 <time>.webp    the wind at 10 metres, every three hours from 3 to 10 August 2012, one degree, as in globe.py weather; <time>p.webp the pressure at sea level
 i<dd>.webp     the ice of every day, NSIDC Sea Ice Index (G02135 v4, 25 km), as in summer2012.py
 gale.json      frames and the road of every high and low, as in weather.json; days: the ice
Wind and pressure: ERA5, hourly, from the open copy at Google (ARCO-ERA5); credit: Copernicus Climate Change Service, ERA5 (CC BY 4.0)"""
import sys, io, json, pathlib, datetime as dt, numpy as np, pandas as pd, requests, tifffile, xarray as xr
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import globe as G
from PIL import Image
from scipy import ndimage
O = pathlib.Path("gale"); O.mkdir(exist_ok=True); G.OUT = O; T0 = dt.datetime(2012, 8, 3)
d = xr.open_zarr("gs://gcp-public-data-arco-era5/ar/full_37-1h-0p25deg-chunk-1.zarr-v3", chunks=None, storage_options={"token": "anon"}); la, lo = d.latitude.values, d.longitude.values; print(la[:2], lo[:2])
f = lambda n, t: (d[n].sel(time=t).values.astype(np.float32), float(la[0]), float(la[1] - la[0]), float(lo[0]), float(lo[1] - lo[0])); land = G.cells((d["geopotential_at_surface"].sel(time=T0).values / 9.81, float(la[0]), float(la[1] - la[0]), 0., .25), 1); maps, frames, deep = [], [], []
for h in range(0, 24 * 7 + 1, 3):
    t = T0 + dt.timedelta(hours=h); n = f"{t:%Y%m%d%H}"; u, v, p = (G.cells(f(k, t), 1) for k in ("10m_u_component_of_wind", "10m_v_component_of_wind", "mean_sea_level_pressure")); p = p / 100; o = np.zeros((180, 360), np.uint8)
    G.save(n + ".webp", o, G.byte(u, *G.R["u"]), G.byte(v, *G.R["u"])); w = np.clip(np.round((p - 850) * 256), 0, 65535).astype(np.uint16) + 8 & 0xfff0; G.save(n + "p.webp", (w >> 8).astype(np.uint8), (w & 255).astype(np.uint8), o)
    maps.append(G.centres(p.astype(float).copy(), land)); frames.append([f"{t:%Y-%m-%dT%H}:00Z", n]); raw = f("mean_sea_level_pressure", t)[0][la > 66] / 100; j, i = np.unravel_index(raw.argmin(), raw.shape); s = np.hypot(f("10m_u_component_of_wind", t)[0], f("10m_v_component_of_wind", t)[0])[la > 66]; deep.append([h, round(float(lo[i]), 1), round(float(la[la > 66][j]), 1), round(float(raw.min()), 1), round(float(s.max()), 1)])
print(deep)
hl = [q for q in G.follow(maps) if len(q["at"]) > 1]; print([(q["k"], q["at"][0], q["at"][-1], min(a[3] for a in q["at"])) for q in hl if max(a[2] for a in q["at"]) > 65])
full = lambda a, bad: a[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]; S = requests.Session(); N = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/"
c = pd.read_csv(io.StringIO(S.get(N + "data/N_seaice_extent_daily_v4.0.csv", timeout=90).text), skiprows=[1], skipinitialspace=True); c.columns = [q.strip() for q in c.columns]; c["d"] = pd.to_datetime(c[["Year", "Month", "Day"]].rename(columns=str.lower)); E = c.set_index("d").Extent; days = []
for k in range(8):
    t = T0 + dt.timedelta(days=k); r = S.get(f"{N}geotiff/2012/08_Aug/N_{t:%Y%m%d}_concentration_v4.0.tif", timeout=90); r.raise_for_status(); z = tifffile.imread(io.BytesIO(r.content)).astype(np.float32); hole = z == 2510; bad = z > 1000; z = full(np.where(bad, 0, z / 10), bad)
    if hole.any():
        g = ndimage.binary_dilation(hole, iterations=1); w = np.where(g, float(z[ndimage.binary_dilation(g, iterations=2) & ~g].mean()), z)
        for _ in range(600): w = np.where(g, ndimage.uniform_filter(w, 3), z)
        z = w
    Image.fromarray(np.clip(np.round(z * 2.5), 0, 250).astype(np.uint8)).save(O / f"i{t:%d}.webp", lossless=True, method=6); days.append([k, f"{t.day} August 2012", f"i{t:%d}", round(float(E[pd.Timestamp(t)]), 2)])
(O / "gale.json").write_text(json.dumps({"run": "2012", "r": {"u": G.R["u"]}, "frames": frames, "hl": hl, "deep": deep, "days": days}, separators=(",", ":"))); print(days, sum(q.stat().st_size for q in O.iterdir()))
