#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
mkdir -p probe
printf 'machine urs.earthdata.nasa.gov login %s password %s\n' "$EARTHDATA_USERNAME" "$EARTHDATA_PASSWORD" > ~/.netrc; chmod 600 ~/.netrc
echo "== sea level file"
curl -s -n -L -b /tmp/j -c /tmp/j --max-time 120 -o /tmp/s.txt -w "%{http_code} %{size_download}\n" "https://archive.podaac.earthdata.nasa.gov/podaac-ops-cumulus-protected/NASA_SSH_GMSL_INDICATOR/NASA_SSH_GMSL_INDICATOR.txt"
grep -c "" /tmp/s.txt; grep -i "HDR" /tmp/s.txt | head -n 40 | cut -c1-150; grep -v "HDR" /tmp/s.txt | head -n 3 | cut -c1-150; tail -n 2 /tmp/s.txt | cut -c1-150
n=0
for D in $(date -u -d "2 days ago" +%F) $(date -u -d "4 days ago" +%F); do for L in MODIS_Terra_CorrectedReflectance_TrueColor MODIS_Aqua_CorrectedReflectance_TrueColor VIIRS_NOAA20_CorrectedReflectance_TrueColor; do
  n=$((n+1)); echo "== $D $L"
  curl -sL -m 120 -o "probe/pig$n.jpg" -w "%{http_code} %{size_download}\n" "https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=$D&CRS=EPSG:3031&FORMAT=image/jpeg&LAYERS=$L,Coastlines&BBOX=-1750000,-650000,-1400000,-150000&WIDTH=700&HEIGHT=1000"
done; done
