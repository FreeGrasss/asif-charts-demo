"""The map of the Arctic (map.html): run by hand, only when something on it changes. python3 tools/atlas/atlas.py <folder with Natural Earth files>
Makes assets/atlas.webp (sea depth, land, glaciers, lakes and rivers, without a single word) and data/atlas.json (names, stories and currents, with
their place on the picture). Names and stories: names.txt. Currents, drawn by hand: currents.json. Map data: Natural Earth (public domain), GeoJSON
files from github.com/nvkelso/natural-earth-vector."""
import json
import sys
from pathlib import Path

import cairocffi as cairo
import numpy as np
from PIL import Image

HERE, SRC = Path(__file__).resolve().parent, Path(sys.argv[1])
ROOT, S, EDGE = HERE.parent.parent, 2800, 55.5            # pixels; the latitude in the middle of each side
R = np.tan(np.radians(90 - EDGE) / 2)


def xy(lon, lat):
    r, a = np.tan(np.radians(90 - np.asarray(lat, float)) / 2) / R, np.radians(np.asarray(lon, float) + 45)      # 45 west points down, as on NSIDC's maps
    return (1 + r * np.sin(a)) / 2 * S, (1 + r * np.cos(a)) / 2 * S


def rings(name, keep=lambda p: True, low=38):
    for f in json.loads((SRC / f"ne_{name}.json").read_text())["features"]:
        g = f["geometry"]
        if not g or not keep({k.lower(): v for k, v in f["properties"].items()}):
            continue
        c = g["coordinates"]; many = {"Polygon": [c], "MultiPolygon": c, "LineString": [[c]], "MultiLineString": [[l] for l in c]}[g["type"]]
        for poly in many:
            p = [np.array(q, float)[:, :2] for q in poly if len(q) > 1]
            if p and p[0][:, 1].max() > low:
                yield p, f["properties"]


