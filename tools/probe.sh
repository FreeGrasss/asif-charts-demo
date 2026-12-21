#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
UA="ASIF-Charts (Arctic Sea Ice Forum members)"
python3 - <<'P'
import xarray as xr
for u in ["https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis/surface/air.sig995.2026.nc",
          "https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis2/Dailies/gaussian_grid/air.2m.gauss.2026.nc",
          "https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis2.dailyavgs/gaussian_grid/air.2m.gauss.2026.nc",
          "https://psl.noaa.gov/thredds/dodsC/Datasets/cpc_global_temp/tmax.2026.nc"]:
    try:
        ds=xr.open_dataset(u); print("OK", u.split("Datasets/")[1], dict(ds.sizes), str(ds.time.values[-1])[:10])
    except Exception as e: print("no", u.split("Datasets/")[1], str(e)[:60])
P
echo "== gistemp"; curl -sIL -m 60 -A "$UA" "https://data.giss.nasa.gov/pub/gistemp/gistemp1200_GHCNv4_ERSSTv5.nc.gz" | grep -i "^HTTP\|content-length\|last-modified" | tr '\n' ' '; echo
echo "== FR file"; curl -sL -m 120 -A "$UA" -w "[%{http_code} %{size_download}]\n" -o /tmp/fr "https://iabp.apl.uw.edu/Data_Products/Daily_Full_Res_Data/Arctic/FR_20261219.dat"; head -n 3 /tmp/fr | cut -c1-200; wc -l /tmp/fr; cut -c1-16 /tmp/fr | sort -u | wc -l
curl -sL -m 60 -A "$UA" "https://iabp.apl.uw.edu/Data_Products/Daily_Full_Res_Data/Arctic/" | grep -o 'href="FR_[0-9]*\.dat"' | sed -n '1p;$p' | tr '\n' ' '; curl -sL -m 60 -A "$UA" "https://iabp.apl.uw.edu/Data_Products/Daily_Full_Res_Data/Arctic/" | grep -c 'href="FR_'
