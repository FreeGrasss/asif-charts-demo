pip install -q xarray netCDF4 pandas h5netcdf 2>&1 | tail -1
python3 - <<'P'
import urllib.request,json,re,gzip,io
import pandas as pd
def g(u,t=150):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"ASIF-Charts (forum.arctic-sea-ice.net companion site)"}),timeout=t).read()
    except Exception as e: print('NO',u[:170],repr(e)[:160])
for n in ["natlan1","natlan","natl1","natl","n_atl","atl_n","world2","world","natlan2"]:
    b=g(f"https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_{n}_sst_day.json")
    if b:
        try: d=json.loads(b); print(n,'json',[(x['name'],sum(v is not None for v in x['data'])) for x in d if x['name'] in('2025','2026')])
        except Exception: print(n,'html',len(b))
b=g("https://climatereanalyzer.org/clim/sst_daily/?dm_id=natlan1") or b""; print(set(re.findall(r'[\w./-]*json[\w./-]*',b.decode(errors='ignore'))), re.findall(r'value="([\w]+)"',b.decode(errors='ignore'))[:30])
S="https://argo-gdac-sandbox.s3.eu-west-3.amazonaws.com/"
b=g(S+"?prefix=pub/idx/&max-keys=60"); 
print(re.findall(r'<Key>(.*?)</Key><LastModified>(.*?)</LastModified>.*?<Size>(\d+)</Size>',(b or b'').decode()))
b=g(S+"?prefix=pub/&delimiter=/"); print(re.findall(r'<Prefix>(.*?)</Prefix>',(b or b'').decode()))
b=g("https://argo-gdac-sandbox.s3.eu-west-3.amazonaws.com/pub/idx/ar_index_global_prof.txt.gz")
if b:
    t=gzip.decompress(b).decode(); print(t[:900]); d=pd.read_csv(io.StringIO(t),comment='#'); print(len(d),d.date.max(),d.date_update.max())
P
