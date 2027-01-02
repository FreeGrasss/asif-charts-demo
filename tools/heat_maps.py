"""The maps of the heat in the sea (layer "heat", and the end of the story of the robots). Freegrass, 2 January 2027, with a link to Our World in Data: "Usefull?", and "Yes".
NOAA NCEI, ocean heat content from the surface to 2,000 metres, a map a year since 2005 (before that there were too few measurements for a map a year), one degree. From NOAA's own copy for programs at Amazon, never from www.ncei.noaa.gov/data (its robots.txt asks robots to stay out).
    python tools/heat_maps.py            fetches the file (in the test lane; NOAA can't be reached from Claude's workspace)
    python tools/heat_maps.py file.nc
Every year in January or February, when NOAA has the new year. Needs numpy, scipy, pillow, netCDF4.
Writes stories/heat/: h<year>.webp, half a degree (red: (GJ per square metre + 6) / 12 * 250; blue: 255 where there is nothing) and heat.json: per year the heat of the whole sea since 2005 in zettajoules, and NOAA's own number (10^22 joules, against 1955 to 2006).
NOAA gives joules per cell of a degree; a cell is smaller towards the poles, so here it is divided by its surface: then a colour means the same everywhere. The Caspian Sea is left out (NOAA doesn't count it with the oceans either).
Checked on 2 January 2027: all cells of 2025 together are 33.0, NOAA's own number for the oceans is 32.5 (the inland seas make the difference)."""
import sys, json, pathlib, urllib.request, numpy as np, netCDF4 as nc
from scipy import ndimage as nd
from PIL import Image
O = pathlib.Path("stories/heat"); O.mkdir(parents=True, exist_ok=True); R = 6.
f = sys.argv[1] if len(sys.argv) > 1 else "heat.nc"
if len(sys.argv) < 2: pathlib.Path(f).write_bytes(urllib.request.urlopen("https://noaa-cdr-ocean-heat-content-pds.s3.amazonaws.com/data/derived/heat_content_anomaly_0-2000_yearly.nc", timeout=300).read())
d = nc.Dataset(f); la = np.array(d["lat"][:], "f8"); Y = [1955 + int(t // 12) for t in d["time"][:]]; W = np.array(d["yearl_h22_WO"][:], "f8"); a = np.ma.filled(d["h18_hc"][:, 0].astype("f8"), np.nan)
cell = np.radians(1) ** 2 * 6371000. ** 2 * np.cos(np.radians(la)); g = a * 1e18 / cell[None, :, None] / 1e9; g = g[:, ::-1] if la[0] < la[-1] else g; out = []      # gigajoules per square metre, north on top
LA, LO = np.meshgrid(89.5 - np.arange(180), np.arange(360) - 179.5, indexing="ij"); CASPIAN = (LA > 36) & (LA < 48) & (LO > 46) & (LO < 55)
for i, y in enumerate(Y):
    v = g[i].copy(); v[CASPIAN] = np.nan; no = np.isnan(v); three = np.hstack([no, no, no]); far, j = nd.distance_transform_edt(three, return_indices=True); w = np.hstack([v, v, v])[tuple(j)]; w = np.where(three, nd.gaussian_filter(w, 1), w)      # the land gets the water beside it, so that no gap is left along the coast; the globe cuts it off there (sea9)
    w, far = nd.zoom(w, 2, order=1, grid_mode=True, mode="nearest")[:, 720:1440], nd.zoom(far, 2, order=1, grid_mode=True, mode="nearest")[:, 720:1440]; gone = np.clip((far - 1.5) / 2, 0, 1) * 255
    Image.fromarray(np.dstack([np.clip((w + R) / (2 * R) * 250, 0, 250).round(), gone * 0, gone]).astype(np.uint8)).save(O / f"h{y}.webp", lossless=True, method=6); out.append([y, str(y), f"h{y}", round((W[i] - W[0]) * 10, 1), round(float(W[i]), 2)])
n = len(Y) - 1; (O / "heat.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "gain": round((W[-1] - W[0]) * 10 / n, 2), "years": out}, separators=(",", ":"))); print(out[0], out[-1], "ZJ a year", round((W[-1] - W[0]) * 10 / n, 2), "cells", round(float(np.nansum(a[-1]) / 1e4), 2), round(sum(p.stat().st_size for p in O.glob("*")) / 1e6, 2), "MB")
