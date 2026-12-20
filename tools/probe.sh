#!/bin/bash
pip -q install pandas openpyxl >/dev/null 2>&1
curl -sL -A "Mozilla/5.0" https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/N_Sea_Ice_Index_Regional_Daily_Data_G02135_v4.0.xlsx -o /tmp/r.xlsx
python3 -c "import pandas as pd; print('SHEETS', pd.ExcelFile('/tmp/r.xlsx').sheet_names)"
for f in json_2clim/oisst2.1_world2_sst_day.json json_2clim/oisst2.1_natlan1_sst_day.json; do
 curl -sL -A "Mozilla/5.0" https://climatereanalyzer.org/clim/sst_daily/$f | python3 -c "
import json,sys; d=json.load(sys.stdin); print('$f', [x['name'] for x in d][-6:]); y=[x for x in d if x['name'].isdigit()][-1]; v=[i for i,a in enumerate(y['data']) if a is not None]; print(y['name'], 'last index', v[-1])"
done
curl -sL -A "Mozilla/5.0" https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.index.b500101.current.ascii | grep -n -- "-99" | head -3
curl -sL -A "Mozilla/5.0" https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.index.b500101.current.ascii | tail -3
