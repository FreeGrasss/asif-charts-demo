"""The satellite pictures for the story of the Aral Sea (test/story.js): MODIS on NASA's Terra, true colour, from NASA Worldview Snapshots (public domain, name NASA). One clear day in August or early September of every year since 2000, chosen by eye (28 December 2026).
  python aral_maps.py      run in the test lane; writes aral.tar.json with the pictures. Every autumn: add the clearest day of the new year to DAYS"""
import base64, io, json, urllib.request
from PIL import Image
BOX = (57.6, 47.2, 62.2, 43.2); DAYS = {2000: "08-04", 2001: "08-26", 2002: "08-16", 2003: "08-26", 2004: "08-21", 2005: "08-04", 2006: "08-21", 2007: "08-04", 2008: "08-10", 2009: "08-10", 2010: "08-26", 2011: "09-02", 2012: "08-10", 2013: "08-21", 2014: "08-21", 2015: "08-26", 2016: "08-16", 2017: "08-16", 2018: "08-16", 2019: "08-16", 2020: "08-21", 2021: "08-10", 2022: "08-16", 2023: "08-04", 2024: "08-21", 2025: "08-10", 2026: "08-10"}
out = {"days": []}
for y, d in DAYS.items():
    b = urllib.request.urlopen(f"https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={y}-{d}&BBOX={BOX[3]},{BOX[0]},{BOX[1]},{BOX[2]}&CRS=EPSG:4326&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=1472&HEIGHT=1600", timeout=180).read()
    o = io.BytesIO(); Image.open(io.BytesIO(b)).convert("RGB").save(o, "WEBP", quality=76, method=6); out[f"a{y}"] = base64.b64encode(o.getvalue()).decode(); out["days"].append([y, f"{int(d[3:])} {'August' if d[1] == '8' else 'September'} {y}", f"a{y}"]); print(y, len(o.getvalue()) // 1000, "kB", flush=True)
json.dump({"box": BOX, **out}, open("aral.tar.json", "w"))
