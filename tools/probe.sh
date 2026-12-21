#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
printf 'machine urs.earthdata.nasa.gov login %s password %s\n' "$EARTHDATA_USERNAME" "$EARTHDATA_PASSWORD" > ~/.netrc; chmod 600 ~/.netrc
get() { curl -s -n -L -b /tmp/j -c /tmp/j --max-time 240 -o "$2" -w "%{http_code} %{size_download}\n" "$1"; }
echo "== datasets with 0749 or ice age"; get "https://daacdata.apps.nsidc.org/pub/DATASETS/" /tmp/p; grep -o 'href="[^"?][^"]*"' /tmp/p | grep -i "0749\|age" | sort -u | tr '\n' ' '; echo
echo "== browse"; get "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0611_seaice_age_v4/browse/" /tmp/p; grep -o 'href="[^"?][^"]*"' /tmp/p | sort -u | tail -n 4 | tr '\n' ' '; echo
echo "== file 2025"; get "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0611_seaice_age_v4/data/iceage_nh_12.5km_20250101_20251231_v4.2.nc" /tmp/a.nc
python3 - <<'P'
import xarray as xr, numpy as np
ds=xr.open_dataset('/tmp/a.nc')
print(ds)
for v in ds.data_vars:
    print(v, ds[v].dims, ds[v].dtype, dict(list(ds[v].attrs.items())[:8]))
a=ds[[v for v in ds.data_vars if 'age' in v.lower()][0]]
print('times', str(a[a.dims[0]].values[:2]), str(a[a.dims[0]].values[-2:]), a.shape)
vals,cnt=np.unique(a.isel({a.dims[0]:10}).values, return_counts=True); print(dict(zip(vals.tolist(),cnt.tolist())))
P
