pip install -q netCDF4 numpy pillow scipy xarray requests matplotlib pandas >/dev/null 2>&1
mkdir -p ../scripts ../data/masks maps; cp ../tools/masks25.npz ../data/masks/; for f in ../tools/x_*.py; do cp $f ../scripts/$(basename $f | sed 's/x_//'); done; cp ../tools/land-*.webp ../data/
sed -i 's/except Exception: t = \[\]/except Exception as e: t = []; print("try", d, repr(e)[:200])/' ../scripts/own_maps.py
python3 - <<'P'
import sys,numpy as np,re; sys.path.insert(0,'../scripts')
try:
    import own_maps as o,time
    from PIL import Image
    for h in ('Arctic','Antarctica'): t=time.time(); o.sharp(h,{}); print(round(time.time()-t),'s'); Image.open(f'maps/Sharp ice {h}.webp').save(f'new_{h}.png')
except Exception as e: import traceback; traceback.print_exc()
import masks,masks_more as mm,xarray as xr
x,yy=np.meshgrid(-3850000+12500+np.arange(304)*25000,5850000-12500-np.arange(448)*25000); R=np.hypot(x,yy)
F=masks.folder(masks.FINAL+'aggregate/')
for y in (1979,1984,1986,1988,1995,2007,2015,2025):
    n=[q for q in F if q.startswith(f'sic_psn25_{y}0')][-1]; f=masks.get(masks.FINAL+'aggregate/'+n,'y.nc'); d=xr.open_dataset(f); v=d.cdr_seaice_conc
    for T in (45,258): c=v.isel(time=T).values; print(n,str(d.time.values[T])[:10],[(int(r/1000),f'{int(np.isfinite(c[R<r]).sum())}/{int((R<r).sum())}',round(float(np.nanmean(c[R<r])),3)) for r in (160e3,320e3,640e3)],'last ring',round(float(np.nanmean(c[(R>640e3)&(R<760e3)])),3),flush=True)
    d.close(); f.unlink()
G=None; L=mm.listing('bremen',2026)
for day in sorted(L)[-4:]:
    f=mm.get(L[day],'b.nc'); v=mm.one('bremen',f); print(day,'Bremen',sum(v['nsidc2023'][::2]),sum(v['nsidc2023'][1::2]))
P
