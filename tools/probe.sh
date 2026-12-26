cp ../tools/globe.py ../tools/ice.py . ; pip install -q scipy 2>&1 | tail -1
curl -sS -m 60 "https://coastwatch.noaa.gov/erddap/info/noaacwBLENDEDsshDaily/index.csv" | sed -n '30,140p' | cut -c1-420
curl -sS -g -m 200 -o a.nc -w '%{http_code} %{size_download} %{time_total}\n' "https://coastwatch.noaa.gov/erddap/griddap/noaacwBLENDEDsshDaily.nc?sla[(last)][(89.875):2:(-89.875)][(-179.875):2:(179.875)]"; file a.nc | cut -c1-200; head -c 300 a.nc | strings | head
python - <<'P'
import netCDF4 as nc,numpy as np
d=nc.Dataset('a.nc'); print(d.variables.keys()); s=np.ma.filled(d['sla'][:],np.nan)[0]; print(s.shape,nc.num2date(d['time'][0],d['time'].units),d['latitude'][:3],np.isfinite(s).mean(),np.nanpercentile(s,[1,10,50,90,99]))
P
python -c "import ice; ice.DAYS=45; ice.days(); ice.years()" 2>&1 | tail -30
mkdir -p keep; cp -r site keep/
