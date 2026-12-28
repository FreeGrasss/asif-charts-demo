"""The sun, a number a year, for the story "It's the sun" (test/story.js): how much power reaches the Earth on a square metre that faces the sun. NOAA climate data record NNLTSI v3 (since 1610, worked out from sunspots and bright spots) and the measured series in it (satellites, since 1978), the newest months from TSIS-1 (LASP), on the same scale (-241.4 parts per million). Run in the test lane, every spring. Writes sun/sun.json: years [year, power], seen [year, measured]"""
import re, json, pathlib, io, requests, numpy as np, pandas as pd, xarray as xr
O = pathlib.Path("sun"); O.mkdir(exist_ok=True); B = "https://www.ncei.noaa.gov/data/total-solar-irradiance/access/"; ls = lambda d: re.findall(r'href="([^"?/]+\.(?:nc|txt))"', requests.get(B + d, timeout=60).text)
f = sorted(q for q in ls("yearly/"))[-1]; pathlib.Path("t.nc").write_bytes(requests.get(B + "yearly/" + f, timeout=120).content); d = xr.open_dataset("t.nc"); Y = [[int(str(t)[:4]), round(float(v), 3)] for t, v in zip(d.time.values, d.TSI.values)]
t = requests.get(B + "ancillary-data/" + sorted(q for q in ls("ancillary-data/") if "observed" in q)[-1], timeout=120).text; R = [l.split() for l in t.splitlines() if l[:1] != ";" and l.strip()]; print(R[0], R[-1])
S = {}
for r in R:
    y = int(r[0][:4]) if len(r[0]) >= 8 or "-" in r[0] else int(float(r[0])); v = next((float(q) for q in r[1:] if 1350 < float(q) < 1370), None)
    if v: S.setdefault(y, []).append(v)
q = [l.split() for l in requests.get("https://lasp.colorado.edu/data/tsis/tsi_data/tsis_tsi_L3_c24h_latest.txt", timeout=120).text.splitlines() if l[:1] != ";" and l.strip()]; T = {}
for r in q:
    v = float(r[4]); 
    if v > 1300: T.setdefault(int(r[0][:4]), []).append(v * (1 - 241.4343e-6))
print({y: (len(v), round(np.mean(v), 3)) for y, v in T.items()}); print({y: (len(v), round(np.mean(v), 3)) for y, v in S.items()})
m = [[y, round(float(np.mean(v)), 3)] for y, v in sorted(S.items()) if len(v) > 180 and y < 2025] + [[y, round(float(np.mean(v)), 3)] for y, v in sorted(T.items()) if y >= 2025 and len(v) > 180]
(O / "sun.json").write_text(json.dumps({"years": Y, "seen": m}, separators=(",", ":"))); print(m); print([v for v in Y if v[0] in (1700, 1880, 1900, 1950, 1957, 1980, 2009, 2025)])
