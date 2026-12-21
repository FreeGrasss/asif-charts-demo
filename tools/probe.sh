#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
echo "== walsh listing"
curl -sL -m 60 "https://noaadata.apps.nsidc.org/NOAA/G10010_V2/" | grep -o 'href="[^"?][^"]*"' | tr '\n' ' '; echo
Z=$(curl -sL -m 60 "https://noaadata.apps.nsidc.org/NOAA/G10010_V2/" | grep -o 'href="[^"?]*\.zip"' | head -n 1 | sed 's/href="//; s/"//')
echo "zip: $Z"
curl -sL -m 280 -o /tmp/w.zip -w "%{http_code} %{size_download}\n" "https://noaadata.apps.nsidc.org/NOAA/G10010_V2/$Z"
unzip -l /tmp/w.zip | tail -n 12
cd /tmp && unzip -o -q w.zip && N=$(find /tmp -name "*.nc" -newer /tmp/w.zip | head -n 1); echo "nc: $N"
python3 - "$N" <<'P'
import sys, xarray as xr
ds=xr.open_dataset(sys.argv[1]); print(ds)
P
