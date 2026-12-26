"""The depth of the sea and the height of the land under the mouse on the map of the Arctic (Freegrass, 26 Dec 2026). By hand, once: python3 tools/atlas/depth.py <ETOPO 2022 file, 60 seconds, surface> <out.webp>
1600 by 1600 cells of 5 km on the map of atlas.py. Red: 0 is land, else 1 + step of the depth (STEPS); green: height / 20 metres. NOAA NCEI ETOPO 2022, public domain."""
import sys

import netCDF4 as nc
import numpy as np
from PIL import Image

STEPS = np.concatenate([np.arange(0, 100, 5), np.arange(100, 500, 10), np.arange(500, 2000, 25), np.arange(2000, 6400, 40)])
N, R = 1600, np.tan(np.radians(90 - 55.5) / 2)
# the file: https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[(38):4:(89.99)][(-179.99):4:(179.99)]  (ERDDAP of NOAA CoastWatch)
d = nc.Dataset(sys.argv[1]); lat, lon = (np.array(d[[k for k in d.variables if k.startswith(n)][0]][:]) for n in ("lat", "lon")); j0 = int(np.searchsorted(lat, 38)); z = np.ma.filled(d["z"][j0:], 0).astype(np.float32); lat = lat[j0:]
# four points in every cell
o = (np.arange(N * 2) + .5) / (N * 2) * 2 - 1; X, Y = np.meshgrid(o, o); q = np.hypot(X, Y) * R; la = 90 - 2 * np.degrees(np.arctan(q)); lo = (np.degrees(np.arctan2(X, Y)) - 45 + 540) % 360 - 180
v = z[np.clip(np.round((la - lat[0]) / (lat[1] - lat[0])).astype(int), 0, len(lat) - 1), np.clip(np.round((lo - lon[0]) / (lon[1] - lon[0])).astype(int), 0, len(lon) - 1)].reshape(N, 2, N, 2).mean((1, 3))
sea = v < 0; a = np.zeros((N, N, 3), np.uint8); a[..., 0] = np.where(sea, 1 + np.clip(np.searchsorted(STEPS, -v) - 1, 0, 254), 0); a[..., 1] = np.where(sea, 0, np.clip(np.round(v / 20), 0, 255))
Image.fromarray(a).save(sys.argv[2], lossless=True, method=6); print(len(STEPS), v.min(), v.max(), "pole", v[N // 2, N // 2])
