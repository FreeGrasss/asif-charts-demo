#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
B=https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries
curl -sL --max-time 60 -A "$UA" $B/barents/ | grep -oE 'href="[^"?/][^"]*"' | tr '\n' ' '; echo
F=$(curl -sL -A "$UA" $B/barents/ | grep -oE 'href="ice_extent[^"]*daily\.txt"' | head -1 | sed 's/href="//;s/"//'); echo "file $F"
curl -sL -A "$UA" "$B/barents/$F" | head -12; echo ...; curl -sL -A "$UA" "$B/barents/$F" | tail -3
echo "=== NSIDC Greenland images last-modified"
for i in greenland_daily_melt.png greenland_cumulative_melt.png greenland_daily_melt_plot.png; do echo "$i $(curl -sI -A "$UA" https://nsidc.org/greenland-today/images/$i | grep -i last-modified)"; done
