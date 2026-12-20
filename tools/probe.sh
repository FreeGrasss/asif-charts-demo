#!/bin/bash
pip -q install xarray netCDF4 pandas >/dev/null 2>&1
echo "=== AWI FTP"
for p in sea_ice/product/cryosat2_smos/ sea_ice/product/cryosat2_smos/v206/ sea_ice/product/cryosat2_smos/v206/nh/ sea_ice/product/cryosat2_smos/v206/nh/LATEST/ sea_ice/product/cryosat2/ ; do echo "-- $p"; curl -s --max-time 60 --list-only "ftp://ftp.awi.de/$p" | tail -12 | tr '\n' ' '; echo; done
D=$(curl -s --max-time 60 --list-only ftp://ftp.awi.de/sea_ice/product/cryosat2_smos/v206/nh/ | grep -E '^20' | tail -1)
echo "latest dir $D"; curl -s --max-time 60 --list-only "ftp://ftp.awi.de/sea_ice/product/cryosat2_smos/v206/nh/$D/" | tail -4
echo "=== HYCOM retry"
python3 - <<'P'
import xarray as xr, numpy as np, pandas as pd, time
for attempt in range(4):
    try:
        t=time.time()
        ds=xr.open_dataset("https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice", decode_times=False)
        tt=ds["time"].values
        print("first", pd.Timestamp("2000-01-01")+pd.Timedelta(hours=float(tt[0])), "last", pd.Timestamp("2000-01-01")+pd.Timedelta(hours=float(tt[-1])), "n", len(tt), "steps h", np.unique(np.diff(tt[-20:])))
        lat=ds.lat.values; i0=int(np.searchsorted(lat,40)); S=3
        la=lat[i0::S]; lo=ds.lon.values[::S]
        sl=dict(time=len(tt)-9, lat=slice(i0,None,S), lon=slice(None,None,S))
        h=np.nan_to_num(ds["sih"].isel(**sl).values); c=np.nan_to_num(ds["sic"].isel(**sl).values)
        R=6371.0; dlat=np.gradient(la); dlon=np.deg2rad(np.gradient(lo).mean())
        area=(R**2)*np.cos(np.deg2rad(la))[:,None]*np.deg2rad(dlat)[:,None]*dlon
        print(f"volume {(h*c*area/1000).sum()/1000:.2f} thousand km3 | volume(h only) {(h*area/1000).sum()/1000:.2f} | extent {(area*(c>=0.15)).sum()/1e6:.2f} Mkm2 | secs {time.time()-t:.0f}")
        break
    except Exception as e:
        print("attempt", attempt, "failed:", str(e)[:120]); time.sleep(30)
P
