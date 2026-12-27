for u in https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/epica_domec/edc-ch4-2008.txt https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/law/law2006.txt; do f=$(basename $u); curl -s -m 90 -o /tmp/$f "$u"; ls -la /tmp/$f; done
cp /tmp/edc-ch4-2008.txt edc.csv; cp /tmp/law2006.txt law.csv; head -40 edc.csv
