curl -s https://noaadata.apps.nsidc.org/NOAA/G01358/ | sed 's/<[^>]*>/ /g' | head -80
mkdir -p tr; curl -s https://noaadata.apps.nsidc.org/NOAA/G01358/ | grep -o 'href="[^"]*"' | head -80
curl -sL "https://doi.pangaea.de/10.1594/PANGAEA.937184?format=textfile" | head -60 | cut -c1-200
curl -sL "https://doi.pangaea.de/10.1594/PANGAEA.937184?format=textfile" -o tr/co1.txt; wc tr/co1.txt; curl -s https://doi.pangaea.de/robots.txt | head -20
