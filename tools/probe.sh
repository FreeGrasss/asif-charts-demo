pip install -q numpy tifffile imagecodecs pandas openpyxl netCDF4 scipy xarray >/dev/null 2>&1
mkdir -p ../data/masks ../scripts; cp ../tools/masks25.npz ../data/masks/; for f in ../tools/x_*.py; do cp $f ../scripts/$(basename $f | sed 's/x_//'); done
cat > cnt.py <<'P'
import io,re,csv,subprocess,sys,numpy as np,tifffile,datetime as dt,netCDF4
sys.path.insert(0,'../scripts'); import masks_more as mm
R='https://noaadata.apps.nsidc.org/NOAA/G02135/'
def get(u):
    r=subprocess.run(['curl','-s','-f','-L','--max-time','120','-A','ASIF Charts (forum.arctic-sea-ice.net companion site)',u],capture_output=True); return r.stdout if r.returncode==0 else None
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
A=np.load('../data/masks/masks25.npz')['cell']
def day(d): r=get(f'{R}north/daily/geotiff/{d:%Y}/{d:%m}_{MON[d.month-1]}/N_{d:%Y%m%d}_concentration_v4.0.tif'); return tifffile.imread(io.BytesIO(r)).astype(float) if r else None
last=None; d=dt.date(2024,12,20)
while d<dt.date(2025,9,12):
    q=day(d); 
    if q is not None:
        h=round(A[q==2510].sum()/1000,4)
        if h!=last: print('hole',d,h); last=h
    d+=dt.timedelta(1 if d.day in(1,2,30,31) or d.month<3 else 3)
# files per year
for y in (1978,1985,1987,2000): 
    t=(get(f'{R}north/daily/geotiff/{y}/') or b'').decode(); print(y,re.findall(r'href="(\d\d_\w+)/"',t)[:12])
# MASIE: whole map against its own total
own={}
t=get('https://noaadata.apps.nsidc.org/NOAA/G02186/masie_4km_allyears_extent_sqkm.csv')
if t:
    for l in t.decode().split('\n'):
        c=l.split(',')
        if c[0].strip().isdigit(): own[c[0].strip()]=[x.strip() for x in c[1:]]
print('masie file',[l[:200] for l in (t or b'').decode().split('\n')[:2]])
for y,n in ((2026,(20,200,300,357)),(2012,(80,262))):
    L=mm.listing('masie',y)
    for k in n:
        D=str(dt.date(y,1,1)+dt.timedelta(k-1)); 
        if D not in L: continue
        f=mm.get(L[D],'m.nc')
        with netCDF4.Dataset(f) as z: v=np.asarray(z['sea_ice_extent'][:]).squeeze(); 
        o=own.get(f'{y}{k:03d}'); print('MASIE',D,'cells*16',round((v==3).sum()*16/1e6,4),'own',o and o[0], 'seas',o and o[1:19])
own={r[0]:float(r[1])/1e6 for r in csv.reader(open('more/bremen_extent.csv')) if r[0][:1] in '12'}
L=mm.listing('bremen',2026)
for D in ('2026-01-15','2026-03-10','2026-06-15','2026-09-10','2026-11-15','2026-12-20','2026-12-24'):
    f=mm.get(L[D],'b.nc')
    with netCDF4.Dataset(f) as z: v=np.ma.filled(z['z'][:].astype(float),np.nan); x,y=np.meshgrid(np.array(z['x'][:],float),np.array(z['y'][:],float))
    _,k,la=mm.seas_of(x,y,70,-45); c=39.0625/k**2/1000; top=(la>84)&np.isnan(v); u=np.where(top,100,v); i=u>=15; j=u>15; print('Bremen',D,'true cells %.3f'%(c[i].sum()/1000),'flat cells %.3f'%(i.sum()*39.0625/1e6),'own',own.get(D),'area',round(np.nansum(c[i]*u[i])/1e5,3))
P
python3 cnt.py
