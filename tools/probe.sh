#!/bin/bash
UA="Mozilla/5.0 (ASIF Charts)"
echo "=== ASCAT page"; curl -sL --max-time 40 -A "$UA" https://www.ospo.noaa.gov/products/atmosphere/ascat/ascat_nccf/ice.html -o /tmp/a.html; echo "size $(stat -c%s /tmp/a.html)"
grep -oiE '<img[^>]+>' /tmp/a.html | head -20
grep -oiE 'href="[^"]+\.(png|gif|jpg)"' /tmp/a.html | head -20
echo "=== banner"
W="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=2026-07-15&BBOX=-3300000,-3300000,3300000,3300000&CRS=EPSG:3413&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor,Coastlines_15m&FORMAT=image/jpeg&WIDTH=2400&HEIGHT=2400"
curl -sL --max-time 120 -A "$UA" "$W" -o assets/arctic-2026-07-15.jpg; file assets/arctic-2026-07-15.jpg; stat -c%s assets/arctic-2026-07-15.jpg
W2="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=2026-07-15&BBOX=-1200000,-1600000,1200000,-400000&CRS=EPSG:3413&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=2400&HEIGHT=1200"
curl -sL --max-time 120 -A "$UA" "$W2" -o assets/arctic-wide-2026-07-15.jpg; file assets/arctic-wide-2026-07-15.jpg
