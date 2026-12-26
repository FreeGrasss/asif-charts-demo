pip install -q numpy netCDF4 scipy xarray tifffile imagecodecs >/dev/null 2>&1
mkdir -p ../data/masks ../scripts; cp ../tools/masks25.npz ../data/masks/; cp ../tools/o_masks.py ../scripts/masks.py; cp ../tools/o_masks_more.py ../scripts/masks_more.py
python3 - <<'P'
import sys,netCDF4,numpy as np,datetime as dt,subprocess; sys.path.insert(0,'../scripts')
import masks_more as mm
t=mm.get('https://noaadata.apps.nsidc.org/NOAA/G02186/masie_4km_allyears_extent_sqkm.csv','m.csv').read_text().split('\n'); print(t[1][:600]); own={l.split(',')[0].strip():[float(x) for x in l.split(',')[1:] if x.strip()] for l in t[2:] if l.strip()[:1]=='2'}
print(len(own),min(own),max(own))
E=.081816153
for y,ks in ((2026,(20,120,200,300,357)),(2012,(80,262)),(2008,(100,))):
    L=mm.listing('masie',y)
    for k in ks:
        D=str(dt.date(y,1,1)+dt.timedelta(k-1))
        if D not in L or f'{y}{k:03d}' not in own: continue
        f=mm.get(L[D],'m.nc'); z=netCDF4.Dataset(f)
        if k==20: print({v:(z[v].dimensions,{a:str(getattr(z[v],a))[:160] for a in z[v].ncattrs()}) for v in z.variables})
        v=np.asarray(z['sea_ice_extent'][:]).squeeze(); X,Y=np.meshgrid(np.array(z['x'][:],float),np.array(z['y'][:],float)); on=v==3; x,yy=X[on],Y[on]; out=[]
        for a,e in ((6378137.,.08181919),(6378273.,.081816153),(6371200.,0.)):
            T=lambda p:np.tan(np.pi/4-p/2)/((1-e*np.sin(p))/(1+e*np.sin(p)))**(e/2); m=lambda p:np.cos(p)/np.sqrt(1-(e*np.sin(p))**2); p0=np.radians(60); r=np.hypot(x,yy); tt=r*T(p0)/(a*m(p0)); p=np.pi/2-2*np.arctan(tt)
            for _ in range(6): s=e*np.sin(p); p=np.pi/2-2*np.arctan(tt*((1-s)/(1+s))**(e/2))
            out.append(round(float((16/(r/(a*m(p)))**2).sum())))
        print(D,'own',round(own[f'{y}{k:03d}'][0]),'sum regions',round(sum(own[f'{y}{k:03d}'][1:])),'ours',out)
P
