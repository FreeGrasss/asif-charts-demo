#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
mkdir -p probe
echo "== sea level collections"
curl -sL -m 60 "https://cmr.earthdata.nasa.gov/search/collections.json?keyword=global%20mean%20sea%20level&provider=POCLOUD&page_size=30" > /tmp/c.json
python3 - <<'P'
import json
for e in json.load(open('/tmp/c.json'))['feed']['entry']: print(e.get('short_name'), '|', e.get('title','')[:70], '|', e.get('time_end','')[:10])
P
for c in MERGED_TP_J1_OSTM_OST_GMSL_ASCII_V52 NASA_SSH_GMSL_INDICATOR; do
  curl -sL -m 60 "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=$c&page_size=2&sort_key=-start_date" > /tmp/g.json
  python3 - <<'P'
import json
d=json.load(open('/tmp/g.json'))['feed']['entry']
for e in d[:2]: print(e.get('title'), e.get('time_end','')[:10], [l['href'] for l in e.get('links',[]) if l['href'].startswith('https') and l['href'].endswith(('.txt','.csv'))][:2])
print(len(d),'granules')
P
done
D=$(date -u -d "yesterday" +%F)
W="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=$D&CRS=EPSG:3031&FORMAT=image/jpeg&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor,Coastlines"
echo "== worldview antarctic $D"
curl -sL -m 120 -o probe/pig_xy.jpg -w "%{http_code} %{size_download}\n" "$W&BBOX=-1750000,-650000,-1400000,-150000&WIDTH=700&HEIGHT=1000"
curl -sL -m 120 -o probe/pig_yx.jpg -w "%{http_code} %{size_download}\n" "$W&BBOX=-650000,-1750000,-150000,-1400000&WIDTH=1000&HEIGHT=700"
