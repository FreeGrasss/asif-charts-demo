"""Fetches the pictures for the wide land map (the whole map of NSIDC, 6.25 km) that polar_land.py needs, in the test lane: Next_w.png and height_w.png"""
import subprocess,numpy as np,netCDF4 as nc
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
X0,Y0,X1,Y1,D=-3850000,-4700000,3750000,5850000,6250; E=.0818191908
def get(u,f): r=subprocess.run(['curl','-sS','-g','-L','--retry','3','--max-time','900','-w','%{http_code} %{size_download}','-o',f,u],capture_output=True,text=True); print(f,r.stdout,r.stderr[:200],flush=True)
w,k=(X1-X0)//D,(Y1-Y0)//D; S=3; x,y=np.meshgrid(X0+(np.arange(w*S)+.5)*D/S,Y1-(np.arange(k*S)+.5)*D/S)
p0=np.radians(70); T=lambda p:np.tan(np.pi/4-p/2)/((1-E*np.sin(p))/(1+E*np.sin(p)))**(E/2); m=np.cos(p0)/np.sqrt(1-(E*np.sin(p0))**2); t=np.hypot(x,y)*T(p0)/(6378137*m); p=np.pi/2-2*np.arctan(t)
for _ in range(6): s=E*np.sin(p); p=np.pi/2-2*np.arctan(t*((1-s)/(1+s))**(E/2))
la=np.degrees(p); lo=(np.degrees(np.arctan2(x,-y))-45+540)%360-180; print('lat',la.min(),la.max())
P=[]      # the photo, eight pieces of 45 degrees, 40 pixels a degree
for i in range(8):
    a=-180+45*i; get(f"https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=BlueMarble_NextGeneration&CRS=EPSG:4326&BBOX=25,{a},90,{a+45}&WIDTH=1800&HEIGHT=2600&FORMAT=image/jpeg&STYLES=",f'p{i}.jpg'); P.append(np.asarray(Image.open(f'p{i}.jpg').convert('RGB')))
P=np.concatenate(P,1); c=P[np.clip(((90-la)*40).astype(int),0,2599),((lo+180)*40).astype(int)%14400].reshape(k,S,w,S,3).mean((1,3)); Image.fromarray(np.round(c).astype(np.uint8)).save('Next_w.png')
get("https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[(25):5:(89.99)][(-179.99):5:(179.99)]",'zw.nc')
q=nc.Dataset('zw.nc'); lat,lon=(np.array(q[[v for v in q.variables if v.startswith(n)][0]][:]) for n in ('lat','lon')); z=np.ma.filled(q['z'][:],0).astype(np.float32); v=z[np.clip(np.round((la-lat[0])/(lat[1]-lat[0])).astype(int),0,len(lat)-1),np.clip(np.round((lo-lon[0])/(lon[1]-lon[0])).astype(int),0,len(lon)-1)].reshape(k,S,w,S).mean((1,3))
u=np.clip(np.round(v+12000),0,65535).astype(np.uint16); Image.fromarray(np.dstack([u>>8,u&255,u*0]).astype(np.uint8)).save('height_w.png'); print(c.shape,v.min(),v.max())
