l(){ echo "== $1"; curl -sL -m 90 "$1" | grep -oE 'href="[^"?]*"' | sed 's/href="//;s/"//' | sort -u | ${2:-head -30}; }
B=https://www.star.nesdis.noaa.gov/pub/sod/mecb/crw/data/5km/v3.1_op/nc/v1.0/annual/
curl -sL $B > /tmp/a.html; grep -oE '[a-z0-9_.-]*dhw[a-z0-9_.-]*\.nc' /tmp/a.html | sort -u | tail -50; grep -oE '[a-z0-9_.-]*\.nc' /tmp/a.html | sort -u | sed 's/_[0-9]*\.nc//' | sort | uniq -c
for f in dhw-max; do n=$(grep -oE "ct5km_dhw-max[a-z0-9_.-]*2024[a-z0-9_.-]*\.nc" /tmp/a.html | head -1); echo "file $n"; curl -sIL $B$n | grep -i -E "length|HTTP"; done
A=https://acd-ext.gsfc.nasa.gov/anonftp/toms
for d in nimbus7/ nimbus7/data/ nimbus7/data/ozone/ nimbus7/data/ozone/Y1987/ meteor3/data/ozone/ meteor3/data/ozone/Y1994/ eptoms/data/ozone/ eptoms/data/ozone/Y2000/ omi/data/Level3e/ozone/Y2025/ omi/data/Level3e/ozone/ noaa20_omps_nm/ noaa21_omps_nm/ noaa21_omps_nm/data/ omps_nm/; do l $A/$d "tail -6"; done
O=https://ozonewatch.gsfc.nasa.gov/data; for d in nimbus7/ eptoms/ meteor3/ omi/ omi/Y2025/ omi/Y2026/ omps/ omps/Y2026/ omps_n20/ omps_n20/Y2026/; do l $O/$d "tail -4"; done
curl -sL $A/nimbus7/data/ozone/Y1987/ga871001.n7t | head -8; curl -s $O/file_format_description.txt | head -60
curl -sL -m 60 https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/LSA_SLR_maps.php | grep -oE '(href|src)="[^"]*"' | grep -iE "nc|map|zip" | head -40
curl -sL -m 60 https://sealevel.nasa.gov/robots.txt | head -5
curl -sL -m 60 -o tsi.nc https://www.ncei.noaa.gov/data/total-solar-irradiance/access/yearly/tsi_v03r00_yearly_s1610_e2025_c20260305.nc
curl -sL -m 60 -o tsic.txt https://www.ncei.noaa.gov/data/total-solar-irradiance/access/ancillary-data/tsi-ssi_v03r00_observed-tsi-composite_s19780101_e20250630_c20250917.txt; head -40 tsic.txt | cut -c1-160
curl -sL -m 60 -o tsis.txt https://lasp.colorado.edu/data/tsis/tsi_data/tsis_tsi_L3_c24h_latest.txt; tail -2 tsis.txt | cut -c1-200; grep -n "^;" tsis.txt | tail -12 | cut -c1-200
python3 -c "
import xarray as xr,json;d=xr.open_dataset('tsi.nc');print(d);v=d['TSI'].values;import pandas as pd
y=[int(str(t)[:4]) for t in d.time.values];json.dump([[a,round(float(b),3)] for a,b in zip(y,v)],open('tsi.json','w'));print(list(zip(y,v))[-20:])
import tarfile;t=tarfile.open('try.tar.json','w');t.add('tsi.json');t.add('tsic.txt');t.add('tsis.txt');t.close()"
