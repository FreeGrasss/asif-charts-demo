import urllib.request as U, json, numpy as np, datetime as dt, collections
import rasterio
from rasterio.warp import reproject, Resampling, transform
from rasterio.transform import from_origin
from PIL import Image
def g(u,d=None): return json.loads(U.urlopen(U.Request(u,data=d and json.dumps(d).encode(),headers={'User-Agent':'ASIF-Charts/1.0','Content-Type':'application/json'}),timeout=90).read())
tok=g('https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel1euwest/s1-grd')['token']
# Pine Island Bay and Thwaites, polar stereographic, 75 m
P=75; x,y=transform('EPSG:4326','EPSG:3031',[-104.5],[-74.75]); N=3200; T=from_origin(x[0]-N*P/2,y[0]+N*P/2,P,P); print('centre',x,y)
for name,a,b in (('now','2026-12-14','2026-12-27'),('before','2025-12-14','2025-12-28')):
    F=g('https://planetarycomputer.microsoft.com/api/stac/v1/search',{"collections":["sentinel-1-grd"],"bbox":[-111,-76,-98,-73.6],"datetime":f"{a}T00:00:00Z/{b}T23:59:59Z","limit":200})['features']
    O=collections.defaultdict(list)
    for f in F:
        if '_IW_' in f['id'] and 'hh' in f['assets']: O[(f['id'][:3],f['properties']['datetime'][:10],f['id'].split('_')[7])].append(f)
    best=None
    for k,L in O.items():
        out=np.zeros((N//8,N//8),np.float32); n=0
        full=[]
        for f in L:
            try:
                with rasterio.open(f['assets']['hh']['href']+'?'+tok) as s:
                    lv=s.overviews(1); d=8; z=s.read(1,out_shape=(s.height//d,s.width//d)).astype(np.float32); gc,crs=s.gcps
                    gc=[rasterio.control.GroundControlPoint(q.row/d,q.col/d,q.x,q.y) for q in gc]
                t=np.zeros((N,N),np.float32); reproject(z,t,gcps=gc,src_crs=crs,dst_transform=T,dst_crs='EPSG:3031',src_nodata=0,dst_nodata=0,resampling=Resampling.average if False else Resampling.bilinear); full.append(t)
            except Exception as e: print('NO',f['id'],repr(e)[:150])
        if not full: continue
        m=np.max(full,0); c=float((m>0).mean()); print(name,k,len(L),round(c,2),flush=True)
        if best is None or c>best[0]+.03: best=(c,k,m)
    c,k,m=best; db=20*np.log10(np.maximum(m,1)); ok=m>0; lo,hi=np.percentile(db[ok],[1,99.3]); im=(np.clip((db-lo)/(hi-lo),0,1)*254+1)*ok; print('BEST',name,k,c,lo,hi); Image.fromarray(im.astype(np.uint8)).save(f'pib_{name}.jpg',quality=88); print(L[0]['id'])
