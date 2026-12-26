"""Brings the borders of the Arctic seas, as five institutes draw them, onto one grid: NSIDC's 25 km polar grid (304 x 448). Run by hand, once.
Needs the Earthdata secrets for NSIDC-0780. Writes masks_raw.npz (a number per cell, the numbers of each institute) and masks_names.json."""
import http.cookiejar, io, json, os, re, sys, urllib.request
import numpy as np, xarray as xr, pandas as pd
N = "https://noaadata.apps.nsidc.org/NOAA/"
pm = urllib.request.HTTPPasswordMgrWithDefaultRealm(); pm.add_password(None, "https://urs.earthdata.nasa.gov", os.environ.get("EARTHDATA_USERNAME", ""), os.environ.get("EARTHDATA_PASSWORD", ""))
op = urllib.request.build_opener(urllib.request.HTTPBasicAuthHandler(pm), urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); op.addheaders = [("User-Agent", "ASIF Charts (forum.arctic-sea-ice.net companion site)")]
def get(u): return op.open(u, timeout=300).read()
def save(u, f): open(f, "wb").write(get(u)); return f
out, names = {}, {}
x = np.arange(304) * 25000. - 3850000 + 12500; y = 5850000 - np.arange(448) * 25000. - 12500; X, Y = np.meshgrid(x, y)
# NSIDC 2007
out["nsidc2007"] = np.frombuffer(get(N + "G02135/seaice_analysis/Arctic_region_mask_Meier_AnnGlaciol2007.msk"), np.uint8)[-448 * 304:].reshape(448, 304)
# the ice record: its own land mask and the size of every cell
d = xr.open_dataset(save(N + "G02202_V6/ancillary/G02202-ancillary-psn25-v06r00.nc", "anc.nc")); print(d); 
for v in d.data_vars:
    if d[v].ndim == 2: out["anc_" + v] = d[v].values
    print(v, d[v].dims, {k: str(q)[:300] for k, q in d[v].attrs.items()})
# NSIDC 2023
B = "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0780_seaice_masks_v1/"
def page(u):
    t = get(u).decode("utf8", "replace"); print(u, len(t), re.sub(r"\s+", " ", re.sub("<[^>]*>", " ", t))[:500]); return t
def walk(u, deep=0):
    for h in re.findall(r'href="([^"?]+)"', page(u)):
        if h.startswith(u): h = h[len(u):]
        elif h.startswith(u[u.index("/pub"):]): h = h[len(u) - u.index("/pub"):]
        if h.startswith(("/", "http", "..", "javascript", "#")) or not h: continue
        print("  " * deep + h)
        if h.endswith("/") and deep < 3: yield from walk(u + h, deep + 1)
        else: yield u + h
files = list(walk(B)); f = [q for q in files if re.search(r"N.*25km.*\.nc$|psn25.*\.nc$|PS-N25.*\.nc$", q, re.I)]; print(f)
for q in f:
    if "ease" in q.lower(): continue
    d = xr.open_dataset(save(q, "m.nc")); print(q, d)
    for v in d.data_vars:
        print(v, d[v].shape, {k: str(s)[:900] for k, s in d[v].attrs.items()})
        if d[v].ndim == 2: out["n2023_" + v] = d[v].values
for q in files:
    if q.endswith(".csv") and "NH" in q.upper(): print(q, get(q).decode("utf8", "replace")[:1500])
