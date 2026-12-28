pip install -q xarray netCDF4 pandas 2>&1 | tail -1
python3 - <<'P'
import urllib.request,json,time
def g(u,n=300,t=90):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"ASIF-Charts (forum.arctic-sea-ice.net companion site)"}),timeout=t); b=r.read(); print('OK',u[:150],len(b),b[:n]); return b
    except Exception as e: print('NO',u[:150],repr(e)[:200],getattr(e,'read',lambda:b'')()[:300])
for u in ["https://erddap.ifremer.fr/robots.txt","https://data-argo.ifremer.fr/robots.txt","https://usgodae.org/robots.txt","https://argovis-api.colorado.edu/","https://argo-gdac-sandbox.s3.eu-west-3.amazonaws.com/?prefix=pub/&delimiter=/&max-keys=50"]: g(u,900)
b=g("https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv?platform_number,time,latitude,longitude&time>=2026-12-18&time<2026-12-28&distinct()",200)
if b: open('pos.csv','wb').write(b)
import sys
b=g("https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_natlan1_sst_day.json",50)
if b:
    d=json.loads(b); 
    for x in d[-6:]: print(x['name'],sum(v is not None for v in x['data']))
P
grep -n "CR_NAMES\|^CR " ../scripts/ocean_enso.py; ls -la
