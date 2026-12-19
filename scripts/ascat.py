#!/usr/bin/env python3
"""Downloads the latest ASCAT sea ice images from NOAA OSPO.

NOAA publishes a list of dates and, per date, a list of image files.
This script finds the newest date and saves the images to charts/ascat/:
  NHe.gif (Arctic), ANT.gif (Antarctic), ALA.gif (Alaska), ROS.gif (Ross), WED.gif (Weddell)
plus ascat_date.txt with the image date.
"""
import datetime
import pathlib
import urllib.request

UA = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}
SITE = "https://www.ospo.noaa.gov"
BASE = SITE + "/Visualization01/cData/Atmosphere/ASCAT/assets/"
REGIONS = ["NHe", "ANT", "ALA", "ROS", "WED"]
OUT = pathlib.Path("ascat")


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def main():
    OUT.mkdir(exist_ok=True)
    dates = [l.split("|")[0].strip() for l in fetch(BASE + "ASCAT_ICE_dates.txt").decode().splitlines() if l.strip()]
    for jdate in reversed(dates):
        ymd = datetime.datetime.strptime(jdate, "%Y%j").strftime("%Y%m%d")
        try:
            files = [l.strip() for l in fetch(f"{BASE}{ymd}_ASCATice-MetOp-C.txt").decode().splitlines() if l.strip()]
            print(f"[ASCAT] {ymd}: {len(files)} files, e.g. {files[:2]}")
        except Exception as e:
            print(f"[ASCAT] {jdate}: no file list ({e})")
            continue
        got = 0
        for region in REGIONS:
            match = next((f for f in files if f"_{region}" in f or f"-{region}" in f or region in f.split("/")[-1]), None)
            if not match:
                continue
            path = match if match.startswith("http") else SITE + "/" + match.lstrip("/")
            try:
                (OUT / f"{region}.gif").write_bytes(fetch(path))
                got += 1
            except Exception as e:
                print(f"[ASCAT] {region} failed: {e}")
        if got:
            day = datetime.datetime.strptime(jdate, "%Y%j").date()
            (OUT / "ascat_date.txt").write_text(day.isoformat())
            print(f"[ASCAT] {got} images for {day}")
            return
    raise RuntimeError("No ASCAT images found")


if __name__ == "__main__":
    main()
