#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
UA="ASIF-Charts (Arctic Sea Ice Forum members)"
echo "== psl listings"
for u in "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/" "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/" "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/surface/"; do curl -sL -m 60 -w "$u [%{http_code}]\n" -o /tmp/p "$u"; grep -o 'href="[^"?][^"]*"' /tmp/p | grep -i "surface\|Dailies\|air.sig995.202" | head -n 8 | tr '\n' ' '; echo; done
python3 - <<'P'
import xarray as xr
for u in ["https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis/Dailies/surface/air.sig995.2026.nc","https://psl.noaa.gov/thredds/dodsC/Datasets/ncep.reanalysis.dailyavgs/surface/air.sig995.2026.nc"]:
    try:
        ds=xr.open_dataset(u); print("OK", u, dict(ds.sizes), str(ds.time.values[-1])[:10]); break
    except Exception as e: print("no", u, str(e)[:100])
P
echo "== iabp range"
curl -s -m 60 -A "$UA" -r -600 -w "[%{http_code} %{size_download}]\n" -o /tmp/t "https://iabp.apl.uw.edu/WebData/300534064368480.dat"; tail -n 2 /tmp/t | cut -c1-160
echo "== iabp daily products"; for u in "https://iabp.apl.uw.edu/Data_Products/Daily_Full_Res_Data/" "https://iabp.apl.uw.edu/Data_Products/Daily_Full_Res_Data/Arctic/" "https://iabp.apl.uw.edu/Data_Products/Daily_Positions_Ice_Conc/"; do echo "-- $u"; curl -sL -m 60 -A "$UA" -o /tmp/p "$u"; grep -o 'href="[^"?][^"]*"' /tmp/p | tail -n 6 | tr '\n' ' '; echo; done
