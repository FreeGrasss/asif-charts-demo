#!/usr/bin/env python3
"""The glaciers of Greenland on the Map of the Arctic. Run after atlas.py: puts them into data/atlas.json, in place of the ones that are there.
Names and places: Bjørk, Kruse and Michaelsen 2015, "Getting Greenland's glaciers right", The Cryosphere 9, 2215-2218, doi 10.5194/tc-9-2215-2015 (CC BY 3.0):
all 733 official names. glaciers.csv is their table with fewer columns: lat; lon; official name; other names; I (from the ice sheet) or L (a local glacier or ice cap)."""
import csv, json, math
from pathlib import Path
HERE = Path(__file__).parent; F = HERE.parent.parent / "data/atlas.json"
xy = lambda la, lo: (lambda r, a: (round((r * math.sin(a) / 3956.6 + 1) * 500, 1), round((r * math.cos(a) / 3956.6 + 1) * 500, 1)))(2 * 6371 * math.tan(math.radians(90 - la) / 2), math.radians(lo + 45))
# the well-known ones: place, the name on the map, rank, story (only facts that can be checked)
KNOWN = [
    (69.17, -49.8, "Sermeq Kujalleq (Jakobshavn)", 3, "One of the fastest glaciers in the world, and the greatest maker of icebergs in Greenland. They float out past Ilulissat into Disko Bay. The iceberg that sank the Titanic probably came from this coast."),
    (80.75, -60.5, "Petermann Glacier", 3, "One of the last glaciers of Greenland with a long tongue that floats on the sea. In August 2010 an ice island of some 250 square kilometres broke off, and in 2012 another one, half that size."),
    (79.6, -22.0, "Nioghalvfjerdsbræ (79 North)", 3, "Its floating tongue is the largest that Greenland has left, some 70 to 80 kilometres long. The name is Danish for its latitude: seventy-nine."),
    (78.9, -21.0, "Zachariæ Isstrøm", 4, "The southern neighbour of 79 North. It lost most of its floating tongue in the first years of this century and has been pulling back since."),
    (66.4, -38.2, "Helheim Glacier", 3, "Named after the realm of the dead in the old Norse stories. One of the largest makers of icebergs on the east coast, watched closely since it suddenly sped up and pulled back around 2003 to 2005."),
    (68.6, -33.0, "Kangerlussuaq Glacier", 3, "The largest glacier on the east coast of Greenland. It pulled back by several kilometres in the winter of 2004 to 2005."),
    (79.7, -64.0, "Humboldt Glacier", 3, "The widest glacier front of the northern hemisphere: about 110 kilometres of ice along Kane Basin. Named after Alexander von Humboldt."),
    (77.1, -22.5, "Storstrømmen", 4, "A glacier that surges: it lies still for decades and then runs forward for a few years, the last time around 1978 to 1984. The name means the great stream."),
]
def main():
    d = json.loads(F.read_text()); d["names"] = [q for q in d["names"] if q[0] != "glacier"]; out, used = [], set()
    rows = list(csv.reader(open(HERE / "glaciers.csv", encoding="utf8"), delimiter=";"))
    for la, lo, name, rank, story in KNOWN:
        key = {"Sermeq Kujalleq (Jakobshavn)": "Jakobshavn Isbræ", "Petermann Glacier": "Petermann", "Zachariæ Isstrøm": "Zachariae", "Helheim Glacier": "Helheim", "Kangerlussuaq Glacier": "Kangerlussuaq Gletsjer", "Humboldt Glacier": "Humboldt", "Storstrømmen": "Storstrømmen"}.get(name)
        best = next((i for i, q in enumerate(rows) if key and (q[2].startswith(key) or key in q[3])), None)
        if best is None:                                                          # 79 North is not in the table under that name
            print(name, "own place"); out.append(["glacier", rank, name, *xy(la, lo), story, la, lo]); continue
        r = rows[best]; far = 111 * math.hypot(float(r[0]) - la, (float(r[1]) - lo) * math.cos(math.radians(la)))
        print(f"{name}: {r[2]} ({r[3]}), {far:.0f} km"); used.add(best); la, lo = float(r[0]), float(r[1]); out.append(["glacier", rank, name, *xy(la, lo), story + (f"\nOfficial name: {r[2]}." if r[2] == "Sermersuaq" else ""), la, lo])
    for i, (la, lo, name, other, kind) in enumerate(rows):
        if i not in used:
            la, lo = float(la), float(lo); out.append(["glacier", 6 if kind == "I" else 7, name, *xy(la, lo), ("Flows out of the ice sheet." if kind == "I" else "A local glacier or ice cap, apart from the ice sheet.") + (f" Also called {other}." if other else ""), la, lo])
    d["names"] += out; d["links"] = json.loads((HERE / "links.json").read_text()); F.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":"))); print(len(out), "glaciers,", F.stat().st_size // 1000, "KB")
if __name__ == "__main__":
    main()