sf = cairo.ImageSurface(cairo.FORMAT_RGB24, S, S); c = cairo.Context(sf); c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.set_line_join(cairo.LINE_JOIN_ROUND)
rgb = lambda h: [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def trace(q, close=True):
    q = q.copy(); q[:, 1] = np.maximum(q[:, 1], 25)
    if len(q) > 1:                                                                                                       # long straight edges get points in between
        out = [q[:1]]
        for a, b in zip(q[:-1], q[1:]):
            n = int(max(abs(b - a)) // 2) + 1; out.append(a + (b - a) * np.linspace(1 / n, 1, n)[:, None])
        q = np.concatenate(out)
    x, y = xy(q[:, 0], q[:, 1]); c.move_to(x[0], y[0])
    for a, b in zip(x[1:], y[1:]): c.line_to(a, b)
    if close: c.close_path()


def fill(name, colour, edge=None, w=1.0, keep=lambda p: True):
    for p, _ in rings(name, keep):
        for q in p: trace(q)
        c.set_source_rgb(*rgb(colour)); c.fill()
        if edge:                                                                                                          # the cut of the map data at 180 degrees is no coast
            for q in p:
                cut = np.abs(q[:, 0]) > 179.99; at = 0
                for i in range(1, len(q) + 1):
                    if i == len(q) or (cut[i] and cut[i - 1]):
                        if i - at > 1: trace(q[at:i], False)
                        at = i
            c.set_source_rgb(*rgb(edge)); c.set_line_width(w); c.stroke()


c.set_source_rgb(*rgb("#dcecf4")); c.paint()
for layer, colour in (("K_200", "#bcd8e8"), ("J_1000", "#9cc3db"), ("I_2000", "#80aecd"), ("H_3000", "#6699be"), ("G_4000", "#4f85ae")):
    fill(f"10m_bathymetry_{layer}", colour)
fill("10m_land", "#ece7da", "#7d8b8f", 1.3)
fill("10m_glaciated_areas", "#ffffff")
for p, a in rings("10m_rivers_lake_centerlines", lambda p: (p.get("scalerank") or 9) <= 7):
    rank = a.get("scalerank") or 7
    for q in p: trace(q, False)
    c.set_source_rgb(*rgb("#6fa3c4")); c.set_line_width(max(.9, 4.4 - rank * .5)); c.stroke()
fill("10m_lakes", "#c5deec", "#7fa9c2", .8, lambda p: (p.get("scalerank") or 9) <= 6)
c.set_source_rgba(.35, .3, .3, .55); c.set_line_width(1.6); c.set_dash([10, 7])
for p, _ in rings("10m_admin_0_boundary_lines_land"):
    for q in p: trace(q, False)
    c.stroke()
for lat in (60, 70, 80):
    trace(np.array([[-180, lat], [180, lat]], float), False); c.set_dash([3, 9]); c.set_source_rgba(.15, .3, .42, .45); c.set_line_width(1.6); c.stroke()
for lon in range(-180, 180, 30):
    trace(np.array([[lon, 30], [lon, 86]], float), False); c.stroke()
trace(np.array([[-180, 66.56], [180, 66.56]], float), False); c.set_dash([18, 10]); c.set_source_rgba(.55, .2, .15, .65); c.set_line_width(2.6); c.stroke()
im = Image.frombuffer("RGBA", (S, S), bytes(sf.get_data()), "raw", "BGRA", 0, 1).convert("RGB"); im.save(ROOT / "assets/atlas.webp", quality=84, method=6)

names, have = [], set()
put = lambda lat, lon: [round(float(v) / S * 1000, 1) for v in xy(lon, lat)]
for line in (HERE / "names.txt").read_text().splitlines():
    if line.strip() and line[0] != "#":
        g, rank, name, lat, lon, story = (line.split("|") + [""])[:6]; names.append([g, int(rank), name, *put(float(lat), float(lon)), story.strip(), float(lat), float(lon)]); have.add(name.lower())
# the smaller names, without a story, from Natural Earth
GROUP = {"Island": "island", "Island group": "island", "Range/mtn": "mountain", "Plateau": "mountain", "Pen/cape": "land", "bay": "sea", "gulf": "sea", "strait": "strait", "sound": "strait", "channel": "strait", "fjord": "sea"}
SKIP = {"parry islands", "kolyma mountains", "canadian arctic archipelago", "zemlya georga", "northwest passage", "kola", "scandinavia", "batu islands", "bering strait", "kolguyev island", "vaygach island", "new siberia", "tikahtnu inlet", "kolyma mountains"}
for src in ("10m_geography_regions_polys", "10m_geography_marine_polys"):
    for f in json.loads((SRC / f"ne_{src}.json").read_text())["features"]:
        p = {k.lower(): v for k, v in f["properties"].items()}; name, g = p.get("name_en") or p.get("name"), GROUP.get(p.get("featurecla"))
        if not name or not g or name.lower() in have or name.lower() in SKIP or not f["geometry"]:
            continue
        k = f["geometry"]; best = max([k["coordinates"]] if k["type"] == "Polygon" else k["coordinates"], key=lambda q: len(q[0])); q = np.array(best[0], float)[:, :2]; x, y = xy(q[:, 0], q[:, 1])
        if q[:, 1].mean() < 59: continue
        cx, cy = (x.min() + x.max()) / 2 / S * 1000, (y.min() + y.max()) / 2 / S * 1000
        if 0 < cx < 1000 and 0 < cy < 1000: names.append([g, 5 if (p.get("scalerank") or 9) <= 5 else 6, name, round(cx, 1), round(cy, 1), "", None, None]); have.add(name.lower())


def smooth(q, n=10):
    x, y = xy([p[1] for p in q], [p[0] for p in q]); P = np.stack([x, y], 1) / S * 1000; P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        a, b, d, e = P[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t ** 2 + (-a + 3 * b - 3 * d + e) * t ** 3))
    return [[round(float(v), 1) for v in p] for p in out + [P[-2]]]


more = dict(l.split("|", 1) for l in (HERE / "stories.txt").read_text().splitlines() if l.strip() and l[0] != "#")     # what few people know: under the text of names.txt, or alone
for q in names:
    if q[2] in more: q[5] = (q[5] + "\n" if q[5] else "") + more[q[2]]; q[1] = min(q[1], 5)
flow = [{"kind": k["kind"], "name": k["name"], "text": k["text"], "at": put(*k["at"]), **({"depth": k["depth"]} if "depth" in k else {}), "lines": [smooth(l) for l in k["lines"]]} for k in json.loads((HERE / "currents.json").read_text())]
(ROOT / "data/atlas.json").write_text(json.dumps({"names": names, "currents": flow}, ensure_ascii=False, separators=(",", ":")))
print(len(names), "names", len(flow), "currents", (ROOT / "assets/atlas.webp").stat().st_size // 1000, "KB")
