#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
pip -q install xarray netCDF4 pandas >/dev/null 2>&1
L(){ curl -sL --max-time 60 -A "$UA" "$1" | grep -oE 'href="[^"?/][^"]*"' | sed 's/href=//' | tr '\n' ' ' | cut -c1-600; echo; }
echo "=== GSMB all"; L https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/
curl -sL -A "$UA" https://download.dmi.dk/Research_Projects/polarportal/PP_GSMB/GSMB_MELTA_2025.txt | grep -E '^20' | sed -n '1p;150,152p;$p'
echo "=== CS2SMOS v1.4/n"; L https://data.meereisportal.de/data/cs2smos/version1.4/n/
B=https://data.meereisportal.de/data/cs2smos/version1.4/n/
Y=$(curl -sL -A "$UA" $B | grep -oE 'href="20[0-9]{2}/"' | tail -1 | grep -oE '20[0-9]{2}'); echo "latest year $Y"; L $B$Y/
F=$(curl -sL -A "$UA" $B$Y/ | grep -oE 'href="[^"]+\.nc"' | sed 's/href="//;s/"//' | tail -1); echo "file $F"
curl -sL -A "$UA" "$B$Y/$F" -o /tmp/c.nc; ls -la /tmp/c.nc
python3 -c "
import xarray as xr; ds=xr.open_dataset('/tmp/c.nc'); print(ds); print({v: ds[v].attrs.get('units') for v in ds.data_vars})" 2>&1 | head -45
echo "=== CS2SMOS other versions"; L https://data.meereisportal.de/data/cs2smos/version1.3/n/
L https://data.meereisportal.de/data/cs2smos/doc/
