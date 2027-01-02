"""The maps for the story about the corals (test/story.js): the heat stress of the sea, the highest of every year since 1986.
NOAA Coral Reef Watch, version 3.1, 5 km, public domain: Degree Heating Weeks (weeks above the warmest normal month, times the degrees; from 4 corals bleach, from 8 many die). The newest map is the one of the last day.
Run in the test lane, every January. Writes coral/: c<year>.webp and cnow.webp, a quarter of a degree (red: DHW * 10, 0 to 25; blue: 255 on land and where there is nothing) and coral.json: per year the share of NOAA's reef regions with 4 and with 8 or more (our own count: 90 percent of a region, as NOAA does for a region)"""
import re, json, pathlib, datetime, requests, numpy as np, xarray as xr
from PIL import Image, ImageDraw
O = pathlib.Path("coral"); O.mkdir(exist_ok=True); S = requests.Session(); B = "https://www.star.nesdis.noaa.gov/pub/sod/mecb/crw/data/5km/v3.1_op/nc/v1.0/"
def grid(u):
    r = S.get(u, timeout=300); r.raise_for_status(); pathlib.Path("t.nc").write_bytes(r.content)
    with xr.open_dataset("t.nc") as d: k = next(v for v in d.data_vars if "degree_heating" in v or "dhw" in v.lower() and "mask" not in v); a = d[k].squeeze().astype("f4"); la = d.lat.values; v = a.values
    return v if la[0] > la[-1] else v[::-1]
R = None
for u in ("https://coralreefwatch.noaa.gov/product/vs/vs_polygons.json", "https://coralreefwatch.noaa.gov/product/vs_single_exp/vs_polygons.json"):
    try: R = S.get(u, timeout=60).json()["features"]; break
    except Exception as e: print(u, repr(e)[:80])
def rings(g):
    if g.get("type") == "GeometryCollection": return [r for h in g["geometries"] for r in rings(h)]
    def go(c): return [c] if len(c) > 2 and isinstance(c[0][0], (int, float)) else [r for q in c if isinstance(q, list) and q and isinstance(q[0], list) for r in go(q)]
    return go(g.get("coordinates") or [])
P = []
print([f["geometry"]["type"] for f in (R or [])[:3]], (R or [{}])[0].get("properties"))
for f in R or []:
    g = f["geometry"]; 
    if not g: continue
    im = Image.new("1", (7200, 3600)); D = ImageDraw.Draw(im)
    for q in rings(g): D.polygon([((x + 180) * 20, (90 - y) * 20) for x, y, *_ in q], fill=1)
    j, i = np.nonzero(np.array(im)); 
    if len(j): P.append((f["properties"].get("name") or f["properties"].get("NAME") or "?", j, i))
print(len(P), "regions"); out = []
def save(v, key, name, y):
    b = v.reshape(720, 5, 1440, 5).transpose(0, 2, 1, 3).reshape(720, 1440, 25); no = np.isnan(b).mean(2) > .6; m = np.nan_to_num(np.nanmean(b, 2)); m = np.round(m * 2) / 2
    la = 90 - (np.arange(720) + .5) / 4; no = np.maximum(no * 255., (np.clip((abs(la) - 33) / 5, 0, 1) * 255)[:, None]); m = np.where(no == 255, 0, m)      # reefs live in the warm belt; further away the numbers mean nothing for them
    Image.fromarray(np.dstack([np.clip(m * 10, 0, 250).astype(np.uint8), no.astype(np.uint8) * 0, no.astype(np.uint8)])).save(O / f"{key}.webp", lossless=True, method=6)
    q = [np.nanpercentile(v[j, i], 90) if (~np.isnan(v[j, i])).any() else np.nan for _, j, i in P]; q = np.array(q); q = q[~np.isnan(q)]; r = [y, name, key, round(100 * float((q >= 4).mean()), 1), round(100 * float((q >= 8).mean()), 1)] if len(q) else [y, name, key, None, None]; print(r, flush=True); return r, q
for y in range(1986, datetime.date.today().year):
    try: out.append(save(grid(f"{B}annual/ct5km_dhw-max_v3.1_{y}.nc"), f"c{y}", f"The highest of {y}", y)[0])
    except Exception as e: print(y, repr(e)[:120])
now = None; t = datetime.date.today()
for k in range(1, 9):
    d = t - datetime.timedelta(k)
    try: now, q = save(grid(f"{B}daily/dhw/{d.year}/ct5km_dhw_v3.1_{d:%Y%m%d}.nc"), "cnow", f"{d.day} {d:%B} {d.year}", d.year); break
    except Exception as e: print(d, repr(e)[:90])
(O / "coral.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "years": out, "now": now, "regions": len(P), "at": [[n, round(float(i.mean()) / 20 - 180, 1), round(90 - float(j.mean()) / 20, 1)] for n, j, i in P]}, separators=(",", ":")))
