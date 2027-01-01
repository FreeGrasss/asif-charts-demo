#!/usr/bin/env python3
"""
The picture of leads in the pack ice on the front page: the clearest recent one, found by itself. Run from inside charts/.

In the polar night leads are warmer than the ice around them, so the infrared camera of NASA's Aqua satellite (MODIS, band 31) sees them
as thin light lines, unless clouds are in the way. Every day this looks at three parts of the Arctic and gives each picture a mark: many
thin light lines and few clouds is good. Only a really clear picture replaces the old one; after one or two weeks a lesser one will do.
In summer there is nothing to find and the last picture stays, with its date.
NASA images are public domain. The contrast is raised and the colours are ours.

Writes maps/leads.jpg and maps/leads.json (date, place, mark).
"""
import datetime as dt
import io
import json
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path("maps")
UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
URL = ("https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={day}&BBOX={box}&CRS=EPSG:3413"
       "&LAYERS=MODIS_Aqua_Brightness_Temp_Band31_Night&FORMAT=image/jpeg&WIDTH=900&HEIGHT=600")
PLACES = {"Leads in the Beaufort Sea": (-2100000, -100000, -900000, 700000), "Leads in the Central Arctic": (-1100000, -300000, 100000, 500000),
          "Leads near Severnaya Zemlya": (-300000, 500000, 900000, 1300000)}
W, H = 660, 495


def blur(a, k):
    n = 2 * k + 1
    c = np.cumsum(np.cumsum(np.pad(a, ((k + 1, k), (k + 1, k)), "edge"), 0), 1)
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / n / n


def mark(a):
    """Thin light lines count for a picture; thin dark ones and broad patches (clouds) against it."""
    fine, broad = a - blur(a, 4), blur(a, 4) - blur(a, 25)
    return float((np.clip(fine - 3, 0, 20).mean() - np.clip(-fine - 3, 0, 20).mean()) * 100 / (broad.std() + 1))


def paint(a):
    z = a - blur(a, 40) * 0.75
    lo, hi = np.percentile(z, [2, 99.7])
    z = np.clip((z - lo) / (hi - lo), 0, 1)[..., None]
    dark, mid, light = np.array([10, 30, 54]), np.array([72, 130, 175]), np.array([255, 255, 255])
    return np.where(z < 0.55, dark + (mid - dark) * (z / 0.55), mid + (light - mid) * ((z - 0.55) / 0.45)).astype("uint8")


def main():
    try:
        old = json.loads((OUT / "leads.json").read_text())
    except Exception:
        old = {"date": "2000-01-01"}
    today = dt.datetime.now(dt.timezone.utc).date()
    age = (today - dt.date.fromisoformat(old["date"])).days
    need = 0.85 if age < 7 else 0.6 if age < 14 else 0.45
    best = None
    for back in (1, 2, 3):
        day = today - dt.timedelta(days=back)
        if day.isoformat() <= old["date"]:
            break
        for place, box in PLACES.items():
            try:
                with urllib.request.urlopen(urllib.request.Request(URL.format(day=day, box=",".join(map(str, box))), headers=UA), timeout=180) as r:
                    a = np.asarray(Image.open(io.BytesIO(r.read())).convert("RGB")).astype(float).mean(axis=2)
            except Exception as e:
                print(f"[leads] {place}, {day}: {e}")
                continue
            for x in (0, 120, 240):
                for y in (0, 105):
                    part = a[y:y + H, x:x + W]
                    if (part < 8).mean() > 0.01:              # black: the satellite did not see it
                        continue
                    m = mark(part)
                    if best is None or m > best[0]:
                        best = (m, day, place, paint(a)[y:y + H, x:x + W])
    if best is None or best[0] < need:
        print(f"[leads] the picture of {old['date']} stays; best new one: {best[0]:.2f} ({best[2]}, {best[1]}), needed {need}" if best else f"[leads] nothing newer than {old['date']}")
        return
    Image.fromarray(best[3]).save(OUT / "leads.jpg", quality=88)
    (OUT / "leads.json").write_text(json.dumps({"date": best[1].isoformat(), "place": best[2], "mark": round(best[0], 2)}))
    print(f"[leads] new picture: {best[2]}, {best[1]}, {best[0]:.2f}")


if __name__ == "__main__":
    main()