np.savez_compressed("masks_raw.npz", **out)
# MASIE: 4 km cells counted into the 25 km cells, the most frequent number wins
m = xr.open_dataset(save(N + "G02186/ancillary/masiemask_ims4km.nc", "masie.nc")); g = xr.open_dataset(save(N + "G02186/ancillary/masie_lat_lon_4km.nc", "ll.nc")); print(m, g)
for v in m.data_vars: print(v, m[v].shape, {k: str(s)[:900] for k, s in m[v].attrs.items()})
v = "regions"; k = m[v].values.squeeze()[::-1];          # upside down against the latitudes: the Beaufort Sea (1) has to lie near 142 W
la = next(g[q].values.squeeze() for q in g.variables if "lat" in q.lower()); lo = next(g[q].values.squeeze() for q in g.variables if "lon" in q.lower())
print(k.shape, la.shape, np.unique(k)[:40])
def ps(lo, la):
    a, e = 6378273., .081816153; t = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - e * np.sin(p)) / (1 + e * np.sin(p))) ** (e / 2); s = np.radians(70); mc = np.cos(s) / np.sqrt(1 - e * e * np.sin(s) ** 2); r = a * mc * t(np.radians(la)) / t(s); h = np.radians(lo + 45); return r * np.sin(h), -r * np.cos(h)
ok = np.isfinite(la) & np.isfinite(lo) & (la > 30); px, py = ps(lo[ok].astype(float), la[ok].astype(float)); kk = k[ok].astype(int); i = np.floor((5850000 - py) / 25000).astype(int); j = np.floor((px + 3850000) / 25000).astype(int); q = (i >= 0) & (i < 448) & (j >= 0) & (j < 304)
best = np.zeros((448, 304), int); num = np.zeros((448, 304), np.uint8)
for r in np.unique(kk):
    c = np.zeros((448, 304), int); s = q & (kk == r); np.add.at(c, (i[s], j[s]), 1); w = c > best; best[w] = c[w]; num[w] = r
out["masie"] = num
np.savez_compressed("masks_raw.npz", **out)
# IHO limits of oceans and seas, from Marine Regions (CC BY 4.0)
try:
    j = json.loads(get("https://geo.vliz.be/geoserver/MarineRegions/wfs?service=WFS&version=1.0.0&request=GetFeature&typeName=MarineRegions:iho&outputFormat=application/json&CQL_FILTER=" + urllib.request.quote("max_y>50")))
except Exception as e:
    print("cql", e); j = json.loads(get("https://geo.vliz.be/geoserver/MarineRegions/wfs?service=WFS&version=1.0.0&request=GetFeature&typeName=MarineRegions:iho&outputFormat=application/json"))
print([(f["properties"].get("name"), f["properties"].get("id")) for f in j["features"]]); print(j["features"][0]["properties"])
from PIL import Image, ImageDraw
num = np.zeros((448, 304), np.uint8); names["iho"] = {}; Q = 4                    # drawn four times finer than the grid, and read in the middle of a cell
for n, f in enumerate(j["features"], 1):
    c = f["geometry"]["coordinates"]; c = [c] if f["geometry"]["type"] == "Polygon" else c; names["iho"][n] = f["properties"]["name"]; im = Image.new("1", (304 * Q, 448 * Q), 0); D = ImageDraw.Draw(im)
    for poly in c:
        for z, ring in enumerate(poly):
            r = np.array(ring, float)
            if r[:, 1].max() < 35 or (len(poly) > 1 and z and np.ptp(r[:, 1]) < .1): continue
            s = np.maximum(np.abs(np.diff(r, axis=0)).max(1) // .25 + 1, 1).astype(int); r = np.concatenate([a + (b - a) * np.linspace(0, 1, k, endpoint=False)[:, None] for a, b, k in zip(r[:-1], r[1:], s)]) if len(r) < 20000 or s.max() > 1 else r
            r[:, 1] = np.clip(r[:, 1], 20, 89.999); a, b = ps(r[:, 0], r[:, 1]); D.polygon(list(zip((a + 3850000) / 25000 * Q, (5850000 - b) / 25000 * Q)), fill=0 if z else 1)
    num[np.array(im)[Q // 2::Q, Q // 2::Q]] = n
out["iho"] = num; np.savez_compressed("masks_raw.npz", **out); json.dump(names, open("masks_names.json", "w")); print({k: v.shape for k, v in out.items()})
