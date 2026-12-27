"""The ice of every March since 1979 for the stories of the Bering Strait and of the Barents Sea (test/story.js): the mean of the month, from the monthly maps of the NSIDC Sea Ice Index (G02135 v4, 25 km).
Run in the test lane of asif-charts-demo, every April; writes stories/march/: m<year>.webp on the same grid and with the same scale as the yearly maps of ice.py (red: % ice * 2.5; land and the Pole hold the nearest sea).
march.json: of every year the mean of the days of March in the Bering Sea and the Barents Sea, NSIDC's own numbers per sea (million km2, charts/regional)."""
import io, json, pathlib, urllib.request, numpy as np, pandas as pd, tifffile
from PIL import Image
from scipy import ndimage
O = pathlib.Path("march"); O.mkdir(exist_ok=True); U = "https://noaadata.apps.nsidc.org/NOAA/G02135/north/monthly/geotiff/03_Mar/N_{y}03_concentration_v4.0.tif"
s = pd.read_csv("regional/regional_seas_nsidc_5day_average.csv", index_col=0, parse_dates=True); s = s[s.index.month == 3]; mean = lambda k: (s[k].groupby(s.index.year).mean() / 1e6).round(3)
B, A = mean("bering_sea_extent_km2"), mean("barents_sea_extent_km2"); out = []
full = lambda a, bad: a[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]
for y in range(1979, int(s.index.year.max()) + 1):
    z = tifffile.imread(io.BytesIO(urllib.request.urlopen(U.format(y=y), timeout=60).read())).astype(np.float32); hole = z == 2510; bad = z > 1000; z = full(np.where(bad, 0, z / 10), bad)
    if hole.any():
        g = ndimage.binary_dilation(hole, iterations=1); w = np.where(g, float(z[ndimage.binary_dilation(g, iterations=2) & ~g].mean()), z)
        for _ in range(600): w = np.where(g, ndimage.uniform_filter(w, 3), z)
        z = w
    Image.fromarray(np.clip(np.round(z * 2.5), 0, 250).astype(np.uint8)).save(O / f"m{y}.webp", lossless=True, method=6); out.append([y, float(B[y]), float(A[y])])
(O / "march.json").write_text(json.dumps({"years": out}, separators=(",", ":"))); print(z.shape, out[0], out[-1], len(out))
