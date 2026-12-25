curl -s -m 60 https://osisaf-hl.met.no/robots.txt | head -20; echo ---
F=ftp://osisaf.met.no
for p in / /reprocessed/ice/ /reprocessed/ice/conc/ /reprocessed/ice/conc/v3p0/ /reprocessed/ice/conc/v3p1/ /reprocessed/ice/conc-cont-reproc/ /reprocessed/ice/conc-cont-reproc/v3p0/ /reprocessed/ice/conc/v3p0/1979/01/ /prod/ice/ ; do echo "== $p"; curl -s -m 60 -l $F$p | head -60 | tr '\n' ' ' | cut -c1-900; echo; done
curl -s -m 40 $F/README* | head -40; curl -s -m 40 $F/ | head
time curl -s -m 120 -w '%{size_download} %{speed_download} %{http_code}\n' -o a.nc $F/reprocessed/ice/conc/v3p0/2012/09/ice_conc_nh_ease2-250_cdr-v3p0_201209011200.nc
python3 -c "
import netCDF4,numpy as np
d=netCDF4.Dataset('a.nc');print(d);
for k,v in d.variables.items(): print(k,v.shape,v.dtype,getattr(v,'units',''),getattr(v,'long_name',''))
print(d['status_flag'])
"
time curl -s -m 200 -w '%{num_connects} %{size_download}\n' "$F/reprocessed/ice/conc/v3p0/2012/09/ice_conc_nh_ease2-250_cdr-v3p0_201209{02,03,04,05,06,07,08,09,10,11}1200.nc" -o 'f#1.nc'; ls -la f*.nc | head -3
