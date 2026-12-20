#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
t(){ out=$(curl -sL -o /tmp/f -w "%{http_code} %{content_type}" --max-time 60 -A "$UA" "$1" || echo 000); echo "RESULT $out $(stat -c%s /tmp/f) $1"; }
t https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/N_Sea_Ice_Index_Regional_Daily_Data_G02135_v4.0.xlsx
pip -q install openpyxl pandas >/dev/null 2>&1
python3 - <<'P'
import pandas as pd
x=pd.ExcelFile('/tmp/f'); print("SHEETS", x.sheet_names[:40])
d=x.parse(x.sheet_names[1]); print(d.iloc[:4,:8].to_string()); print(d.shape)
P
for u in https://climate.rutgers.edu/snowcover/files/wkcov.nhland.txt https://climate.rutgers.edu/snowcover/files/moncov.nhland.txt https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/norm.daily.ao.index.b500101.current.ascii https://climate.rutgers.edu/snowcover/files/dlycov.nhland.txt; do t $u; head -3 /tmp/f; tail -2 /tmp/f; done
for u in https://climatereanalyzer.org/clim/sst_daily/json/oisst2.1_world2_sst_day.json https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_world2_sst_day.json https://climatereanalyzer.org/clim/sst_daily/json/oisst2.1_natlan1_sst_day.json https://climatereanalyzer.org/clim/sst_daily/json/oisst2.1_nh_sst_day.json https://climatereanalyzer.org/clim/sst_daily/json/oisst2.1_arctic_sst_day.json; do t $u; head -c 200 /tmp/f; echo; done
for u in https://nsidc.org/api/greenland/melt_area/2026 https://nsidc.org/greenland-today/data/greenland_melt.csv "https://nsidc.org/api/greenland/melt_area/2026?format=json" https://polarportal.dk/fileadmin/polarportal/surface/SMB_curves_LA_EN.png https://polarportal.dk/fileadmin/user_upload/SMB_data.csv; do t "$u"; head -c 200 /tmp/f; echo; done
