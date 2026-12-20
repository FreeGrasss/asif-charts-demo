#!/bin/bash
# Temporary: test which data sources answer from GitHub. Deleted again after use.
UA="Mozilla/5.0 (ASIF Charts test)"
t(){ out=$(curl -sL -o /tmp/f -w "%{http_code} %{content_type}" --max-time 60 -A "$UA" "$@" || echo 000); echo "RESULT $out $(stat -c%s /tmp/f 2>/dev/null) ${@: -1}"; }
links(){ grep -oE 'href="[^"?]+"' /tmp/f | sed 's/href="//;s/"$//' | grep -vE '^\.\.|^/$|^\?' | tail -${1:-8}; }
[ -n "$EARTHDATA_USERNAME" ] && printf "machine urs.earthdata.nasa.gov login %s password %s\n" "$EARTHDATA_USERNAME" "$EARTHDATA_PASSWORD" > ~/.netrc && chmod 600 ~/.netrc && echo "earthdata secret present"
[ -n "$JAXA_USERNAME" ] && echo "jaxa secret present"

echo "=== GML station data"
for d in co2/in-situ/surface/txt ch4/in-situ/surface/txt co2/flask/surface/txt ch4/flask/surface/txt n2o/flask/surface/txt; do t https://gml.noaa.gov/aftp/data/trace_gases/$d/; links 200 | grep -iE "brw|alt|mlo|zep|sum|spo" | grep -iE "month|Monthly|Daily|daily" | head -12; done
t https://gml.noaa.gov/aftp/products/aggi/; links 10
t https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_gl.csv; tail -2 /tmp/f
t https://scrippsco2.ucsd.edu/assets/data/atmospheric/stations/in_situ_co2/monthly/monthly_in_situ_co2_mlo.csv; tail -2 /tmp/f

echo "=== NSIDC Sea Ice Index gridded (public)"
t https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/; links 6
t https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/geotiff/2026/12_Dec/; links 6
t https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/data/; links 6

echo "=== OSI SAF gridded (thredds)"
for p in conc type drift_lr/merged edge; do t https://thredds.met.no/thredds/catalog/osisaf/met.no/ice/$p/2026/12/catalog.html; grep -oE "[a-z_0-9-]+_nh_[a-z0-9_.-]+\.nc" /tmp/f | sort -u | tail -3; done
t https://thredds.met.no/thredds/catalog/osisaf/met.no/ice/catalog.html; grep -oE "'[a-z_/]+/catalog.html'|href=\"[a-z_]+/catalog.html\"" /tmp/f | head -20

echo "=== Bremen AMSR2"
t https://data.seaice.uni-bremen.de/amsr2/; links 15
t https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/n6250/netcdf/2026/; links 4
t https://data.seaice.uni-bremen.de/smos/; links 10

echo "=== AWI CS2SMOS thickness"
t https://ftp.awi.de/sea_ice/product/cryosat2_smos/; links 10
t https://ftp.awi.de/sea_ice/product/; links 20

echo "=== Earthdata CMR: ice age, ICESat-2 thickness, AMSR2"
for s in NSIDC-0749 NSIDC-0611 IS2SITMOGR4 AU_SI12 NSIDC-0081 NSIDC-0051 NSIDC-0116; do curl -s "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=$s&sort_key=-start_date&page_size=1" | python3 -c "import json,sys; e=json.load(sys.stdin)['feed']['entry']; print('$s', e[0]['time_start'] if e else 'none', [l['href'] for l in (e[0]['links'] if e else []) if l['href'].startswith('https') and l['href'].endswith(('.nc','.h5','.tif','.bin','.zip'))][:2])"; done
u=$(curl -s "https://cmr.earthdata.nasa.gov/search/granules.json?short_name=NSIDC-0749&sort_key=-start_date&page_size=1" | python3 -c "import json,sys; e=json.load(sys.stdin)['feed']['entry']; print([l['href'] for l in e[0]['links'] if l['href'].startswith('https') and l['href'].endswith('.nc')][0])" 2>/dev/null)
[ -n "$u" ] && t -n -b /tmp/cj -c /tmp/cj "$u" && python3 -c "print(open('/tmp/f','rb').read(8))"

echo "=== HYCOM / Navy maps"
t https://www7320.nrlssc.navy.mil/GLBhycomcice1-12/arctic.html; grep -oiE '(src|href)="[^"]*\.(gif|png|jpg)"' /tmp/f | head -10
t https://www7320.nrlssc.navy.mil/hycomARC/arctic.html; grep -oiE '(src|href)="[^"]*\.(gif|png|jpg)"' /tmp/f | head -10

echo "=== JAXA G-Portal SFTP"
if [ -n "$JAXA_USERNAME" ]; then curl -s --max-time 60 -k "sftp://ftp.gportal.jaxa.jp:2051/standard/GCOM-W/GCOM-W.AMSR2/L3.SIC_10/" -u "$JAXA_USERNAME:$JAXA_PASSWORD" | tail -5; echo "exit $?"; fi
