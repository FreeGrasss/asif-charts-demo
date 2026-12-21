#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
UA="Mozilla/5.0 (ASIF-Charts; Arctic Sea Ice Forum members)"
echo "== forum boards"
curl -sL -m 60 -A "$UA" "https://forum.arctic-sea-ice.net/index.php" | grep -o 'board,[0-9]*\.0\.html"[^>]*>[^<]*' | sed 's/\.0\.html"[^>]*>/ | /' | sort -u | head -40
echo "== wgms pages"
for u in "https://wgms.ch/global-glacier-state/" "https://wgms.ch/latest-glacier-mass-balance-data/" "https://wgms.ch/data_exploration/" "https://wgms.ch/faqs/"; do
  echo "-- $u"; curl -sL -m 60 -A "$UA" -w "%{http_code}\n" -o /tmp/w "$u"
  grep -o -i 'href="[^"]*\.\(csv\|zip\|txt\|xlsx\)[^"]*"' /tmp/w | sort -u | head -12
  grep -o -i "[a-z0-9_/.:-]*\.csv" /tmp/w | sort -u | head -8
done
for u in "https://wgms.ch/data/faq/mb_ref.csv" "https://wgms.ch/data/faq/mb_obs.csv" "https://wgms.ch/data/min-data-series/mb_ref.csv"; do
  echo "-- $u"; curl -sL -m 60 -A "$UA" -w "%{http_code} %{size_download}\n" -o /tmp/w "$u"; head -n 5 /tmp/w | cut -c1-200; tail -n 2 /tmp/w | cut -c1-200
done
echo "== cmr grace"
for c in GREENLAND_MASS_TELLUS_MASCON_CRI_TIME_SERIES_RL06.3_V4 ANTARCTICA_MASS_TELLUS_MASCON_CRI_TIME_SERIES_RL06.3_V4; do
  curl -sL -m 60 "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=$c&page_size=3&sort_key=-start_date" > /tmp/c.json
  python3 - <<'P'
import json
d=json.load(open('/tmp/c.json'))['feed']['entry']
for e in d[:2]:
    print(e.get('title'), e.get('time_end'), [l['href'] for l in e.get('links',[]) if l['href'].endswith(('.txt','.csv'))][:3])
print(len(d), 'granules')
P
done
echo "== cmr collections"
curl -sL -m 60 "https://cmr.earthdata.nasa.gov/search/collections.json?keyword=MASS%20TELLUS%20MASCON%20TIME%20SERIES&page_size=30" > /tmp/c.json
python3 - <<'P'
import json
for e in json.load(open('/tmp/c.json'))['feed']['entry']: print(e.get('short_name'), '|', e.get('data_center'))
P
