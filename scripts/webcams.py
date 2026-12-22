#!/usr/bin/env python3
"""
Webcams in the cold parts of the world, for webcams.html and the stations on antarctica.html.

The pictures are not copied: the page shows them straight from the server of the owner, with a link to the owner's page.
This script only finds the address of the newest picture (some change every ten minutes) and asks how old it is, so that an
old picture is never shown as if it were live. Runs every hour (news.yml). Writes data/webcams.json.

Who allows it: NOAA (public domain); foto-webcam.eu (says on every camera's page that showing it is allowed when a click opens that page
and the picture keeps its shape); the Australian, British and German polar institutes show theirs to everyone, with credit here.
To add one: a line in CAMS. Only institutes, or owners who say that it is allowed.
"""
import datetime as dt
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "webcams.json"
UA = {"User-Agent": "ASIF-Charts/1.0 (https://freegrasss.github.io/asif-charts-demo/)"}
AAD, BAS, FOTO = "https://www.antarctica.gov.au/antarctic-operations/webcams/{}/", "https://files.bas.ac.uk/webcams/pub/{}/latest/latest.jpg", "https://www.foto-webcam.eu/webcam/{}/"
ANT, ARC, ALP = "Antarctica", "Arctic", "Glaciers in the Alps"
A, B, N, G = "Australian Antarctic Program", "British Antarctic Survey", "NOAA Global Monitoring Laboratory", "foto-webcam.eu"
# id, part, name, what you see, owner, page, picture (or None: look for it on the page)
CAMS = [
    ("southpole", ANT, "South Pole", "The Amundsen-Scott station, seen from the roof of the clean air laboratory", N, "https://gml.noaa.gov/obop/spo/livecamera.html", "https://gml.noaa.gov/webdata/spo/webcam/cmdlfullsize.jpg"),
    ("halley", ANT, "Halley VI", "The station on skis, on the Brunt Ice Shelf", B, "https://www.bas.ac.uk/polar-operations/sites-and-facilities/facility/halley/", BAS.format("halley")),
    ("neumayer", ANT, "Neumayer III", "The German station on the Ekström Ice Shelf", "Alfred Wegener Institute", "https://www.awi.de/en/fleet-stations/stations/neumayer-station-iii.html", "https://www.awi.de/NM_WebCam/neumayerW.0000.jpg"),
    ("casey", ANT, "Casey", "East Antarctica, across from Australia", A, AAD.format("casey"), None),
    ("davis", ANT, "Davis", "The Vestfold Hills, and the sea ice in front of them", A, AAD.format("davis"), None),
    ("mawson", ANT, "Mawson", "At the foot of the ice sheet", A, AAD.format("mawson"), None),
    ("rothera", ANT, "Rothera", "Antarctic Peninsula: the wharf and the runway", B, "https://www.bas.ac.uk/polar-operations/sites-and-facilities/facility/rothera/", BAS.format("rothera")),
    ("signy", ANT, "Signy", "South Orkney Islands", B, "https://www.bas.ac.uk/data/our-data/images/webcams/", BAS.format("signy")),
    ("kep", ANT, "King Edward Point", "South Georgia, where Shackleton is buried", B, "https://www.bas.ac.uk/data/our-data/images/webcams/", BAS.format("kep")),
    ("barrow", ARC, "Utqiaġvik (Barrow)", "Northern Alaska: the observatory, with the town on the horizon", N, "https://gml.noaa.gov/obop/brw/livecamera.html", "https://gml.noaa.gov/webdata/brw/webcam/town.jpg"),
    ("barrow2", ARC, "Utqiaġvik, the roof", "The buildings of the observatory on the tundra", N, "https://gml.noaa.gov/obop/brw/livecamera.html", "https://gml.noaa.gov/webdata/brw/webcam/archive.jpg"),
] + [(i, ALP, name, what, G, FOTO.format(i), FOTO.format(i) + "current/720.jpg") for i, name, what in [
    ("hintereisferner1", "Hintereisferner", "Austria. One of the best measured glaciers in the world"),
    ("hintereisferner2", "Hintereisferner, to the south", "Austria. The other side of the same glacier"),
    ("freiwandeck", "Pasterze", "Austria. The longest glacier of the country, under the Großglockner"),
    ("oberwalderhuette", "Upper Pasterze", "Austria. The snow that feeds the glacier"),
    ("simonyhuette", "Hallstätter Glacier", "Austria. On the Dachstein"),
    ("grossvenediger", "Großvenediger", "Austria. From the Kürsinger hut"),
    ("rudolfshuette", "Weißsee", "Austria. The basin of the Weißsee, in the High Tauern"),
    ("sonnblick", "Sonnblick", "Austria. The observatory at 3,106 metres, measuring since 1886"),
    ("konkordiahuette", "Aletsch Glacier", "Switzerland. The largest glacier of the Alps, at Konkordiaplatz"),
    ("langenferner", "Langenferner", "Italy. The glaciers of the Cevedale"),
    ("becherhaus", "Übeltalferner", "Italy. The largest glacier of South Tyrol"),
    ("weissbrunnferner", "Weißbrunnferner", "Italy. Also called Fontana Bianca"),
    ("zugspitze-sued", "Zugspitze", "Germany. The plateau with what is left of the Schneeferner"),
]]


def ask(url, method="GET"):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA, method=method), timeout=30)


def look(cam):
    i, part, name, what, owner, page, image = cam
    d = {"id": i, "part": part, "name": name, "what": what, "owner": owner, "page": page}
    try:
        if image is None:
            with ask(page) as r:
                image = re.findall(r"https://images\.antarctica\.gov\.au/webcams/[^\"'\s]+\.jpg", r.read().decode("utf-8", "replace"))[0]
        d["image"] = image
        with ask(image, "HEAD") as r:
            when = r.headers.get("Last-Modified")
        if when:
            d["time"] = parsedate_to_datetime(when).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception as e:
        print(f"[webcams] {name}: {e!r}")
    return d


def main():
    try:
        old = {c["id"]: c for c in json.loads(OUT.read_text())["cams"]}
    except Exception:
        old = {}
    with ThreadPoolExecutor(4) as pool:
        cams = list(pool.map(look, CAMS))
    for c in cams:                                            # no answer this time: keep what was known, with its own time
        if "time" not in c and c["id"] in old:
            c.update({k: old[c["id"]][k] for k in ("image", "time") if k in old[c["id"]]})
    now = dt.datetime.now(dt.timezone.utc)
    OUT.write_text(json.dumps({"updated": now.strftime("%Y-%m-%d %H:%M UTC"), "cams": cams}, indent=1, ensure_ascii=False))
    fresh = sum("time" in c and now - dt.datetime.fromisoformat(c["time"].replace("Z", "+00:00")) < dt.timedelta(hours=36) for c in cams)
    print(f"[webcams] {fresh} of {len(cams)} fresh")


if __name__ == "__main__":
    main()
