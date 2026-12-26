pip install -q netCDF4 numpy pillow >/dev/null 2>&1
cat > r.py <<'P'
import subprocess,numpy as np,netCDF4 as nc
from PIL import Image
B={'n':(-3200000,-3900000,2500000,2700000,3413),'s':(-3300000,-3350000,3500000,3650000,3031)}
def get(u,f): 
    r=subprocess.run(['curl','-sS','-g','-L','--max-time','900','-w','%{http_code} %{content_type} %{size_download}','-o',f,u],capture_output=True,text=True); print(f,r.stdout,r.stderr[:200],flush=True)
for h,(a,b,c,d,e) in B.items():
    w,k=round((c-a)/3125),round((d-b)/3125)
    for L in ('BlueMarble_NextGeneration','BlueMarble_ShadedRelief'):
        f=f'{L[11:15]}_{h}.png'; get(f"https://gibs.earthdata.nasa.gov/wms/epsg{e}/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS={L}&CRS=EPSG:{e}&BBOX={a},{b},{c},{d}&WIDTH={w*2}&HEIGHT={k*2}&FORMAT=image/jpeg&STYLES=",f+'.jpg')
        try: i=Image.open(f+'.jpg').convert('RGB'); print(i.size,np.asarray(i).mean()); i.resize((w,k),Image.LANCZOS).save(f)
        except Exception as x: print(x,open(f+'.jpg','rb').read()[:300])
E=.0818191908
for h,(a,b,c,d,e) in B.items():
    get(f"https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[({38 if h=='n' else -89.99}):4:({89.99 if h=='n' else -47})][(-179.99):4:(179.99)]",f'z{h}.nc')
    q=nc.Dataset(f'z{h}.nc'); lat,lon=(np.array(q[[k for k in q.variables if k.startswith(n)][0]][:]) for n in ('lat','lon'))
    w,k=round((c-a)/3125),round((d-b)/3125); x,y=np.meshgrid(a+(np.arange(w*2)+.5)*1562.5,d-(np.arange(k*2)+.5)*1562.5)
    p0=np.radians(70 if h=='n' else 71); T=lambda p:np.tan(np.pi/4-p/2)/((1-E*np.sin(p))/(1+E*np.sin(p)))**(E/2); m=np.cos(p0)/np.sqrt(1-(E*np.sin(p0))**2); t=np.hypot(x,y)*T(p0)/(6378137*m); p=np.pi/2-2*np.arctan(t)
    for _ in range(6): s=E*np.sin(p); p=np.pi/2-2*np.arctan(t*((1-s)/(1+s))**(E/2))
    la=np.degrees(p); lo=np.degrees(np.arctan2(x,-y))-45 if h=='n' else np.degrees(np.arctan2(x,y)); la=la if h=='n' else -la; lo=(lo+540)%360-180
    z=np.ma.filled(q['z'][:],0).astype(np.float32); v=z[np.clip(np.round((la-lat[0])/(lat[1]-lat[0])).astype(int),0,len(lat)-1),np.clip(np.round((lo-lon[0])/(lon[1]-lon[0])).astype(int),0,len(lon)-1)].reshape(k,2,w,2).mean((1,3)); print(h,v.min(),v.max())
    u=np.clip(np.round(v+12000),0,65535).astype(np.uint16); Image.fromarray(np.dstack([u>>8,u&255,u*0]).astype(np.uint8)).save(f'height_{h}.png')
P
python3 r.py; rm -f *.nc *.jpg; ls -la *.png
