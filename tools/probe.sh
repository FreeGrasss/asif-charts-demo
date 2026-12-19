#!/bin/bash
B=https://www.ospo.noaa.gov/products/atmosphere/ascat/ascat_nccf
echo "=== config"; curl -sL --max-time 40 -A "Mozilla/5.0" $B/config.json | head -c 400; echo
echo "=== ice.js paths"; curl -sL --max-time 40 -A "Mozilla/5.0" $B/ice.js | grep -nE 'src|png|gif|jpg|NHe|bucket|\+ *"' | grep -v console | head -40
echo "=== dates"; curl -sL --max-time 40 -A "Mozilla/5.0" "https://www.ospo.noaa.gov/Visualization01/cData/Atmosphere/ASCAT/assets/ASCAT_ICE_dates.txt" | tail -3
mkdir -p assets
for t in 2026-07-15 2026-06-20; do
W="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=$t&BBOX=-3300000,-3300000,3300000,3300000&CRS=EPSG:3413&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=2000&HEIGHT=2000"
curl -sL --max-time 150 -A "Mozilla/5.0" "$W" -o assets/arctic-$t.jpg; file assets/arctic-$t.jpg
done
