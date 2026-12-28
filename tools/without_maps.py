"""The maps for the story "The world without us" (test/story.js): the same Earth calculated twice by the same climate models, once with everything (historical, then ssp245) and once with only the sun and the volcanoes (hist-nat, DAMIP). This is how the IPCC shows whose warming it is (AR6, figure SPM.1).
CMIP6, monthly air temperature at two metres, from the public copy at Google Cloud (Pangeo). Up to three runs of every model that has the same run in all three experiments; the mean of the models, every model counts once.
Run in the test lane (pip install gcsfs zarr xarray cftime); writes without/: w<year>.webp, 2 degrees: the mean of ten years (the year is the sixth) minus 1850-1900 of the same runs; red with people, green without: (degrees + 5) / 10 * 250. without.json: per map the whole Earth with and without, and the numbers per model"""
import json, pathlib, sys, numpy as np, pandas as pd, xarray as xr
from PIL import Image
O = pathlib.Path("without"); O.mkdir(exist_ok=True)
C = pd.read_csv("https://storage.googleapis.com/cmip6/pangeo-cmip6.csv", usecols=["source_id", "experiment_id", "member_id", "table_id", "variable_id", "grid_label", "zstore", "version"])
C = C[(C.table_id == "Amon") & (C.variable_id == "tas") & C.experiment_id.isin(["historical", "hist-nat", "ssp245"])].sort_values("version").drop_duplicates(["source_id", "experiment_id", "member_id"], keep="last")
la, lo = np.arange(89, -90, -2.), np.arange(-179, 180, 2.); W = np.cos(np.deg2rad(la))
def years(z):
    x = xr.open_zarr(z, consolidated=True, storage_options={"token": "anon"}, decode_times=xr.coders.CFDatetimeCoder(use_cftime=True)); t = x.tas; ren = {a: b for a, b in (("latitude", "lat"), ("longitude", "lon")) if a in t.dims}; t = t.rename(ren).sortby("time"); t = t.isel(time=~t.get_index("time").duplicated()).sel(time=slice("1850", "2020"))
    y = t.time.dt.year; n = t.time.dt.days_in_month; a = (t * n).groupby(y).sum("time") / n.groupby(y).sum("time"); c = n.groupby(y).count("time").values; a = a.isel(year=c == 12).load().sortby("year")
    a = a.assign_coords(lon=((a.lon + 180) % 360) - 180).sortby("lon").sortby("lat"); a = xr.concat([a.isel(lon=[-1]).assign_coords(lon=a.lon[[-1]] - 360), a, a.isel(lon=[0]).assign_coords(lon=a.lon[[0]] + 360)], "lon")
    return a.interp(lat=la, lon=lo, kwargs={"fill_value": None}).transpose("year", "lat", "lon").astype("float32")
G, M = {}, {}
for m, q in C.groupby("source_id"):
    P = q.pivot(index="member_id", columns="experiment_id", values="zstore")
    if len(P.columns) < 3: continue
    P = P.dropna()
    if not len(P): print(m, "no run in all three"); continue
    P = P.loc[sorted(P.index, key=lambda s: int(s[1:s.index("i")]))[:3]]; A = []
    for k, r in P.iterrows():
        try:
            h, s, n = years(r["historical"]), years(r["ssp245"]), years(r["hist-nat"]); h = h.sel(year=slice(None, 2014)); w = xr.concat([h, s.sel(year=slice(2015, 2020))], "year"); Y = [y for y in w.year.values if y in set(n.year.values)]; w, n = w.sel(year=Y), n.sel(year=Y); w = w - w.sel(year=slice(1850, 1900)).mean("year"); n = n - n.sel(year=slice(1850, 1900)).mean("year"); A.append((w, n))
        except Exception as e: print(m, k, type(e).__name__, str(e)[:120])
    if not A: continue
    w = xr.concat([a[0] for a in A], "r").mean("r"); n = xr.concat([a[1] for a in A], "r").mean("r"); g = lambda a: (a * W[None, :, None]).sum(("lat", "lon")) / (W.sum() * len(lo)); gw, gn = g(w).to_series(), g(n).to_series(); G[m] = (gw, gn); M[m] = (w, n)
    print(f"{m:18s} runs {len(A)} {list(P.index)} {w.year.values[0]}-{w.year.values[-1]} 2010-19: with {gw.loc[2010:2019].mean():+.2f} without {gn.loc[2010:2019].mean():+.2f}", flush=True)
Y0 = range(1850, 2020); wide = lambda i: xr.concat([M[m][i].reindex(year=list(Y0)) for m in M], "m").mean("m", skipna=True); w, n = wide(0), wide(1); out = []
for y in range(1855, 2016, 4):
    a, b = [np.nan_to_num(v.sel(year=slice(y - 5, y + 4)).mean("year").values) for v in (w, n)]; e = lambda v: np.clip(np.round((v + 5) / 10 * 250), 0, 250).astype(np.uint8); Image.fromarray(np.dstack([e(a), e(b), e(a) * 0])).save(O / f"w{y}.webp", lossless=True, method=6)
    out.append([y, f"{y - 5} to {y + 4}", "w" + str(y), round(float((a * W[:, None]).sum() / (W.sum() * len(lo))), 2), round(float((b * W[:, None]).sum() / (W.sum() * len(lo))), 2)])
yr = lambda i: pd.concat([G[m][i] for m in G], axis=1).loc[1850:2019]
seen = pd.read_csv("https://raw.githubusercontent.com/ClimateIndicator/data/main/data/base/global_mean_temperatures/annual_averages.csv")      # measured, with the Indicators of Global Climate Change, CC BY 4.0
(O / "without.json").write_text(json.dumps({"box": [-180, 90, 180, -90], "models": list(G), "seen": [[int(y), round(float(v), 2)] for y, v in zip(seen.timebound_lower, seen.GMST)], "maps": out, "year": [[int(y)] + [round(float(v), 2) for v in (a.mean(), a.quantile(.05), a.quantile(.95), b.mean(), b.quantile(.05), b.quantile(.95))] for (y, a), (_, b) in zip(yr(0).iterrows(), yr(1).iterrows())]}, separators=(",", ":"))); print(out[-1], len(G), "models")
