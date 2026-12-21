#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
printf 'machine urs.earthdata.nasa.gov login %s password %s\n' "$EARTHDATA_USERNAME" "$EARTHDATA_PASSWORD" > ~/.netrc; chmod 600 ~/.netrc
get() { curl -s -n -L -b /tmp/j -c /tmp/j --max-time 90 -o /tmp/p -w "%{http_code} %{size_download}\n" "$1"; }
for u in "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0749_ql_seaice_age_v1/" "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0611_seaice_age_v4/" "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0611_seaice_age_v4/data/" "https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0749_ql_seaice_age_v1/data/"; do
  echo "== $u"; get "$u"; grep -o 'href="[^"?][^"]*"' /tmp/p | grep -v "^href=\"/\|http" | tail -n 14 | tr '\n' ' '; echo
done
