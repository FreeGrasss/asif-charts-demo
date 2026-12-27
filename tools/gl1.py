import sys, json, subprocess, urllib.request, os, datetime
sys.path.insert(0, "../scripts")
import glaciers, numpy as np, netCDF4
from pathlib import Path
for n in ("TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.3_V4", "TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.1_V3"):
    j = json.load(urllib.request.urlopen(glaciers.CMR.format(name=n), timeout=60)); e = j["feed"]["entry"]; print(n, len(e))
    if e: break
L = [l["href"] for l in e[0]["links"] if l["href"].startswith("https") and l["href"].endswith(".nc")]; print(e[0]["title"], e[0].get("granule_size"), L[:3])
d = Path("/tmp/m.nc"); glaciers.podaac(L[0], d); print(d.stat().st_size / 1e6, "MB")
x = netCDF4.Dataset(d); print(list(x.variables)); print({k: getattr(x, k) for k in x.ncattrs() if k in ("time_mean_removed", "months_missing", "title", "CRI_filter", "gain_factors")})
la, lo = np.array(x["lat"][:]), np.array(x["lon"][:]); t = netCDF4.num2date(x["time"][:], x["time"].units); j = np.where((la > 58) & (la < 85))[0]; i = np.where((lo > 280) & (lo < 355))[0]
v = np.ma.filled(x["lwe_thickness"][:, j[0]:j[-1] + 1, i[0]:i[-1] + 1].astype(np.float32), np.nan); ld = np.array(x["land_mask"][j[0]:j[-1] + 1, i[0]:i[-1] + 1])
np.savez_compressed("g.npz", v=v, la=la[j], lo=lo[i], land=ld, t=np.array([q.strftime("%Y-%m-%d") for q in t])); os.replace("g.npz", "greenland_grid.json"); print(v.shape, t[0], t[-1])
