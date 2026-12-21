#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
mkdir -p /tmp/walsh && cd /tmp/walsh
curl -sL -m 280 -o w.zip "https://noaadata.apps.nsidc.org/NOAA/G10010_V2/G10010_SIBT1850_V2.zip"
unzip -o -q w.zip sibt_extents_v2.csv
echo "== head"; head -n 4 sibt_extents_v2.csv | cut -c1-700
echo "== tail"; tail -n 2 sibt_extents_v2.csv | cut -c1-300
wc -l sibt_extents_v2.csv
