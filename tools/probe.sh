pip install -q numpy tifffile imagecodecs pandas openpyxl netCDF4 scipy xarray >/dev/null 2>&1
mkdir -p ../data/masks; cp ../tools/masks25.npz ../data/masks/
cat > cnt.py <<'P'
import io,re,csv,subprocess,numpy as np,tifffile,datetime as dt,json
R='https://noaadata.apps.nsidc.org/NOAA/G02135/'
def get(u):
    r=subprocess.run(['curl','-s','-f','-L','--max-time','120','-A','ASIF Charts (forum.arctic-sea-ice.net companion site)',u],capture_output=True); return r.stdout if r.returncode==0 else None
off={}
for r in csv.reader(io.StringIO(get(R+'north/daily/data/N_seaice_extent_daily_v4.0.csv').decode())):
    try: off[dt.date(int(r[0]),int(r[1]),int(r[2]))]=(float(r[3]),float(r[4]),r[5][:120])
    except ValueError: pass
M=np.load('../data/masks/masks25.npz'); A=M['cell'].astype(float); print('cell',A.shape,A.min(),A.max(),[k for k in M.files])
# our own true cell sizes, Hughes ellipsoid
E=.081816153; x,y=np.meshgrid(-3850000+12500+np.arange(304)*25000.,5850000-12500-np.arange(448)*25000.); T=lambda p:np.tan(np.pi/4-p/2)/((1-E*np.sin(p))/(1+E*np.sin(p)))**(E/2); m=lambda p:np.cos(p)/np.sqrt(1-(E*np.sin(p))**2); p0=np.radians(70); a=6378273.; r=np.hypot(x,y); t=r*T(p0)/(a*m(p0)); p=np.pi/2-2*np.arctan(t)
for _ in range(8): s=E*np.sin(p); p=np.pi/2-2*np.arctan(t*((1-s)/(1+s))**(E/2))
B=625/(r/(a*m(p)))**2/1000; print('area check',np.nanmax(np.abs(A-B)),A.sum(),B.sum())
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
days=[dt.date(*d) for d in ((1979,3,2),(1980,9,8),(1984,9,14),(1986,7,17),(1987,9,14),(1995,9,3),(2000,2,10),(2007,9,16),(2012,9,16),(2012,12,24),(2016,11,1),(2020,7,15),(2024,12,31),(2025,1,1),(2025,9,10),(2026,6,1),(2026,9,12),(2026,12,24))]
for d in days:
    n=f'N_{d:%Y%m%d}_concentration_v4.0.tif'; raw=get(f'{R}north/daily/geotiff/{d:%Y}/{d:%m}_{MON[d.month-1]}/{n}')
    if not raw: print(d,'no file',off.get(d)); continue
    q=tifffile.imread(io.BytesIO(raw)).astype(float); hole=(q>1000)&(q<2530); ice=(q>=150)&(q<=1000); miss=q==2550
    f=lambda S:((S[ice].sum()+S[hole].sum())/1000, (S[ice]*q[ice]/1000).sum()/1000, S[hole].sum()/1000)
    e=f(A); g=f(B); o=off.get(d); print(d,'official',o and o[:2],'ours ext %.3f area %.3f hole %.4f'%e,'true cells %.3f %.3f %.4f'%g,'diff',o and round(e[0]-o[0],3),round(g[0]-o[0],3) if o else '','codes',{int(v):int((q==v).sum()) for v in np.unique(q[q>1000])})
P
python3 cnt.py
