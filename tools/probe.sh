U=https://gis.lmi.is/geoserver
curl -s -m 30 https://gis.lmi.is/robots.txt | head -20; echo "--- robots natt"; curl -s -m 30 https://gis.natt.is/robots.txt | head
curl -s -m 60 "$U/wfs?service=WFS&version=2.0.0&request=GetCapabilities" -o cap.xml -w '%{http_code} %{size_download} %{url_effective}\n' -L
grep -o '<Name>[^<]*</Name>' cap.xml | grep -i "ornefn\|jokl\|jökl\|eldst\|vatn\|foss" | sort -u | head -60
for l in ornefni_punktar ornefni_flakar ornefni_linur; do curl -s -m 60 -L "$U/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=IS_50V:$l&count=2&outputFormat=application/json&srsName=EPSG:4326" | cut -c1-900; echo; curl -s -m 60 -L "$U/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=IS_50V:$l&resultType=hits" | grep -o 'numberMatched="[0-9]*"'; done
