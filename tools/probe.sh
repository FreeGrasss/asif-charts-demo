#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
t(){ out=$(curl -sL -o /tmp/f -w "%{http_code} %{content_type}" --max-time 60 -A "$UA" "$1" || echo 000); echo "RESULT $out $(stat -c%s /tmp/f) $1"; head -c 250 /tmp/f | tr '\n' ' '; echo; }
t https://ftp.cpc.ncep.noaa.gov/cwlinks/norm.daily.ao.index.b500101.current.ascii
t https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/ao.shtml
grep -oiE 'href="[^"]*(ascii|txt|dat)[^"]*"' /tmp/f | head
t https://nsidc.org/ice-sheets-today
grep -oiE '(src|href|data-[a-z-]+)="[^"]*(melt|greenland)[^"]*\.(png|json|csv|txt)[^"]*"' /tmp/f | head
grep -oiE '/api/[a-z0-9/_\-]+' /tmp/f | sort -u | head
