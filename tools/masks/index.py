"""The five masks on the coastline of NSIDC's Sea Ice Index (26 December 2026). By hand, once, in the test lane: python3 tools/masks/index.py <masks25.npz> <a daily concentration map of G02135, .tif> <Arctic_region_mask_Meier_AnnGlaciol2007.msk> <out .npz>
masks25.npz was made on the coastline of the climate record. The Sea Ice Index calls a few dozen cells along the coast sea that are land there, so they belonged to no sea and were not counted.
Each of them gets the sea of the nearest cell; cells that both maps call sea stay as they were, also when a mask gives them to no sea on purpose (the Baltic, the open Atlantic).
NSIDC's own borders of 2007 are taken from its file as they are, without filling anything: then all 14 seas come out on NSIDC's official regional numbers, extent and area, to the rounding."""
import sys

import numpy as np
import tifffile
from scipy.ndimage import distance_transform_edt

m = {k: v for k, v in np.load(sys.argv[1]).items()}; q = tifffile.imread(sys.argv[2]); wet = (q != 2530) & (q != 2540); new = wet & ~m["sea"].astype(bool); print("cells that are sea only in the Sea Ice Index:", new.sum())
d, near = distance_transform_edt(~m["sea"].astype(bool), return_indices=True)
for k in m:
    if k in ("cell", "sea"): continue
    a = m[k].copy(); full = a[near[0], near[1]]; a[new & (d <= 2.4)] = full[new & (d <= 2.4)]; print(k, "filled", int((a != m[k]).sum())); m[k] = a
raw = np.frombuffer(open(sys.argv[3], "rb").read(), np.uint8)[-448 * 304:].reshape(448, 304); m["nsidc2007"] = np.zeros((448, 304), np.uint8)
for a, b in {15: 1, 14: 2, 13: 3, 12: 4, 3: 5, 11: 6, 10: 7, 9: 8, 8: 9, 7: 10, 6: 11, 5: 12, 4: 13, 2: 14}.items(): m["nsidc2007"][raw == a] = b
m["sea"] = m["sea"].astype(bool) | wet; np.savez_compressed(sys.argv[4], **m)
