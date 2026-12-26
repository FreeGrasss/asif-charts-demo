pip install -q netCDF4 numpy >/dev/null 2>&1
B=https://ftp.cpc.ncep.noaa.gov/precip/cmap/pentad_rt/cmap_pen_rt_v0011_out.lnx
curl -s $B.ctl; curl -s $B.gs | head -30; for y in 2025 2026; do curl -s -o r$y -w "%{size_download}\n" $B.$y; done
curl -s -o p.nc https://downloads.psl.noaa.gov/Datasets/cmap/enh/precip.pentad.mean.nc; ls -la p.nc
python3 - <<'P'
import netCDF4 as nc,numpy as np
d=nc.Dataset('p.nc'); t=d['time']; print(d['precip'].shape,d['precip'].units,nc.num2date(t[0],t.units),nc.num2date(t[-1],t.units),t.units,d['lat'][:3],d['lon'][:3])
for y in (2025,2026):
    a=np.fromfile(f'r{y}','<f4'); print(y,a.size,a.size/10368, a.size/(144*72*73), np.nanmin(a[a>-900]) ,a[a>-900].max())
P
curl -s https://downloads.psl.noaa.gov/Datasets/olr_cdr_day/ | grep -o 'href="[^"]*nc"' | tail -3
