#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts test)"
for url in \
 https://seaice.de/AMSR2_Central_Arctic_SIC-LEADS.gif \
 https://climatereanalyzer.org/clim/t2_daily/json/era5_world_t2_day.json \
 https://climatereanalyzer.org/clim/t2_daily/json/era5_arctic_t2_day.json \
 https://climatereanalyzer.org/clim/sst_daily/json/oisst2.1_world2_sst_day.json \
 https://climatereanalyzer.org/clim/t2_daily/json/cfsr_arctic_t2_day.json ; do
  out=$(curl -sL -o /tmp/f -w "%{http_code} %{content_type}" --max-time 30 -A "$UA" "$url" || echo 000)
  echo "RESULT $out $(stat -c%s /tmp/f) $url"
done
echo "=== DMI listing"; curl -sL --max-time 30 -A "$UA" https://download.dmi.dk/pub/plus80N_temperatureindex/ | grep -oE 'href="[^"]+"' | head -40
echo "=== DMI sample"; f=$(curl -sL --max-time 30 -A "$UA" https://download.dmi.dk/pub/plus80N_temperatureindex/ | grep -oE 'href="[^"?/][^"]*"' | sed 's/href="//;s/"//' | tail -1); echo "file: $f"; curl -sL --max-time 30 -A "$UA" "https://download.dmi.dk/pub/plus80N_temperatureindex/$f" | head -8; echo; curl -sL --max-time 30 -A "$UA" "https://download.dmi.dk/pub/plus80N_temperatureindex/$f" | tail -3
echo "=== Pulse"; curl -sL --max-time 30 -A "$UA" https://pulse.climate.copernicus.eu/ | grep -oiE '(href|src)="[^"]*\.(csv|json)[^"]*"' | head -10
