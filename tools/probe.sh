curl -s https://nsidc.org/robots.txt | head -40; echo ==; curl -s https://daacdata.apps.nsidc.org/robots.txt | head; echo ==
touch ~/.netrc; [ -n "$EARTHDATA_USERNAME" ] && echo have && echo "machine urs.earthdata.nasa.gov login $EARTHDATA_USERNAME password $EARTHDATA_PASSWORD" > ~/.netrc && chmod 600 ~/.netrc
U=https://daacdata.apps.nsidc.org/pub/DATASETS/ggd318_map_circumarctic/
curl -s -L -n -b /tmp/c -c /tmp/c -m 60 -w '%{http_code}\n' $U | sed 's/<[^>]*>//g' | tail -40
curl -s https://api.github.com/repos/IPCC-WG1/Chapter-9/contents/Plotting_code_and_data/Fig9_22_permafrost | grep '"path"\|"size"' | head -60
curl -s -L -m 60 https://raw.githubusercontent.com/IPCC-WG1/Chapter-9/main/LICENSE | head -5
