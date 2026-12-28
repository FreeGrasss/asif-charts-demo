p(){ echo "== $1"; curl -sL -m 60 -A "Mozilla/5.0 (asif-charts)" -o /tmp/x -w "%{http_code} %{size_download} %{content_type}\n" "$1"; head -c ${2:-300} /tmp/x | tr -cd '\11\12\15\40-\176' | head -${3:-6}; echo; }
p https://www.ncei.noaa.gov/data/total-solar-irradiance/access/yearly/ 6000 60
p https://www.ncei.noaa.gov/data/total-solar-irradiance/access/ancillary-data/ 5000 40
p "https://lasp.colorado.edu/lisird/latis/dap/historical_tsi.csv" 200
p "https://lasp.colorado.edu/data/tsis/tsi_data/tsis_tsi_L3_c24h_latest.txt" 300
p https://ozonewatch.gsfc.nasa.gov/meteorology/annual_data.txt 1500 60
p https://ozonewatch.gsfc.nasa.gov/statistics/annual_data.txt 3500 70
p https://ozonewatch.gsfc.nasa.gov/robots.txt 500 20
p https://ozonewatch.gsfc.nasa.gov/data/ 3000 40
p https://acd-ext.gsfc.nasa.gov/anonftp/toms/ 4000 60
p https://acd-ext.gsfc.nasa.gov/anonftp/toms/omi/data/Level3e/ozone/ 1500 30
p https://acd-ext.gsfc.nasa.gov/anonftp/toms/omps_tc/data/ 1500 30
p https://www.temis.nl/protocols/O3global.php 200 3
p https://www.temis.nl/protocols/o3field/o3field_msr2.php 200 3
p https://www.temis.nl/robots.txt 400 20
p https://www.star.nesdis.noaa.gov/pub/sod/mecb/crw/data/5km/v3.1_op/nc/v1.0/annual/ 7000 90
p https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/nc/v1.0/annual/ 7000 90
p https://www.star.nesdis.noaa.gov/robots.txt 400 20
p https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/LSA_SLR_maps.php 200 3
curl -sL -m 60 https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/LSA_SLR_maps.php | grep -oE '(href|src)="[^"]*(nc|txt|csv|zip|tif)[^"]*"' | head -30
