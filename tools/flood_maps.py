"""The sea in two thousand years (story "deep time", 28 December 2026): for four low coasts, how high the sea must stand before it reaches a place. By hand, once, in the test lane. NOAA ETOPO 2022, bare ground, 15 arc seconds (about 450 metres).
stories/flood/<place>.webp, lossless: red = the level at which the water gets there in steps of 0.1 m (0 = sea, 1 = 0 m or lower, 251 = 25 m or never), so only land that is joined to the sea floods; green = the light on the land; blue = the height, 2 m a step. Dikes are too narrow for this map: they are left out, and the story says so."""
import heapq, json, os, subprocess, base64
import numpy as np, netCDF4
from PIL import Image
from scipy import ndimage as nd
BOX = {"low": (1.9, 7.6, 50.3, 53.9), "bengal": (86.9, 92.6, 21.0, 25.2), "florida": (-83.6, -79.2, 24.4, 28.2), "yangtze": (117.8, 123.2, 29.6, 33.4)}
os.makedirs("flood", exist_ok=True); out = {}
for k, (w, e, s, n) in BOX.items():
    u = f"https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[({s}):1:({n})][({w}):1:({e})]"
    for _ in range(3):
        if subprocess.run(["curl", "-gsSfL", "-m", "400", "-o", "z.nc", u]).returncode == 0: break
    d = netCDF4.Dataset("z.nc"); z = np.asarray(d["z"][:], np.float32)[::-1]; d.close(); H, W = z.shape; print(k, z.shape, z.min(), z.max())
    # the sea of today: below zero and joined to the largest water on the edge (depth -3 and lower as its core, so polders behind a coast don't count)
    L, m = nd.label(z < -3); edge = np.unique(np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]])); size = np.bincount(L.ravel()); size[0] = 0; core = [i for i in edge if i and size[i] > 3000]; sea = np.isin(L, core)
    lev = np.full(z.shape, np.inf, np.float32); q = []
    for i, j in zip(*np.where(sea & nd.binary_dilation(~sea))): q.append((0.0, i, j))
    lev[sea] = -99; heapq.heapify(q); done = sea.copy()
    while q:
        v, i, j = heapq.heappop(q)
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < H and 0 <= b < W and not done[a, b]: t = max(v, float(z[a, b])); lev[a, b] = t; done[a, b] = True; heapq.heappush(q, (t, a, b))
    red = np.where(sea, 0, np.clip(np.round(lev * 10), 0, 250) + 1).astype(np.uint8)
    g = nd.gaussian_filter(np.maximum(z, 0), .7); gy, gx = np.gradient(g); sh = np.clip(150 + (-gx * .7 + gy * .7) * 3.2, 60, 250).astype(np.uint8); blue = np.clip(z / 2, 0, 255).astype(np.uint8)
    asp = np.cos(np.deg2rad((s + n) / 2)); w9 = min(1500, W); size9 = (w9, round(w9 / W * H / asp)); im = [Image.fromarray(a).resize(size9, Image.NEAREST if a is red else Image.BILINEAR) for a in (red, sh, blue)]
    Image.merge("RGB", im).save(f"flood/{k}.webp", lossless=True, quality=100, method=6); print(k, size9, os.path.getsize(f"flood/{k}.webp") / 1e6, "land that floods at 0/1/3/6/20 m, % of the land:", [round(float((~sea & (lev <= v)).sum() / (~sea).sum() * 100), 1) for v in (0, 1, 3, 6, 20)])
    out[k] = base64.b64encode(open(f"flood/{k}.webp", "rb").read()).decode()
json.dump({"p": out, "box": BOX}, open("try.json", "w")); subprocess.run(["rm", "-rf", "flood", "z.nc"])
