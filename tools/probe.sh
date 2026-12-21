#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
mkdir -p /tmp/walsh && cd /tmp/walsh
curl -sL -m 280 -o w.zip "https://noaadata.apps.nsidc.org/NOAA/G10010_V2/G10010_SIBT1850_V2.zip"
echo "== not pictures"; unzip -l w.zip | grep -v "\.png" | tail -n 15
N=$(unzip -l w.zip | grep -o "[^ ]*\.nc$" | head -n 1); echo "nc: $N"
unzip -o -q w.zip "$N"
python3 - "$N" <<'P'
import sys, xarray as xr, numpy as np
ds=xr.open_dataset(sys.argv[1]); print(ds)
for v in ds.data_vars: print(v, ds[v].dims, ds[v].dtype, {k:str(x)[:80] for k,x in list(ds[v].attrs.items())[:6]})
P
