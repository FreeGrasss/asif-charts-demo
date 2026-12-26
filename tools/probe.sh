pip install -q numpy h5py fsspec aiohttp requests h5netcdf >/dev/null 2>&1
python3 - <<'P'
import requests,re,datetime as dt,time
B="https://nomads.ncep.noaa.gov/pub/data/nccf/com/rtofs/prod/"
for k in range(3):
    d=(dt.datetime.utcnow()-dt.timedelta(days=k)).strftime("rtofs.%Y%m%d/"); r=requests.get(B+d,timeout=60); L=re.findall(r'href="([^"]*3dz[^"]*)".*?(\d\S*[GMK]?)\s*$',r.text,re.M)
    print(d,r.status_code,len(L)); 
    if L: break
for l in L: print(l)
import fsspec,h5py
u=[l[0] for l in L if '3zuio' in l[0] and 'daily' in l[0]]; print(u[:20])
if u:
    f=fsspec.open(B+d+u[0],block_size=2**20,cache_type="readahead").open(); print("size",f.size/1e9); t=time.time(); h=h5py.File(f)
    for k,v in h.items(): print(k,v.shape,v.chunks,v.dtype,v.compression,dict(v.attrs).get('units'))
    z=h['Depth'][:]; print(list(z)); print("open",time.time()-t); t=time.time(); a=h['u'][0,15]; print(a.shape,"level",time.time()-t); print(a[a<100].min(),a[a<100].max())
P
