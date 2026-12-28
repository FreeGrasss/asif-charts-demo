"""The sea floor for the globe (layer "floor" in test/globe.js; Freegrass, 28 December 2026: "Bring over the depth of the sea floor too"). By hand, once, in the test lane. NOAA NCEI ETOPO 2022 (public domain).
floor.webp (lossless, grey): the depth as a code, see CODE; the land is filled with the nearest sea, so the coast stays sharp. shade.webp (grey): the light on the mountains of the floor, 0 = no ocean (land, and seas that are not joined to it, such as the Caspian)."""
import subprocess, numpy as np, json, base64, os, netCDF4
from scipy import ndimage as nd
from PIL import Image
CODE = ([0, 200, 1000, 6000, 11000], [1, 101, 151, 231, 251]); Image.MAX_IMAGE_PIXELS = None
u = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[(-89.99):8:(89.99)][(-179.99):8:(179.99)]"
for _ in range(3):
    if subprocess.run(["curl", "-gsSfL", "-m", "900", "-o", "zw.nc", u]).returncode == 0: break
d = netCDF4.Dataset("zw.nc"); z = np.asarray(d["z"][:], np.float32)[::-1]; print(z.shape, z.min(), z.max(), flush=True)
sea = z < 0; L, n = nd.label(sea); big = np.bincount(L.ravel()); big[0] = 0; keep = np.zeros(n + 1, bool); keep[big.argmax()] = True
for a, b in zip(L[:, 0], L[:, -1]):
    if a and b and (keep[a] or keep[b]): keep[a] = keep[b] = True
# seas behind a strait that is too narrow for this grid
for la, lo in ((43, 34), (46, 36.5), (20, 38), (27, 51), (58, 20), (65, 37)): i, j = int((90 - la) * 30), int((lo + 180) * 30); keep[L[i, j]] = L[i, j] > 0
o = keep[L]; print("ocean share", (o * np.cos(np.deg2rad(np.linspace(90, -90, z.shape[0])))[:, None]).mean() / (2 / np.pi), flush=True)
dep = np.where(o, -z, np.nan); w = np.cos(np.deg2rad(np.linspace(90, -90, z.shape[0])))[:, None] * o; print("mean depth", np.nansum(dep * w) / w.sum())
for t in (50, 100, 120, 130, 200, 1000, 3000, 4000, 5000, 6000): print("shallower than", t, round(float((w * (np.nan_to_num(dep, nan=9e9) < t)).sum() / w.sum() * 100), 1), "% of the ocean")
an = np.zeros_like(z, bool); la = np.linspace(90, -90, z.shape[0]); print("north of 66.5: shallower than 100 / 200:", *[round(float((w * (np.nan_to_num(dep, nan=9e9) < t))[la > 66.5].sum() / w[la > 66.5].sum() * 100), 1) for t in (50, 100, 200)])
ix = nd.distance_transform_edt(~o, return_distances=False, return_indices=True); f = np.where(o, dep, dep[tuple(ix)])
g = nd.gaussian_filter(np.where(o, z, -f), .8); m = 180 / z.shape[0] * 111195; gy, gx = np.gradient(g); gx = gx / (m * np.maximum(.12, np.cos(np.deg2rad(la)))[:, None]); gy = -gy / m; ex = 14; nn = np.sqrt((gx * ex) ** 2 + (gy * ex) ** 2 + 1); s = ((gx * ex) * .5 - gy * ex * .5 + .72) / nn; s = np.clip(150 + (s - .72) * 190, 40, 255)
out = {}
for W in (8192, 4096):
    S = (W, W // 2); F = np.asarray(Image.fromarray(f.astype(np.float32)).resize(S, Image.BOX if W < 5000 else Image.BILINEAR)); c = np.round(np.interp(F, *CODE)).astype(np.uint8); h = np.asarray(Image.fromarray(s.astype(np.float32)).resize(S, Image.BOX if W < 5000 else Image.BILINEAR)); k = np.asarray(Image.fromarray(o.astype(np.float32)).resize(S, Image.BOX)); h = np.where(k > .02, np.maximum(h, 40), 0).astype(np.uint8)
    for name, a, q in ((f"floor{W}", c, dict(lossless=True, quality=100, method=6)), (f"shade{W}", h, dict(quality=78, method=6))): Image.fromarray(a).convert("RGB").save(name + ".webp", **q); print(name, os.path.getsize(name + ".webp") / 1e6, "MB", flush=True); out[name] = base64.b64encode(open(name + ".webp", "rb").read()).decode()
json.dump(out, open("floor.tar.json", "w")); os.remove("zw.nc"); [os.remove(k + ".webp") for k in out]
