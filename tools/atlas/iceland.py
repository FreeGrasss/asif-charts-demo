#!/usr/bin/env python3
"""Iceland and the Faroe Islands (faroe.txt), and Svalbard, Lapland, the Russian islands, Alaska and Labrador (north.txt) on the Map of the Arctic and on the globe (Freegrass, 29 December 2026: "Iceland isn't filled in yet"). Run after atlas.py and glaciers.py: puts the names and stories of
iceland.txt into data/atlas.json, in place of the ones that are there, and into the search of the weather map and the globe (data/places.txt). Run it again after places.py too.
Places: GeoNames (CC BY 4.0), a few by hand, laid beside the coordinates of Wikipedia. The official register of Iceland (Náttúrufræðistofnun, IS 50V Örnefni, 200,000 names, CC BY 4.0) is open,
but its server keeps robots out: not used. Somebody could download it by hand."""
import json, math
from pathlib import Path
HERE = Path(__file__).parent; F, P = HERE.parent.parent / "data/atlas.json", HERE.parent.parent / "data/places.txt"
xy = lambda la, lo: (lambda r, a: (round((r * math.sin(a) / 3956.6 + 1) * 500, 1), round((r * math.cos(a) / 3956.6 + 1) * 500, 1)))(2 * 6371 * math.tan(math.radians(90 - la) / 2), math.radians(lo + 45))
KIND = {"sea": "sea", "island": "island", "glacier": "glacier", "place": "place in the Arctic", "land": "land", "mountain": "mountains", "river": "river", "strait": "strait"}
rows = [l.split("|") for f in ("iceland.txt", "faroe.txt", "north.txt") for l in (HERE / f).read_text(encoding="utf8").splitlines() if l and l[0] != "#"]; assert all(len(q) == 7 for q in rows)
d = json.loads(F.read_text()); new = {q[2]: xy(float(q[3]), float(q[4])) for q in rows}; here = lambda q: q[2] in new and math.dist(q[3:5], new[q[2]]) < 25
gone = [q[2] for q in d["names"] if here(q)]; d["names"] = [q for q in d["names"] if not here(q)]; links = json.loads((HERE / "links.json").read_text())
for g, rank, name, la, lo, wiki, story in rows:
    la, lo = float(la), float(lo); d["names"].append([g, int(rank), name, *xy(la, lo), story, la, lo])
    if wiki: links["wiki"][f"{g}|{name}"] = wiki
d["links"] = links; F.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"))); (HERE / "links.json").write_text(json.dumps(links, ensure_ascii=False, indent=1))
old = P.read_text(encoding="utf8").split("\n"); have = {(l.split("|")[0].split(" (")[0], round(float(l.split("|")[4]) / 2)) for l in old if len(l.split("|")) == 5}
add = [f"{q[2]}||{KIND[q[0]]}|{float(q[4]):.2f}|{float(q[3]):.2f}" for q in sorted(rows, key=lambda q: q[1]) if (q[2].split(" (")[0], round(float(q[3]) / 2)) not in have]; P.write_text("\n".join(old + add), encoding="utf8")
print(len(rows), "names,", len(gone), "replaced,", len(add), "new in the search,", F.stat().st_size // 1000, "KB")
