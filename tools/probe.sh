F=ftp://osisaf.met.no
curl -s -m 60 $F/robots.txt; echo; echo ---; curl -s -m 60 $F/reprocessed/ice/README | head -60; echo ---
for p in conc/v3p1/yearly/ conc-cont-reproc/v3p0/yearly/ conc-cont-reproc-amsr/ conc_amsr/ conc_amsr/v3p0/; do echo "== $p"; curl -s -m 60 $F/reprocessed/ice/$p | grep -v sh_ | awk '{print $5,$9}' | tail -60 | tr '\n' ';'; echo; done
for p in $(curl -s -l -m 60 $F/reprocessed/ice/conc-cont-reproc-amsr/); do echo "== $p"; curl -s -m 60 -l $F/reprocessed/ice/conc-cont-reproc-amsr/$p/ | tr '\n' ' '; curl -s -m 60 $F/reprocessed/ice/conc-cont-reproc-amsr/$p/yearly/ | grep -v sh_ | awk '{print $5,$9}'; curl -s -m 60 $F/reprocessed/ice/conc-cont-reproc-amsr/$p/2026/12/ | awk '{print $5,$9}' | grep nh | tail -4;curl -s -m 60 $F/reprocessed/ice/conc-cont-reproc-amsr/$p/2025/12/ | awk '{print $5,$9}' | grep nh | tail -2; done
curl -s -m 60 $F/reprocessed/ice/conc-cont-reproc/v3p0/2025/10/ | awk '{print $5,$9}' | grep nh | tail -3
