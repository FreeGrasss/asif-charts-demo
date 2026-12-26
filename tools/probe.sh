B=https://ftp.cpc.ncep.noaa.gov/NMME/realtime_anom
l() { curl -s -m 60 "$1" | grep -oE 'href="[^"?/][^"]*"[^<]*</a>[^<]*(<[^>]*>[^<]*){0,3}' | sed 's/<[^>]*>/ /g; s/href="//' | cut -c1-140; }
curl -s -m 30 https://ftp.cpc.ncep.noaa.gov/robots.txt | head -20; echo "--- models"; l $B/ | head -40
for m in CFSv2 CanESM5 GEM5.2_NEMO GEM5_NEMO CanSIPS-IC4 NCAR_CCSM4 NCAR_CESM1 GFDL_SPEAR NASA_GEOS5v2; do echo "== $m"; l $B/$m/ | tail -2; done
for d in ENSMEAN; do D=$(l $B/$d/ | grep -oE '^20[0-9]{8}' | tail -1); echo "ENSMEAN $D"; l $B/$d/$D/ | grep -i tmpsfc; done
echo "--- GODAS"; curl -sI -m 40 https://www.cpc.ncep.noaa.gov/products/GODAS/ | head -3; curl -s -m 40 https://www.cpc.ncep.noaa.gov/data/indices/ | grep -oE 'href="[^"]+"' | head -80 | tr '\n' ' '
echo; echo "--- PSL"; for u in https://psl.noaa.gov/thredds/fileServer/Datasets/godas/pottmp.2026.nc https://downloads.psl.noaa.gov/Datasets/godas/pottmp.2026.nc https://downloads.psl.noaa.gov/Datasets/noaa.oisst.v2.highres/sst.day.anom.2026.nc https://ftp.cpc.ncep.noaa.gov/godas/pentad/ https://www.pmel.noaa.gov/tao/wwv/data/wwv.dat https://www.pmel.noaa.gov/elnino/upper-ocean-heat-content-and-enso; do echo "$u $(curl -sIL -m 40 $u | grep -iE '^HTTP|content-length|last-mod' | tr -d '\r' | tr '\n' ' ')"; done
