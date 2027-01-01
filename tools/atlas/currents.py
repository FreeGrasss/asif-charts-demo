import time, json, numpy as np, pandas as pd, xarray as xr
from PIL import Image
B = "https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/"
S, KM = 1600, 5.0; R = 6371.0
def opend(k, y):
    for i in range(5):
        try: return xr.open_dataset(f"{B}{k}/{y}", decode_times=False)
        except Exception as e: print("open", k, y, str(e)[:90], flush=True); time.sleep(20)
t0 = time.time(); ds = {}; DEPTH = [15, 80, 300, 1000]
days = [pd.Timestamp(2026, m, d) for d in (15, 3) for m in (6, 12, 3, 9, 1, 7, 4, 10, 2, 8, 5, 11) if pd.Timestamp(2026, m, d) < pd.Timestamp(2026, 12, 22)]      # a day of every month first, spread over the year
j, i = np.mgrid[0:S, 0:S]; X, Y = (i + .5 - S / 2) * KM, (S / 2 - j - .5) * KM; r = np.hypot(X, Y); LAT = 90 - 2 * np.degrees(np.arctan(r / (2 * R))) ; LON = np.degrees(np.arctan2(X, -Y)) - 45            # 45 W down
total = {d: [np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S)), np.zeros((S, S))] for d in DEPTH}; done = 0; out = "currents"; import os; os.makedirs(out, exist_ok=True)
def save():
    for d, (u, v, s, n) in total.items():
        ok = n > done * .6; k = np.maximum(n, 1); e = lambda a, m: np.where(ok, np.clip(np.round(128 + 127 * np.sign(a) * np.sqrt(np.abs(a) / m)), 1, 255), 0).astype(np.uint8)
        Image.fromarray(np.dstack([e(u / k, 1.), e(v / k, 1.), np.where(ok, np.clip(np.sqrt(s / k) * 255, 0, 255), 0).astype(np.uint8)])).save(f"{out}/mean_{d}.png")
    json.dump({"days": done, "size": S, "km": KM}, open(f"{out}/mean.json", "w"))
for day in days:
    if time.time() - t0 > 7200 or (done >= 12 and time.time() - t0 > 4000): break
    try:
        got = {}
        for q in "uv":
            key = (q, day.year)
            if key not in ds: ds[key] = opend(q + "3z", day.year)
            a = ds[key]; name = "water_" + q; hours = a["time"].values; units = a["time"].attrs.get("units", ""); base = pd.Timestamp(units.split("since")[1].strip()[:10]) if "since" in units else pd.Timestamp("2000-01-01")
            n = int(np.argmin(np.abs(hours - ((day + pd.Timedelta(hours=12)) - base).total_seconds() / 3600))); lat = a.lat.values; i0 = int(np.searchsorted(lat, 46)); dep = [int(np.argmin(np.abs(a.depth.values - d))) for d in DEPTH]
            for d, z in zip(DEPTH, dep):
                for tr in range(4):
                    try: got[q, d] = a[name].isel(time=n, depth=z, lat=slice(i0, None, 2), lon=slice(None, None, 4)).values.astype(np.float32); break
                    except Exception as e: print("read", q, d, str(e)[:80], flush=True); time.sleep(15)
        la, lo = lat[i0::2], a.lon.values[::4]; fy = (LAT - la[0]) / (la[1] - la[0]); fx = ((LON - lo[0]) % 360) / (lo[1] - lo[0]); iy, ix = np.clip(np.round(fy).astype(int), 0, len(la) - 1), np.round(fx).astype(int) % len(lo); inside = LAT > la[0]
        a_ = np.radians(LON + 45); 
        for d in DEPTH:
            e, no = got["u", d][iy, ix], got["v", d][iy, ix]; ok = inside & np.isfinite(e) & np.isfinite(no) & (np.abs(e) < 5); e, no = np.where(ok, e, 0), np.where(ok, no, 0)
            u = e * np.cos(a_) - no * np.sin(a_); v = e * np.sin(a_) + no * np.cos(a_)                          # to the right and up on the map
            T = total[d]; T[0] += u; T[1] += v; T[2] += np.hypot(u, v); T[3] += ok
        done += 1; print(day.date(), done, round(time.time() - t0), "s", flush=True)
        if done % 4 == 0: save()
    except Exception as e: print(day.date(), "failed", repr(e)[:200], flush=True)
save(); print("days", done)
