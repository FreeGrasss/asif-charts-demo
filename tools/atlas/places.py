#!/usr/bin/env python3
"""The names for the search on the weather map: data/places.txt, one line a place: name|other names|country (or the kind)|longitude|latitude, the largest first.
Towns with more than 15,000 people and all capitals of provinces: GeoNames, CC BY 4.0 (https://download.geonames.org/export/dump/cities15000.zip). Seas, islands, glaciers and stations of the north: our own Map of the Arctic (data/atlas.json).
  python3 tools/atlas/places.py cities15000.txt     from the main folder; run it again after a change in names.txt"""
import json, math, re, sys, unicodedata
low = lambda t: unicodedata.normalize("NFD", t.lower().replace("æ", "ae").replace("ø", "o").replace("ß", "ss").replace("đ", "d").replace("ł", "l")).encode("ascii", "ignore").decode()
KIND = {"sea": "sea", "strait": "strait", "island": "island", "glacier": "glacier", "place": "place in the Arctic", "land": "land", "mountain": "mountains", "river": "river", "floor": "sea floor"}
out, seen = [], set()
for f in sorted((l.rstrip("\n").split("\t") for l in open(sys.argv[1], encoding="utf8")), key=lambda f: -int(f[14] or 0)):
    name, people, more = f[1].replace("|", " "), int(f[14] or 0), []
    if f[7] in ("PPLX", "PPLH", "PPLQ", "PPLW"): continue                 # parts of a town, and what is no longer there
    if people > 100000 or f[7] == "PPLC":                                  # other names of the larger towns, in our letters: Cologne, Ghent, Antwerp
        for q in f[3].split(","):
            if 3 < len(q) < 24 and re.fullmatch(r"[A-Z][A-Za-z' .-]+", q) and not low(name).startswith(low(q)) and not low(q).startswith(low(name)) and low(q) not in map(low, more) and not q.isupper(): more.append(q)
    out.append(f"{name}|{','.join(more[:40])}|{f[8]}|{float(f[5]):.2f}|{float(f[4]):.2f}"); seen.add((low(name), round(float(f[4]))))
towns = len(out); R = math.tan(math.radians(90 - 55.5) / 2)      # the map of atlas.py
north = []
for q in json.load(open("data/atlas.json"))["names"]:
    x, y = q[3] / 500 - 1, q[4] / 500 - 1; la = 90 - 2 * math.degrees(math.atan(math.hypot(x, y) * R)); lo = (math.degrees(math.atan2(x, y)) - 45 + 540) % 360 - 180
    if (low(q[2]), round(la)) in seen: continue
    seen.add((low(q[2]), round(la))); north.append((q[1], f"{q[2].replace('|', ' ')}||{KIND[q[0]]}|{lo:.2f}|{la:.2f}"))
out = [l for n, l in sorted(north, key=lambda q: q[0]) if n <= 2] + out + [l for n, l in sorted(north, key=lambda q: q[0]) if n > 2]
open("data/places.txt", "w", encoding="utf8").write("\n".join(out)); print(towns, "towns,", len(north), "names of the north"); print([l for l in out if re.match(r"(Tromsø|Alert|Köln|Gent|Bangkok|Lincoln Sea|Bering Strait|Antwerpen|Deurne|Roma|Rome|München|Munich|Moscow|Den Haag|The Hague)\|", l)])
