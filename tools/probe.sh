pip install -q numpy netCDF4 scipy xarray tifffile imagecodecs >/dev/null 2>&1
mkdir -p ../data/masks ../scripts; cp ../tools/masks25.npz ../data/masks/; cp ../tools/o_masks.py ../scripts/masks.py; cp ../tools/o_masks_more.py ../scripts/masks_more.py
cat > m1.py <<'P'
import sys,netCDF4,numpy as np; f,D,o,o2=sys.argv[1:]
z=netCDF4.Dataset(f); v=np.asarray(z['sea_ice_extent'][:]).squeeze(); X,Y=np.meshgrid(np.array(z['x'][:],float),np.array(z['y'][:],float)); on=v==3; r=np.hypot(X[on],Y[on]); a,e=6378137.,.08181919
T=lambda p:np.tan(np.pi/4-p/2)/((1-e*np.sin(p))/(1+e*np.sin(p)))**(e/2); m=lambda p:np.cos(p)/np.sqrt(1-(e*np.sin(p))**2); p0=np.radians(60); tt=r*T(p0)/(a*m(p0)); p=np.pi/2-2*np.arctan(tt)
for _ in range(6): s=e*np.sin(p); p=np.pi/2-2*np.arctan(tt*((1-s)/(1+s))**(e/2))
w=(16/(r/(a*m(p)))**2).sum(); print(D,'own',o,'ours',round(w),'%.2f%%'%(100*(w/float(o)-1)),flush=True)
P
python3 - <<'P'
import sys,datetime as dt,subprocess; sys.path.insert(0,'../scripts')
import masks_more as mm
t=mm.get('https://noaadata.apps.nsidc.org/NOAA/G02186/masie_4km_allyears_extent_sqkm.csv','m.csv').read_text(); open('masie_all.csv','w').write(t); own={l.split(',')[0].strip():l.split(',')[1:3] for l in t.split('\n')[2:] if l.strip()[:1]=='2'}
for y in (2006,2009,2012,2015,2018,2021,2024,2026):
    L=mm.listing('masie',y)
    for k in (30,110,175,258,320):
        D=str(dt.date(y,1,1)+dt.timedelta(k-1)); q=f'{y}{k:03d}'
        if D in L and q in own: f=mm.get(L[D],q+'.nc'); subprocess.run([sys.executable,'m1.py',str(f),D,own[q][0],'0'])
P
