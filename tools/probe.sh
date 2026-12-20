#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
L(){ curl -sL --max-time 60 -A "$UA" "$1" | grep -oE 'href="[^"?/][^"]*"' | sed 's/href=//' | tr '\n' ' ' | cut -c1-900; echo; }
echo "=== OSI SAF timeseries"; L https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/
L https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/nh/
for r in bar; do L "https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/$r/"; done
echo "=== OSI SAF v3p0 root"; L https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/
echo "=== JAXA VISHOP data"; L https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/
curl -sL --max-time 60 -A "$UA" https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/seasonal_n.csv | head -3 | cut -c1-300
for u in https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/regional_n.csv https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/area_n.csv; do echo "-- $u"; curl -sL -o /tmp/f -w "%{http_code}\n" --max-time 30 -A "$UA" "$u"; head -2 /tmp/f | cut -c1-200; done
