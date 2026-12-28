"""The satellite pictures for the story of the Larsen B ice shelf (test/story.js): MODIS on NASA's Terra and Aqua, true colour, 250 m, from NASA Worldview Snapshots (public domain, name NASA).
The days were chosen by eye from all days of January to April 2002, February 2005 and January 2022: the ones with the fewest clouds over the bay. They never change, so this ran once (28 December 2026).
  python larsen_maps.py get <folder>      fetches the pictures (test lane)
  python larsen_maps.py make <folder>     writes stories/larsen/
The light parts are made a little darker, so that the ice shows something; nothing else is changed."""
import json, pathlib, sys, urllib.request, numpy as np
from PIL import Image
BOX = (-69, -63.6, -54, -67.6)      # west, north, east, south
DAYS = [("2002-01-31", "Terra"), ("2002-02-17", "Terra"), ("2002-02-23", "Terra"), ("2002-03-07", "Terra"), ("2002-03-17", "Terra"), ("2005-02-21", "Terra"), ("2022-01-16", "Aqua"), ("2022-01-26", "Terra")]
MON = "January February March".split(); F = pathlib.Path(sys.argv[2]); O = pathlib.Path(__file__).resolve().parent.parent / "stories" / "larsen"
if sys.argv[1] == "get":
    F.mkdir(exist_ok=True)
    for d, s in DAYS: (F / f"{d}{s[0]}.jpg").write_bytes(urllib.request.urlopen(f"https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={d}&BBOX={BOX[3]},{BOX[0]},{BOX[1]},{BOX[2]}&CRS=EPSG:4326&LAYERS=MODIS_{s}_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=2400&HEIGHT=1600", timeout=120).read())
else:
    O.mkdir(exist_ok=True, parents=True); L = []; curve = np.interp(np.arange(256), [0, 110, 215, 243, 255], [6, 98, 172, 219, 250]).astype(np.uint8)
    for i, (d, s) in enumerate(DAYS):
        Image.fromarray(curve[np.asarray(Image.open(F / f"{d}{s[0]}.jpg").convert("RGB"))]).save(O / f"d{d.replace('-', '')}.webp", quality=78, method=6); L.append([i + 1, f"{int(d[8:])} {MON[int(d[5:7]) - 1]} {d[:4]}", f"d{d.replace('-', '')}"])
    (O / "larsen.json").write_text(json.dumps({"box": BOX, "days": L})); print(L, sum(f.stat().st_size for f in O.iterdir()) / 1e6, "MB")
