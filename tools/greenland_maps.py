"""The maps for the story of Greenland (test/story.js): how much ice every place lost or gained since April 2002, weighed by the satellites GRACE and GRACE-FO (NASA JPL mascons RL06.3 with the coast filter, a map a month).
Run in the test lane of asif-charts-demo (needs the Earthdata login; borrows scripts/glaciers.py); writes stories/greenland/: g<year>.webp, the mean of the months of that year minus April 2002, red: (cm of water + 2700) / 3000 * 250.
greenland.json: the box, and of every year the mass of the Greenland ice sheet in gigatonnes against April 2002 (JPL's own series), with the number of months"""
import sys, json, urllib.request, os, pathlib
sys.path.insert(0, "../scripts")
import glaciers, icesat2, numpy as np, netCDF4
from PIL import Image
icesat2.netrc(); O = pathlib.Path("greenland"); O.mkdir(exist_ok=True)
e = json.load(urllib.request.urlopen(glaciers.CMR.format(name="TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.3_V4"), timeout=60))["feed"]["entry"]; url = [l["href"] for l in e[0]["links"] if l["href"].startswith("https") and l["href"].endswith(".nc")][0]
d = pathlib.Path("/tmp/m.nc"); glaciers.podaac(url, d); x = netCDF4.Dataset(d); la, lo = np.array(x["lat"][:]), np.array(x["lon"][:]); t = netCDF4.num2date(x["time"][:], x["time"].units)
j = np.where((la > 57.5) & (la < 84.5))[0]; i = np.where((lo > 283) & (lo < 352))[0]; v = np.ma.filled(x["lwe_thickness"][:, j[0]:j[-1] + 1, i[0]:i[-1] + 1].astype(np.float32), np.nan)[:, ::-1]; v = v - v[0]
G = glaciers.ice_sheet("Greenland"); print(url.split("/")[-1], v.shape, t[0], t[-1], "series", G.t.iloc[0], G.t.iloc[-1], round(G.mass.iloc[-1]))
years = []
for y in range(2002, t[-1].year + 1):
    k = [n for n, q in enumerate(t) if q.year == y]; g = G[(G.t >= y) & (G.t < y + 1)]
    if not k: continue
    m = np.nanmean(v[k], 0); q = np.clip((m + 2700) / 3000 * 250, 0, 250).astype(np.float32); im = Image.fromarray(q).resize((q.shape[1] * 3, q.shape[0] * 3), Image.BICUBIC); a = np.clip(np.round(np.array(im)), 0, 255).astype(np.uint8); Image.fromarray(np.dstack([a, a * 0 + 255, a * 0])).save(O / f"g{y}.webp", lossless=True, method=6)
    years.append([y, round(float(g.mass.mean())), len(g), round(float(np.nanmin(m)))])
last = G.iloc[-1]; out = {"box": [float(lo[i[0]] - .25) - 360, float(la[j[-1]] + .25), float(lo[i[-1]] + .25) - 360, float(la[j[0]] - .25)], "years": years, "last": [round(float(last.t), 2), round(float(last.mass))], "yearly": round(float(np.polyfit(G.t, G.mass, 1)[0])), "series": [[round(float(a), 2), round(float(b))] for a, b in zip(G.t, G.mass)]}
(O / "greenland.json").write_text(json.dumps(out, separators=(",", ":"))); print(json.dumps({k: q for k, q in out.items() if k != "series"}))
