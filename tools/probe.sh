echo "== what the refusal says (one request)"
curl -s -m 60 -D - "https://coastwatch.pfeg.noaa.gov/erddap/griddap/NOAA_DHW_monthly.das" | head -c 1500
echo; echo "== NOAA Coral Reef Watch's own download site"
curl -s -m 30 https://www.star.nesdis.noaa.gov/robots.txt | head -40
curl -s -m 60 https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/nc/v1.0/monthly/2025/ | sed 's/<[^>]*>/ /g' | grep -i "sst\|mean" | head -20
