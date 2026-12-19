#!/bin/bash
echo "=== ice.js"; curl -sL --max-time 40 -A "Mozilla/5.0" https://www.ospo.noaa.gov/products/atmosphere/ascat/ascat_nccf/ice.js | head -80
echo "=== worldview"
W="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME=2026-07-15&BBOX=-3300000,-3300000,3300000,3300000&CRS=EPSG:3413&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=2000&HEIGHT=2000"
curl -sL --max-time 150 -A "Mozilla/5.0" "$W" -o assets/arctic-2026-07-15.jpg -w "%{http_code} %{content_type}\n"; file assets/arctic-2026-07-15.jpg; head -c 300 assets/arctic-2026-07-15.jpg | strings | head -3
