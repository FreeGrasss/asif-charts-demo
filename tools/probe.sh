#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
python3 - <<'P'
import datetime as dt, xarray as xr, time
now=dt.datetime.utcnow()
for back in range(0,3):
    d=now-dt.timedelta(days=back)
    for run in ("18","12","06","00"):
        u=f"https://nomads.ncep.noaa.gov/dods/gfs_0p25/gfs{d:%Y%m%d}/gfs_0p25_{run}z"
        try:
            t0=time.time(); ds=xr.open_dataset(u)
            print("OK",u,dict(ds.sizes),str(ds.time.values[0])[:13],[v for v in ("prmslmsl","tmp2m","ugrd10m","vgrd10m","hgtprs","tmpprs","apcpsfc","tcdcclm") if v in ds], round(time.time()-t0,1),"s")
            a=ds["prmslmsl"].isel(time=0).sel(lat=slice(50,90)).isel(lat=slice(None,None,4),lon=slice(None,None,4)).load(); print(a.shape, float(a.min()), float(a.max()), round(time.time()-t0,1),"s")
            raise SystemExit
        except SystemExit: raise
        except Exception as e: print("no",u[-28:],str(e)[:90])
P
