"""How thick the ice of Greenland is, in the blue of data/atlas-depth.webp, so the map can say what lies under the mouse (30 December 2026; a forum member asked whether the height was that of the ice or of the ground under it).
By hand, once, after depth.py: python3 tools/atlas/greenland_ice.py <surface.npz> <bed.npz>   (z in metres, la, lo: the two versions of NOAA ETOPO 2022, ice surface and bedrock, 60 seconds, 58.5 to 84 N, 76 to 8 W)
Blue: 0 no ice, else the thickness / 16 metres (at least 1). Red and green stay as they are."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_opening, map_coordinates
F = Path(__file__).resolve().parents[2] / "data/atlas-depth.webp"; N, R = 1600, np.tan(np.radians(90 - 55.5) / 2)
S, B = (np.load(p) for p in sys.argv[1:3]); la0, lo0 = S["la"], S["lo"]; s, b = S["z"].astype(float), B["z"].astype(float); ice = binary_opening((s - b > 10) & (s > 5), iterations=1); t = np.where(ice, s - b, 0)
o = (np.arange(N * 2) + .5) / (N * 2) * 2 - 1; X, Y = np.meshgrid(o, o); la = 90 - 2 * np.degrees(np.arctan(np.hypot(X, Y) * R)); lo = (np.degrees(np.arctan2(X, Y)) - 45 + 540) % 360 - 180
v = map_coordinates(t, [(la - la0[0]) / (la0[1] - la0[0]), (lo - lo0[0]) / (lo0[1] - lo0[0])], order=1, cval=0).reshape(N, 2, N, 2).mean((1, 3))
a = np.array(Image.open(F).convert("RGB")); a[..., 2] = np.where((v > 20) & (a[..., 0] == 0), np.clip(np.round(v / 16), 1, 255), 0)
Image.fromarray(a).save(F, lossless=True, method=6); print("cells with ice", int((a[..., 2] > 0).sum()), "thickest", int(a[..., 2].max()) * 16, "bytes", F.stat().st_size)
