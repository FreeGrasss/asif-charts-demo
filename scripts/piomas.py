#!/usr/bin/env python3
"""PIOMAS Arctic sea ice volume for ASIF Charts: finds the latest daily file on the data page of the Polar Science Center
(University of Washington) and saves it as PIOMAS_Volume.csv. The charts on volume.html are drawn in the page from that file."""
import gzip
import io
import re
import urllib.parse
import urllib.request

import pandas as pd

DATA_PAGE = "https://psc.apl.uw.edu/research/projects/arctic-sea-ice-volume-anomaly/data/"
HEADERS = {"User-Agent": "ASIF-Charts (Arctic Sea Ice Forum members; daily chart update)"}


def fetch(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def find_daily_file():
    html = fetch(DATA_PAGE).decode("utf-8", "replace")
    links = re.findall(r'href="([^"]*PIOMAS\.vol\.daily[^"]*\.dat\.gz)"', html)
    if not links:
        raise RuntimeError("No PIOMAS daily volume file found on the data page")
    link = sorted(set(links))[-1]
    return urllib.parse.urljoin(DATA_PAGE, link)


def load():
    url = find_daily_file()
    print(f"[PIOMAS] Downloading {url}")
    raw = gzip.decompress(fetch(url)).decode("utf-8", "replace")
    df = pd.read_csv(io.StringIO(raw), sep=r"\s+", comment=None)
    df.columns = ["year", "day", "volume"][: len(df.columns)]
    df = df.apply(pd.to_numeric, errors="coerce").dropna()
    df["year"] = df["year"].astype(int)
    df["day"] = df["day"].astype(int)
    df["date"] = pd.to_datetime(df["year"].astype(str), format="%Y") + pd.to_timedelta(df["day"] - 1, unit="D")
    df.to_csv("PIOMAS_Volume.csv", index=False)
    return df


def main():
    df = load()
    print(f"[PIOMAS] Latest day in data: {df.iloc[-1]['date']:%Y-%m-%d}")


if __name__ == "__main__":
    main()
