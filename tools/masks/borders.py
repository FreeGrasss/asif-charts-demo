"""The borders between the seas as lines, for the maps of HYCOM: data/masks/borders.json from data/masks/masks25.npz (python3 tools/masks/borders.py, from the
top folder). Per mask: "l", lines of [latitude, longitude, ...] in hundredths of a degree, made smooth because the masks are steps of 25 km; "n", where the name
of every sea goes. Only where water meets water: along a coast there is no line. 15 is open water that belongs to no sea in that mask."""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
ROOT = Path(__file__).resolve().parents[2]; z = np.load(ROOT / "data/masks/masks25.npz"); seas = json.loads((ROOT / "data/masks/masks.json").read_text())["seas"]
E, A = .081816153, 6378.273; t = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2); P0 = np.radians(70); M0 = np.cos(P0) / np.sqrt(1 - (E * np.sin(P0)) ** 2)


def place(i, j):                                            # corner of a cell (row, column) to latitude and longitude: the polar grid of NSIDC, 45 W down
    x, y = -3850 + 25 * np.asarray(j, float), 5850 - 25 * np.asarray(i, float); q = np.hypot(x, y) * t(P0) / (A * M0); p = np.pi / 2 - 2 * np.arctan(q)
    for _ in range(6): p = np.pi / 2 - 2 * np.arctan(q * ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2))
    return np.degrees(p), (np.degrees(np.arctan2(x, -y)) - 45 + 180) % 360 - 180


def simple(p, far=.22):
    if len(p) < 3: return p
    a, b = p[0], p[-1]; d = b - a; n = np.hypot(*d); q = np.hypot(*(p - a).T) if n < 1e-9 else np.abs(d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0])) / n; k = int(q.argmax())
    return np.vstack([simple(p[:k + 1])[:-1], simple(p[k:])]) if q[k] > far else np.array([a, b])


out = {}
for name in ("ct", "nsidc2007", "nsidc2023", "masie", "iho"):
    g = z[name].astype(int); g[z["sea"] & (g == 0)] = 15; link = defaultdict(set)
    for i, j in np.argwhere((g[:, 1:] != g[:, :-1]) & (g[:, 1:] > 0) & (g[:, :-1] > 0)): link[(i, j + 1)].add((i + 1, j + 1)); link[(i + 1, j + 1)].add((i, j + 1))
    for i, j in np.argwhere((g[1:] != g[:-1]) & (g[1:] > 0) & (g[:-1] > 0)): link[(i + 1, j)].add((i + 1, j + 1)); link[(i + 1, j + 1)].add((i + 1, j))
    lines, used = [], set()
    for ends in (True, False):                              # first from the ends and the places where three seas meet, then what is left: rings
        for a in list(link):
            if ends and len(link[a]) == 2: continue
            for b in list(link[a]):
                if (a, b) in used: continue
                way = [a, b]; used |= {(a, b), (b, a)}
                while len(link[way[-1]]) == 2:
                    c = [q for q in link[way[-1]] if q != way[-2]][0]
                    if (way[-1], c) in used: break
                    used |= {(way[-1], c), (c, way[-1])}; way.append(c)
                if len(way) < 5: continue
                p = np.array(way, float); ring = way[0] == way[-1]; n = min(4, len(p) // 4); k = np.ones(2 * n + 1) / (2 * n + 1)
                for _ in range(2):
                    q = np.vstack([2 * p[0] - p[n:0:-1], p, 2 * p[-1] - p[-2:-n - 2:-1]]) if n else p; p = np.stack([np.convolve(q[:, c], k, "valid") for c in (0, 1)], 1)
                la, lo = place(*simple(p).T); lines.append([int(v) for w in zip((la * 100).round(), (lo * 100).round()) for v in w])
    names = []
    for s in range(1, 15):
        m = g == s
        if m.sum() < 60: continue
        d = distance_transform_edt(m); ci, cj = np.argwhere(m).mean(0); I, J = np.indices(m.shape); i, j = np.unravel_index((np.minimum(d, 12) - .06 * np.hypot(I - ci, J - cj) - 99 * ~m).argmax(), m.shape); la, lo = place(i + .5, j + .5); names.append([seas[s - 1], round(float(la), 1), round(float(lo), 1)])
    out[name] = {"l": lines, "n": names}; print(name, len(lines), "lines", sum(map(len, lines)) // 2, "points", len(names), "names")
(ROOT / "data/masks/borders.json").write_text(json.dumps(out, separators=(",", ":")))
