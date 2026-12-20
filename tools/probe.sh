#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
t(){ out=$(curl -sL -o /tmp/f -w "%{http_code} %{content_type}" --max-time 90 -A "$UA" "$1" || echo 000); echo "RESULT $out $(stat -c%s /tmp/f) $1"; }
echo "=== NSIDC Greenland image dates"; for i in greenland_daily_melt.png greenland_daily_melt_plot.png; do curl -sI -A "$UA" https://nsidc.org/greenland-today/images/$i | grep -i last-modified; done
echo "=== Polar Portal Greenland page"; t https://polarportal.dk/en/greenland/surface-conditions/
grep -oiE '(src|href|data-src)="[^"]+\.(png|jpg|gif|csv|txt|json|nc)[^"]*"' /tmp/f | sort -u | head -40
echo "=== Polar Portal sea ice thickness page"; t https://polarportal.dk/en/sea-ice-and-icebergs/sea-ice-thickness-and-volume/
grep -oiE '(src|href|data-src)="[^"]+\.(png|jpg|gif|csv|txt|json|nc)[^"]*"' /tmp/f | sort -u | head -30
echo "=== AWI CS2SMOS"; t https://data.meereisportal.de/data/cs2smos/
head -c 1500 /tmp/f | tr '\n' ' '; echo
t https://data.meereisportal.de/relaunch/thickness.php?lang=en
grep -oiE '(href|src)="[^"]*(cs2smos|volume|thick)[^"]*"' /tmp/f | sort -u | head -20
echo "=== CPOM"; t https://www.cpom.ucl.ac.uk/csopr/seaice.php
grep -oiE '(href|src)="[^"]*(volume|thick)[^"]*\.(png|txt|csv|nc|dat)"' /tmp/f | sort -u | head
