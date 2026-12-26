pip install -q netCDF4 numpy >/dev/null 2>&1
H(){ curl -s -m 60 "$1" | grep -o 'href="[^"]*"' | cut -d'"' -f2; }
B=https://data.seaice.uni-bremen.de/smos; H $B/ncs/ | tail -4; for d in 2026 north 2026/12 ; do echo "- $d"; H $B/ncs/$d/ | tail -4; done
curl -s -o a.nc https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/n3125/netcdf/2026/asi-AMSR2-n3125-20261224-v5.4.nc; ls -la a.nc
python3 - <<'P'
import netCDF4 as nc,numpy as np
d=nc.Dataset('a.nc'); print(d.variables.keys()); z=d['z'][:]; print(z.shape,z.dtype,np.ma.count_masked(z),float(np.nanmin(z)),float(np.nanmax(z)),d['x'][:3],d['x'][-1],d['y'][:3],d['y'][-1])
P
