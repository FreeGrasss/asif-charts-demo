#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
echo "== collections"
curl -sL -m 60 "https://cmr.earthdata.nasa.gov/search/collections.json?keyword=sea%20ice%20age&page_size=40" > /tmp/c.json
python3 - <<'P'
import json
for e in json.load(open('/tmp/c.json'))['feed']['entry']:
    t=e.get('title','')
    if 'ge' in t and 'ce' in t: print(e.get('short_name'), 'v'+str(e.get('version_id')), '|', e.get('data_center'), '|', e.get('id'), '|', t[:70], '|', e.get('time_start','')[:10], e.get('time_end','')[:10])
P
for sn in NSIDC-0611 NSIDC-0749; do
  echo "== granules $sn"
  curl -sL -m 60 "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=$sn&page_size=4&sort_key=-start_date" > /tmp/g.json
  python3 - <<'P'
import json
d=json.load(open('/tmp/g.json'))['feed']['entry']
for e in d[:4]:
    print(e.get('title'), e.get('time_start','')[:10], e.get('time_end','')[:10], e.get('granule_size'), [l['href'] for l in e.get('links',[]) if l['href'].startswith('https') and l['href'].endswith(('.nc','.png','.bin'))][:2])
print(len(d),'shown')
P
done
