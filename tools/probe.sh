B=https://coastwatch.pfeg.noaa.gov/erddap/griddap
curl -gsS -m 280 -o gulf.csv "$B/ncdcOisst21Agg_LonPM180.csv?sst%5B(1981-09-01):1:(last)%5D%5B(0.0)%5D%5B(7.875):(8.875)%5D%5B(-79.875):(-78.625)%5D" -w "oisst %{http_code} %{size_download} %{time_total}\n"; head -3 gulf.csv; tail -2 gulf.csv
curl -gsS -m 120 -o crw.csv "$B/NOAA_DHW_monthly.csv?sea_surface_temperature%5B(1985-01-16):1:(last)%5D%5B(8.9):(7.9)%5D%5B(-79.9):(-78.6)%5D" -w "crw monthly %{http_code} %{size_download} %{time_total}\n"; head -4 crw.csv | cut -c1-150; tail -1 crw.csv
curl -gsS -m 60 "$B/NOAA_DHW_monthly.das" | grep -i "coverage_end\|coverage_start\|license" | head; curl -sS -m 60 "$B/ncdcOisst21Agg_LonPM180.das" | grep -i "time_coverage" | head
cp gulf.csv crw.csv .. 2>/dev/null; cp gulf.csv ../gulf.csv.json 2>/dev/null; ls -la
