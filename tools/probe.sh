#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
t(){ out=$(curl -sL -o /tmp/f -w "%{http_code} %{content_type}" --max-time 60 -A "$UA" "$1" || echo 000); echo "RESULT $out $(stat -c%s /tmp/f) $1"; }
echo "=== Polar Portal thickness/volume"; t https://polarportal.dk/en/sea-ice-and-icebergs/sea-ice-thickness-and-volume/
grep -oiE '(src|href|data-[a-z-]+)="[^"]*(\.png|\.jpg|\.gif|\.csv|\.txt|\.json|\.nc)[^"]*"' /tmp/f | grep -viE 'logo|final|icon' | sort -u | head -15
grep -oiE '"[^"]*(thick|volume|CICE|cice)[^"]*\.(png|txt|csv|json)"' /tmp/f | sort -u | head
echo "=== PSL SST anim"; t https://psl.noaa.gov/map/clim/sst.anom.anim.year.html
grep -oiE '(src|href)="[^"]*\.(gif|png|mp4)"' /tmp/f | sort -u | head -5
for u in https://psl.noaa.gov/map/images/sst/sst.anom.anim.year.gif https://psl.noaa.gov/map/images/sst/sst.anom.month.gif; do echo "$u $(curl -sI -A "$UA" $u | grep -iE 'HTTP/|last-modified' | tr '\n' ' ')"; done
echo "=== GMRT"; t https://www.gmrt.org/GMRTMapTool/np/
echo "=== NOAA GML CO2"; for u in https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.txt https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_weekly_mlo.txt https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv; do t $u; tail -2 /tmp/f; done
echo "=== Cryosphere Innovation docs"; t https://www.cryosphereinnovation.com/docs
grep -oiE 'https?://[a-z0-9.\-]*(api|data)[a-z0-9.\-/]*' /tmp/f | sort -u | head -10
t https://api.cryosphereinnovation.com/public/deployments
head -c 600 /tmp/f; echo
echo "=== NSIDC ice sheets today Antarctica"; t https://nsidc.org/ice-sheets-today
grep -oiE '(src|href)="[^"]*antarctic[^"]*\.(png|jpg)"' /tmp/f | sort -u | head -5
