"""The maps for the story of Panama (test/story.js): the sea temperature round the Gulf of Panama, 5 km, NOAA Coral Reef Watch (CoralTemp, monthly means, since 1985).
Run in the test lane; writes stories/panama/: y<year>.webp the mean of February and March of every year, yn the mean of 1985 to 2024, n<month>, a<month>, b<month>: December to May of a normal year (1985 to 2024), of 2025 and of 2026.
Red: (temperature - 16) / 16 * 250; green: 255 at sea. panama.json: the box, the numbers of the gulf itself (7.9 to 8.9 N, 79.9 to 78.6 W)."""
import json, io, time, urllib.request, pathlib, numpy as np, netCDF4
from PIL import Image
U = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/NOAA_DHW_monthly.nc?sea_surface_temperature%5B({a}):1:({b})%5D%5B({n}):({s})%5D%5B({w}):({e})%5D"; BOX = dict(n=14, s=2, w=-90, e=-74); O = pathlib.Path("panama"); O.mkdir(exist_ok=True)
M = {}
for a, b in (("1985-01-16", "1993-06-16"), ("1993-07-16", "2001-12-16"), ("2002-01-16", "2010-06-16"), ("2010-07-16", "2018-12-16"), ("2019-01-16", "2026-05-16")):      # five large questions with a pause, not one a year: the server doesn't like many
    raw = urllib.request.urlopen(urllib.request.Request(U.format(a=a, b=b, **BOX), headers={"User-Agent": "ASIF Charts (asif-charts.github.io)"}), timeout=400).read()       # a refusal ends the script: don't go on asking
    d = netCDF4.Dataset("m", memory=raw); t = netCDF4.num2date(d["time"][:], d["time"].units); v = np.ma.filled(d["sea_surface_temperature"][:].astype(np.float32), np.nan); la, lo = d["latitude"][:].astype(float), d["longitude"][:].astype(float)
    if la[0] < la[-1]: v = v[:, ::-1]; la = la[::-1]
    for q, m in zip(t, v): M[(q.year, q.month)] = m
    print(a, len(t), v.shape, len(raw) // 1000000, "MB", flush=True); time.sleep(20)
sea = np.isfinite(np.mean([M[(y, 2)] for y in range(1986, 2027)], 0))
def fill(m):                                                            # the coast gets the temperature of the sea beside it, so that the edge stays clean
    m = np.where(sea, m, np.nan); w = m.copy()
    for _ in range(6):
        p = np.pad(w, 1, constant_values=np.nan); s = np.stack([p[1 + j:p.shape[0] - 1 + j, 1 + i:p.shape[1] - 1 + i] for j in (-1, 0, 1) for i in (-1, 0, 1)]); k = np.isfinite(s); c = np.where(k.any(0), np.where(k, s, 0).sum(0) / np.maximum(k.sum(0), 1), np.nan); w = np.where(np.isfinite(w), w, c)
    return np.nan_to_num(w, nan=16)
def save(n, m): Image.fromarray(np.stack([np.clip(np.round((fill(m) - 16) / 16 * 250), 0, 255), sea * 255, 0 * sea], -1).astype(np.uint8)).save(O / f"{n}.webp", lossless=True, method=6)
gulf = (la > 7.85)[:, None] & (la < 8.95)[:, None] & (lo > -79.95)[None] & (lo < -78.58)[None] & sea; num = lambda m: round(float(np.nanmean(m[gulf])), 2)
years = []
for y in range(1985, 2027): m = (M[(y, 2)] + M[(y, 3)]) / 2; save(f"y{y}", m); years.append([y, num(m)])
m = np.mean([(M[(y, 2)] + M[(y, 3)]) / 2 for y in range(1985, 2025)], 0); save("yn", m); normal = num(m)
mon = {}                                                                 # January 2003 is missing at NOAA
for k, name in ((None, "n"), (2025, "a"), (2026, "b")):
    row = []
    for q in (12, 1, 2, 3, 4, 5):
        m = np.mean([M[(y - (q == 12), q)] for y in range(1986, 2025) if (y - (q == 12), q) in M], 0) if k is None else M[(k - (q == 12), q)]; save(f"{name}{q:02d}", m); row.append([q, num(m)])
    mon[name] = row
h = abs(la[0] - la[1]) / 2; w = abs(lo[1] - lo[0]) / 2
(O / "panama.json").write_text(json.dumps({"box": [round(float(lo[0] - w), 4), round(float(la[0] + h), 4), round(float(lo[-1] + w), 4), round(float(la[-1] - h), 4)], "years": years, "normal": normal, "months": mon, "cells": int(gulf.sum())})); print((O / "panama.json").read_text()); print(sum(f.stat().st_size for f in O.iterdir()) / 1e6, "MB")
