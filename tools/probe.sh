#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
pip -q install xarray netCDF4 pandas >/dev/null 2>&1
echo "=== GSMB year file"; curl -sL -A "$UA" https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/GSMB_2026.txt | head -14 | cut -c1-200; curl -sL -A "$UA" https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/GSMB.txt | sed -n '1,12p' | cut -c1-200
curl -sL -A "$UA" https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/GSMB_2025.txt | sed -n '8,10p;$p'
echo "=== CS2SMOS locations"
for u in https://ftp.awi.de/sea_ice/product/cryosat2_smos/ https://ftp.awi.de/sea_ice/product/cryosat2_smos/v206/ https://ftp.awi.de/sea_ice/product/cryosat2_smos/v206/nh/ https://data.meereisportal.de/data/cs2smos/version1.4/; do echo "-- $u"; curl -sL --max-time 40 -A "$UA" "$u" | grep -oE 'href="[^"?/][^"]*"' | tail -8; done
echo "=== HYCOM volume test"
python3 - <<'P'
import xarray as xr, numpy as np, pandas as pd, time
t=time.time()
ds=xr.open_dataset("https://tds.hycom.org/thredds/dodsC/ESPC-D-V02/ice", decode_times=False)
tt=ds["time"].values; print("first", pd.Timestamp("2000-01-01")+pd.Timedelta(hours=float(tt[0])), "last", pd.Timestamp("2000-01-01")+pd.Timedelta(hours=float(tt[-1])), "n", len(tt), "step h", float(tt[-1]-tt[-2]))
lat=ds.lat.values; i0=int(np.searchsorted(lat,40))
S=3
la=lat[i0::S]; lo=ds.lon.values[::S]
sl=dict(time=len(tt)-9, lat=slice(i0,None,S), lon=slice(None,None,S))
h=ds["sih"].isel(**sl).values; c=ds["sic"].isel(**sl).values
h=np.nan_to_num(h); c=np.nan_to_num(c)
R=6371.0
dlat=np.gradient(la); dlon=np.deg2rad(np.gradient(lo).mean())
area=(R**2)*np.cos(np.deg2rad(la))[:,None]*np.deg2rad(dlat)[:,None]*dlon  # km2
vol=(h*c*area/1000).sum()/1000  # 1000 km3
ext=(area*(c>=0.15)).sum()/1e6; ar=(area*c).sum()/1e6
print(f"volume {vol:.2f} thousand km3, extent {ext:.2f} Mkm2, area {ar:.2f} Mkm2, secs {time.time()-t:.0f}, shape {h.shape}")
P
