#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
U="https://archive.podaac.earthdata.nasa.gov/podaac-ops-cumulus-protected/GREENLAND_MASS_TELLUS_MASCON_CRI_TIME_SERIES_RL06.3_V4/greenland_mass_200204_202609.txt"
printf 'machine urs.earthdata.nasa.gov login %s password %s\n' "$EARTHDATA_USERNAME" "$EARTHDATA_PASSWORD" > ~/.netrc; chmod 600 ~/.netrc
echo "== with login"
curl -s -n -L -b /tmp/j -c /tmp/j --max-time 120 -o /tmp/g.txt -w "%{http_code} %{size_download} redirects=%{num_redirects} final=%{url_effective}\n" "$U" | sed -E 's/(code|token|state|client_id)=[^& ]*/\1=.../g' | cut -c1-300
head -c 600 /tmp/g.txt | sed 's/<[^>]*>/ /g' | tr -s ' \n' ' ' | cut -c1-500; echo
echo "== without login"
curl -s -L --max-time 60 -o /dev/null -w "%{http_code} final=%{url_effective}\n" "$U" | sed -E 's/(code|token|state|client_id)=[^& ]*/\1=.../g' | cut -c1-200
