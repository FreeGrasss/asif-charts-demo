pip install -q numpy netCDF4 2>&1 | tail -1
mkdir -p dr; python3 - <<'P'
import urllib.request,datetime as D
for i in range(1,14):
    d=D.date(2026,12,30)-D.timedelta(i); a=d-D.timedelta(2)
    for u in (f"https://thredds.met.no/thredds/fileServer/osisaf/met.no/ice/drift_lr/merged/{d:%Y/%m}/ice_drift_nh_polstere-625_multi-oi_{a:%Y%m%d}1200-{d:%Y%m%d}1200.nc",f"https://thredds.met.no/thredds/fileServer/osisaf/met.no/ice/drift_lr/merged/{d:%Y/%m}/ice_drift_nh_ease2-750_multi-oi_24h-{d:%Y%m%d}1200.nc",f"https://thredds.met.no/thredds/fileServer/osisaf/met.no/ice/drift_lr/merged/{d:%Y/%m}/ice_drift_nh_ease2-750_cdr-v1p0_24h-{d:%Y%m%d}1200.nc"):
        try: b=urllib.request.urlopen(u,timeout=60).read(); open("dr/"+u.split("/")[-1],"wb").write(b); print("ok",u.split("/")[-1],len(b))
        except Exception as e: print(d,str(e)[:60])
print(urllib.request.urlopen("https://thredds.met.no/thredds/catalog/osisaf/met.no/ice/drift_lr/merged/2026/12/catalog.html",timeout=60).read().decode()[:3000])
P
tar czf dr.csv dr; rm -rf dr
