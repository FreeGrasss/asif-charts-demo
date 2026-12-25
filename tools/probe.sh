B=https://thredds.met.no/thredds
curl -s -m 60 https://thredds.met.no/robots.txt | head -30; echo ---
curl -s -m 60 $B/catalog/osisaf/met.no/reprocessed/ice/catalog.html | grep -oE 'href="[^"]*"' | head -60; echo ---
curl -s -m 60 $B/catalog/osisaf/met.no/ice/catalog.html | grep -oE 'href="[^"]*"' | head -60; echo ---
for k in conc_450a_files conc_cra_files conc_438_files conc_cra1_files; do echo "== $k"; for r in reprocessed/ice; do curl -s -m 60 $B/catalog/osisaf/met.no/$r/$k/catalog.html | grep -oE 'href=.[0-9][^>]*' | tr '\n' ' ' | cut -c1-900; done; done
curl -s -m 60 $B/catalog/osisaf/met.no/reprocessed/ice/conc_450a_files/2012/09/catalog.html | grep -oE 'ice_conc_nh[^<"]*nc' | sort -u | head -3
curl -s -m 60 $B/catalog/osisaf/met.no/reprocessed/ice/conc_450a_files/1979/01/catalog.html | grep -oE 'ice_conc_nh[^<"]*nc' | sort -u | head -5
