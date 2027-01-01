"""Last step: gives every mask the same numbers for the seas and saves data/masks/masks25.npz (for scripts/masks.py) and data/masks/masks.json (for the
page). First run make_masks.py and nsidc0780.py in the test lane. python3 combine.py <masks_raw.npz> <n2023.npz>
Cryosphere Today's own file is gone. What is left is its picture, adapted by Neven: it is drawn on this very grid, one pixel per cell, so the borders are
exact, except under the black digits and in the thin edges, where the nearest colour is taken."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent
z, n = np.load(sys.argv[1]), np.load(sys.argv[2]); sea = z["anc_surface_type"] == 50; la, lo = z["anc_latitude"], z["anc_longitude"]
SEAS = ["Central Arctic", "Canadian Archipelago", "Beaufort Sea", "Chukchi Sea", "Bering Sea", "East Siberian Sea", "Laptev Sea", "Kara Sea", "Barents Sea", "Greenland Sea", "Baffin Bay & Labrador Sea", "Gulf of St. Lawrence", "Hudson Bay", "Sea of Okhotsk"]
def turn(a, t):
    o = np.zeros(a.shape, np.uint8)
    for k, v in t.items(): o[a == k] = v
    return np.where(sea, o, 0).astype(np.uint8)
im = np.array(Image.open(HERE / "cryosphere_today.png").convert("RGB")).astype(int); COL = {1: (153, 255, 0), 2: (204, 204, 204), 3: (0, 255, 153), 4: (204, 204, 204), 5: (255, 204, 0), 6: (0, 153, 0), 7: (51, 51, 102), 8: (255, 153, 204), 9: (153, 153, 102), 10: (102, 102, 51), 11: (204, 0, 255), 12: (51, 153, 51), 13: (102, 51, 51), 14: (153, 153, 102), 99: (0, 51, 102)}
g = np.zeros((448, 304, 3), int) - 999; g[1:445, 1:304] = im[:, :303]; c = np.full((448, 304), -1)
for k, v in COL.items(): c[(np.abs(g - v).max(2) < 4)] = k
c[(c == 2) & (lo > -180) & ((lo < -140) | (lo > 100))] = 4; c[(c == 4) & (lo > -140) & (lo < 0)] = 2; c[(c == 14) & (np.abs(lo) < 90)] = 9; c[(c == 9) & (lo > 100)] = 14; c[:46, 90:160][c[:46, 90:160] == 99] = 99
i = distance_transform_edt(c < 0, return_distances=False, return_indices=True); ct = c[i[0], i[1]]; ct[ct == 99] = 0
q = n[[k for k in n.files if "PS-N3.125km" in k and k.endswith("|sea_ice_region")][0]]; q = q[4::8, 4::8]
out = {"ct": np.where(sea, ct, 0).astype(np.uint8),
       "nsidc2007": turn(z["nsidc2007"], {15: 1, 14: 2, 13: 3, 12: 4, 3: 5, 11: 6, 10: 7, 9: 8, 8: 9, 7: 10, 6: 11, 5: 12, 4: 13, 2: 14}),
       "masie": turn(z["masie"], {11: 1, 9: 2, 1: 3, 2: 4, 12: 5, 3: 6, 4: 7, 5: 8, 6: 9, 7: 10, 8: 11, 10: 13, 14: 14}),
       "nsidc2023": turn(q, {1: 1, 12: 2, 2: 3, 3: 4, 13: 5, 4: 6, 5: 7, 6: 8, 7: 9, 8: 10, 9: 11, 10: 12, 11: 13, 14: 14}),
       "iho": turn(z["iho"], {26: 1, 9: 1, 25: 2, 4: 3, 3: 4, 2: 5, 18: 6, 34: 7, 33: 8, 28: 9, 17: 9, 29: 10, 8: 11, 7: 11, 5: 11, 22: 12, 24: 13, 6: 13, 32: 14})}
# cells of the coast that a rougher land map left without a sea: the sea next to them (at most 60 km), never where the mask itself says "no sea" in open water
raw = {"ct": c, "nsidc2007": z["nsidc2007"], "masie": z["masie"], "iho": z["iho"]}
for k, land in (("ct", c < 0), ("nsidc2007", np.isin(z["nsidc2007"], (0, 20, 21))), ("masie", z["masie"] == 0), ("iho", z["iho"] == 0)):
    lost = sea & (out[k] == 0) & land; d, i = distance_transform_edt(out[k] == 0, return_indices=True); near = lost & (d <= 2.4); out[k][near] = out[k][i[0], i[1]][near]; print(k, lost.sum(), "coastal cells,", near.sum(), "given to the sea next to them")
s = np.sin(np.radians(la)); e = .081816153; m = lambda p: np.cos(p) / np.sqrt(1 - e * e * np.sin(p) ** 2); t = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - e * np.sin(p)) / (1 + e * np.sin(p))) ** (e / 2)
p0, p = np.radians(70), np.radians(np.minimum(la, 89.99)); k = m(p0) * t(p) / (t(p0) * m(p)); cell = (.625 / k ** 2).astype(np.float32)          # thousand km2
Path(ROOT / "data/masks").mkdir(exist_ok=True); np.savez_compressed(ROOT / "data/masks/masks25.npz", cell=cell, sea=sea & (la > 45), **out)
size = {a: [round(float(cell[b == j].sum())) for j in range(1, 15)] for a, b in out.items()}
for j, w in enumerate(SEAS): print(f"{w:28}", *[f"{size[a][j]:6}" for a in out])
def pack(a):                                                                         # rows 40 to 400, run lengths: value, how often
    a = a[40:400, 20:300].ravel(); at = np.flatnonzero(np.diff(a)) + 1; at = np.r_[0, at, len(a)]; return [v for i, j in zip(at[:-1], at[1:]) for v in (int(a[i]), int(j - i))]
(ROOT / "data/masks/masks.json").write_text(json.dumps({"w": 280, "h": 360, "seas": SEAS, "size": size, "land": pack((z["anc_surface_type"] != 50).astype(int)), "masks": {a: pack(b) for a, b in out.items()}}, separators=(",", ":")))
if len(sys.argv) > 3:
    pal = np.array([(200, 220, 235)] + [COL[j] for j in range(1, 15)], np.uint8); pal[4] = (120, 120, 120); Image.fromarray(np.concatenate([np.where((z["anc_surface_type"] != 50)[..., None], 255, pal[b])[60:400, 40:290].astype(np.uint8) for b in out.values()], 1)).resize((1875, 510)).save(sys.argv[3])
