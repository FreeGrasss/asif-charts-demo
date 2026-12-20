#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
pip -q install xarray netCDF4 pandas >/dev/null 2>&1
echo "=== GSMB"; for f in GSMB.txt GSMB_MELTA.txt; do curl -sL -A "$UA" https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/$f -o /tmp/$f; echo "--- $f $(wc -l < /tmp/$f) lines"; head -5 /tmp/$f | cut -c1-200; tail -2 /tmp/$f | cut -c1-200; done
curl -sL -A "$UA" https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/ | grep -oE 'href="[^"]+"' | head -30
echo "=== CS2SMOS tree"; curl -sL -A "$UA" https://data.meereisportal.de/data/cs2smos/ | grep -oE 'href="[^"?/][^"]*"'
for p in v206 version206 v2.06; do curl -sL -A "$UA" https://data.meereisportal.de/data/cs2smos/$p/ | grep -oE 'href="[^"?/][^"]*"' | head -8; done
echo "=== HYCOM"
python3 - <<'P'
import xarray as xr, time
t=time.time()
try:
    ds=xr.open_dataset("https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice", decode_times=False)
    print(ds); 
    for v in ["sih","sic","siu"]:
        if v in ds: print(v, ds[v].attrs)
    print("time units", ds["time"].attrs.get("units"), "last", float(ds["time"][-1]))
    print("lat", float(ds.lat[0]), float(ds.lat[-1]), ds.lat.size, "lon", float(ds.lon[0]), float(ds.lon[-1]), ds.lon.size)
except Exception as e: print("HYCOM failed", e)
print("secs", time.time()-t)
P
