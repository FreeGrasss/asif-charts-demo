#!/bin/bash
# One-off source checks for the Try lane (tools/try.txt runs: bash ../tools/probe.sh). Safe to change or empty.
UA="ASIF-Charts (Arctic Sea Ice Forum members)"
echo "== iabp dirs"; for u in "https://iabp.apl.uw.edu/WebData/" "https://iabp.apl.uw.edu/TABLES/" "https://iabp.apl.uw.edu/Data_Products/" ; do echo "-- $u"; curl -sL -m 60 -A "$UA" -w " [%{http_code} %{size_download}]\n" -o /tmp/p "$u"; grep -o 'href="[^"?][^"]*"' /tmp/p | head -n 14 | tr '\n' ' '; echo; grep -c 'href=' /tmp/p; done
echo "== current table head"; curl -sL -m 60 -A "$UA" "https://iabp.apl.uw.edu/TABLES/ArcticTable_Current.txt" | head -n 3 | cut -c1-300
ID=$(curl -sL -m 60 -A "$UA" "https://iabp.apl.uw.edu/TABLES/ArcticTable_Current.txt" | sed -n 40p | cut -d';' -f1 | tr -d ' ')
echo "== one buoy $ID"; for u in "https://iabp.apl.uw.edu/WebData/$ID.dat" "https://iabp.apl.uw.edu/WebData/${ID}.csv"; do curl -sL -m 60 -A "$UA" -w "$u [%{http_code} %{size_download}]\n" -o /tmp/b "$u"; head -n 3 /tmp/b | cut -c1-200; tail -n 2 /tmp/b | cut -c1-200; done
echo "== psl"; for u in "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/surface/air.sig995.2026.nc" "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis.derived/surface/air.sig995.day.ltm.1991-2020.nc" "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/surface/air.sig995.day.ltm.1991-2020.nc"; do curl -sIL -m 60 -w "$u [%{http_code}]\n" -o /tmp/h "$u"; grep -i "content-length\|last-modified" /tmp/h | tr '\n' ' '; echo; done
curl -sL -m 60 "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis.derived/surface/" | grep -o 'href="air\.sig995[^"]*"' | tr '\n' ' '; echo
curl -sL -m 60 "https://downloads.psl.noaa.gov/Datasets/ncep.reanalysis/Dailies/surface/" | grep -o 'href="air\.sig995[^"]*ltm[^"]*"' | tr '\n' ' '; echo
