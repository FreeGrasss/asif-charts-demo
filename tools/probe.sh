H(){ curl -s -m 60 "$1" | grep -o 'href="[^"]*"' | cut -d'"' -f2; }
echo "== ncei data"; H https://www.ncei.noaa.gov/data/ | grep -i "long\|olr\|precip"; 
for d in $(H https://www.ncei.noaa.gov/data/ | grep -i "long\|olr" | sed 's#^.*/data/##'); do echo "-- $d"; H https://www.ncei.noaa.gov/data/$d | tail -5; H https://www.ncei.noaa.gov/data/${d%/}/access/ | grep "1997\|1998\|2025\|2026\|/" | tail -8; done
echo "== psl"; H https://downloads.psl.noaa.gov/Datasets/ | grep -i "olr\|cmap\|gpcp\|ncep.rean\|precip"
for d in olrcdr cpc_blended_olr-2.5deg cpc_blended_olr cmap/pentad cmap/enh cmap/std gpcp noaa.olr; do echo "-- $d"; H https://downloads.psl.noaa.gov/Datasets/$d/ | grep "\.nc" | head -12; done
echo "== cpc"; for u in https://ftp.cpc.ncep.noaa.gov/precip/ https://ftp.cpc.ncep.noaa.gov/precip/cmap/ https://ftp.cpc.ncep.noaa.gov/precip/cmap/pentad_rt/ https://ftp.cpc.ncep.noaa.gov/precip/cmap/pentad/ https://ftp.cpc.ncep.noaa.gov/precip/OLR/ https://ftp.cpc.ncep.noaa.gov/precip/BLD_OLR/; do echo "-- $u"; H $u | tail -25 | tr '\n' ' '; done
