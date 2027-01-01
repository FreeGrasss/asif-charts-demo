date -u
for p in north south; do U=https://noaadata.apps.nsidc.org/NOAA/G02135/$p/daily/data/$(echo $p | sed 's/north/N/;s/south/S/')_seaice_extent_daily_v4.0.csv; curl -sI "$U" | grep -i -E "^HTTP|last-modified"; curl -s "$U" | tail -n 5 | cut -c1-130; done
