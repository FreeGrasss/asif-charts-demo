#!/usr/bin/env python3
"""Uploads the films of film.py to Freegrass's YouTube channel. youtube.py <folder with the mp4s>
Needs three secrets: YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN (made with tools/youtube_login.py). Without them it does nothing.
YT_PRIVACY: private (the standard), unlisted or public. YouTube locks everything that comes in through a project without its audit as private, and that can't be undone for a video:
so first the audit form (support.google.com/youtube/contact/yt_api_form), then public."""
import datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
KEYS = [os.environ.get(k, "") for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")]; PRIVACY = os.environ.get("YT_PRIVACY") or "private"; SITE = "https://freegrasss.github.io/asif-charts-demo/weather.html"
TEXT = {"1": ("Arctic storms of the last two weeks", "Temperature and wind over the Arctic, with every low and high. The number pops up when a storm is at its deepest."), "2": ("The jet stream around the globe", "The wind at ten kilometres, the river of air that steers the storms, in the coming days."),
        "3": ("Atmospheric rivers", "Where the wind carries the most water vapour, in the coming days."), "4": ("The polar vortex this month", "The wind at thirty kilometres. In winter this ring keeps the cold locked in.")}
def main():
    if not all(KEYS): print("no YouTube keys yet: nothing uploaded"); return
    try: token = json.loads(urllib.request.urlopen("https://oauth2.googleapis.com/token", urllib.parse.urlencode({"client_id": KEYS[0], "client_secret": KEYS[1], "refresh_token": KEYS[2], "grant_type": "refresh_token"}).encode(), timeout=60).read())["access_token"]
    except urllib.error.HTTPError as e: raise SystemExit(f"YouTube does not accept the login any more ({e.code}): run tools/youtube_login.py again")
    for f in sorted(Path(sys.argv[1]).glob("*.mp4")):
        t = TEXT.get(f.name[0])
        if not t: continue
        body = {"snippet": {"title": f"{t[0]} | {dt.date.today():%-d %B %Y}", "description": f"{t[1]}\n\nThe live map, for any place and any period: {SITE}\n\nData: NOAA GFS. Drawn by ASIF Charts, made by FreeGrass with the help of AI, for the Arctic Sea Ice Forum: https://forum.arctic-sea-ice.net/", "tags": ["Arctic", "weather", "sea ice", "jet stream", "polar vortex"], "categoryId": "28"}, "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False}}
        size = f.stat().st_size; head = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
        try:
            place = urllib.request.urlopen(urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", json.dumps(body).encode(), head), timeout=60).headers["Location"]
            got = json.loads(urllib.request.urlopen(urllib.request.Request(place, f.read_bytes(), {"Content-Type": "video/mp4", "Content-Length": str(size)}, method="PUT"), timeout=900).read()); print("uploaded", f.name, "https://youtu.be/" + got["id"], got["status"]["privacyStatus"])
        except urllib.error.HTTPError as e: print(f"::warning::{f.name}: {e.code} {e.read()[:300]!r}")
if __name__ == "__main__": main()
