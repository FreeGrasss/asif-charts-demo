"""The maps for the story "The hole that is closing" (test/story.js): the ozone over the south, every spring since 1979.
NASA's own daily maps (TOMS on Nimbus-7, Meteor-3 and Earth Probe, OMI on Aura since 2005; text files of Ozone Watch), every third day from 7 September to 13 October, the weeks in which NASA measures the hole. 1995 is missing: no satellite. Where the sun had not come up yet there is no measurement.
Run in the test lane, every November. Writes ozone/: o<year>.webp, one degree, the whole Earth (red: Dobson units / 2, blue: 255 where nothing is measured or shown) and ozone.json: per year our own mean area below 220 units and lowest value, beside NASA's table"""
import re, json, pathlib, datetime, requests, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
O = pathlib.Path("ozone"); O.mkdir(exist_ok=True); S = requests.Session(); B = "https://ozonewatch.gsfc.nasa.gov/data/"; import sys; Y1 = int(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today().year
la = np.arange(-89.5, 90, 1); area = 6371.0 ** 2 * np.deg2rad(1) * (np.sin(np.deg2rad(la + .5)) - np.sin(np.deg2rad(la - .5))) / 1e6
def ls(d):
    r = S.get(B + d, timeout=60); return re.findall(r'href="([^"?/]+\.txt)"', r.text) if r.ok else []
def read(t):
    L = t.splitlines(); nx = int(re.search(r"(\d+)\s+bins", L[1]).group(1)); ny = int(re.search(r"(\d+)\s+bins", L[2]).group(1)); rows, cur = [], ""
    for l in L[3:]:
        a, _, b = l.partition("lat"); a = a.rstrip("\r\n"); cur += (a[1:] if a[:1] == " " else a) if not _ else a.rstrip()[1:] if len(a.rstrip()) else ""
        if _: rows.append(cur); cur = ""
    g = np.array([[float(r[i:i + 3].strip() or 0) for i in range(0, 3 * nx, 3)] for r in rows]); assert g.shape == (ny, nx), g.shape
    if nx != 360: x = (np.arange(360) + .5) * nx / 360; g = g[:, np.minimum(x.astype(int), nx - 1)]
    return g
def one(u):
    try: return read(S.get(u, timeout=60).text)
    except Exception as e: print("  ", u[-60:], repr(e)[:100]); return None
nasa = {int(l[:4]): [float(q) for q in l.split()[1:3]] for l in S.get("https://ozonewatch.gsfc.nasa.gov/meteorology/annual_data.txt", timeout=60).text.splitlines() if re.match(r"^\d{4} ", l)}; out = []
for y in range(1979, Y1 + 1):
    d = next((k for k in (["nimbus7"] if y < 1993 else ["nimbus7", "meteor3"] if y == 1993 else ["meteor3"] if y == 1994 else ["eptoms"] if y < 2005 else ["omi", "omps"]) if ls(f"{k}/Y{y}/")), None)
    pick = []
    if d:
        F = {}
        for f in ls(f"{d}/Y{y}/"):
            m = re.search(r"_(\d{4})m(\d\d)(\d\d)_", f) or re.search(r"_(\d{4})(\d\d)(\d\d)\.txt", f)
            if m: F[datetime.date(int(m[1]), int(m[2]), int(m[3]))] = f
        D = sorted(k for k in F if datetime.date(y, 9, 7) <= k <= datetime.date(y, 10, 13)); pick = D[::3]
    if len(pick) < 5: print(y, d, "too few days", len(pick)); continue
    with ThreadPoolExecutor(3) as ex: G = [g for g in ex.map(one, [f"{B}{d}/Y{y}/{F[k]}" for k in pick]) if g is not None]
    G = np.stack(G); G[G <= 0] = np.nan; a = [float(((g < 220) & (la[:, None] < -40)).sum(1) @ area) for g in G]; low = [float(np.nanmin(g[:50])) for g in G]; n = (~np.isnan(G)).sum(0); m = np.nanmean(G, 0); m[n < len(G) / 3] = np.nan
    v = m[::-1]; no = np.isnan(v); fade = np.clip((la[::-1] + 40) / 12, 0, 1)[:, None] * 255; Image.fromarray(np.dstack([np.clip(np.nan_to_num(v) / 2, 0, 250).round().astype(np.uint8), no * np.uint8(0), np.maximum(no * 255., np.broadcast_to(fade, v.shape)).astype(np.uint8)])).save(O / f"o{y}.webp", lossless=True, method=6)
    out.append([y, f"September and October {y}", f"o{y}", nasa.get(y, [None])[0], round(np.mean(a), 1), round(np.nanmin(m[:50]))]); print(y, d, len(G), "days; area ours", round(np.mean(a), 1), "NASA", nasa.get(y), "lowest", round(min(low)), flush=True)
(O / "ozone.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "years": out}, separators=(",", ":")))
