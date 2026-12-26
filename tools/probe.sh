pip install -q netCDF4 numpy pillow scipy xarray requests >/dev/null 2>&1
mkdir -p ../scripts ../data/masks; for f in ../tools/x_*.py; do cp $f ../scripts/$(basename $f | sed 's/x_//'); done
cp ../tools/masks25.npz ../data/masks/
python3 - <<'P'
import sys,gzip,numpy as np,re; sys.path.insert(0,'../scripts')
import ice_maps,datetime as dt
for b in range(4):
    d=dt.date.today()-dt.timedelta(b); u=f"https://noaadata.apps.nsidc.org/NOAA/G02156/4km/{d:%Y}/ims{d:%Y%j}_00UTC_4km_v1.3.asc.gz"; r=ice_maps.fetch(u); print(u,None if r is None else (len(r),r[:4]))
    if r:
        try: t=gzip.decompress(r); L=t.split(b"\n"); print(len(t),len(L),{len(x.strip()) for x in L[40:50]},L[60][:20])
        except Exception as e: print(repr(e),r[:100])
P
python3 - <<'P'
import sys,numpy as np,re; sys.path.insert(0,'../scripts')
import masks,masks_more as mm,xarray as xr,netCDF4
# the climate record: the cells round the Pole
for u in (masks.FAST,masks.FINAL):
    n=sorted(masks.folder(u+'daily/2026/'))[-1]; f=masks.get(u+'daily/2026/'+n,'d.nc'); d=xr.open_dataset(f); c=d.cdr_seaice_conc.isel(time=0).values; x,y=np.meshgrid(-3850000+12500+np.arange(304)*25000,5850000-12500-np.arange(448)*25000); near=np.hypot(x,y)<160000
    print(n,'cells within 160 km of the Pole',near.sum(),'finite',np.isfinite(c[near]).sum(),'mean',np.nanmean(c[near]),'in a sea',(masks.MASKS['nsidc2023'][near]>0).sum(),'nan in all sea cells',(~np.isfinite(c[masks.MASKS['sea']])).sum(), list(d.data_vars)[:9])
for y in (1980,1986,1990,2010):
    n=[q for q in masks.folder(masks.FINAL+'aggregate/') if f'psn25_{y}' in q][-1]; f=masks.get(masks.FINAL+'aggregate/'+n,'y.nc'); d=xr.open_dataset(f); c=d.cdr_seaice_conc.isel(time=60).values
    R=np.hypot(x,y); print(y,[(r,int(np.isfinite(c[R<r]).sum()),int((R<r).sum()),round(float(np.nanmean(c[R<r])),3)) for r in (160e3,320e3,640e3)]); f.unlink()
# Bremen: what is missing north of 84, outside the last half degree
L=mm.listing('bremen',2026); ds=sorted(L); f=mm.get(L[ds[-1]],'b.nc'); G=mm.Grid('bremen',f)
xx=None
with netCDF4.Dataset(f) as d: X,Y=np.meshgrid(np.array(d['x'][:],float),np.array(d['y'][:],float))
r=np.hypot(X,Y).ravel()[G.pick]
for day in ds[::24]+ds[-5:]:
    f=mm.get(L[day],'b.nc'); v=G.read(f); ok=(v>=0)&(v<=1.001); g=(r<660e3)&~ok&~G.top; ring=(r<660e3)&ok
    print(day,'lost north of 84 (thousand km2)',round(G.size[g].sum(),1),'in the last half degree',round(G.size[G.top&~ok].sum(),1),'mean conc north of 84',round(float(v[ring].mean()),3),'other missing',round(G.size[(~ok)&(r>660e3)].sum()))
P
