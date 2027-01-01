"""The pictures for the Earth under the globe (tools/atlas/earth.py): NASA Blue Marble and NOAA ETOPO, whole world, 5400 x 2700"""
import subprocess,numpy as np,netCDF4 as nc
from PIL import Image
def get(u,f): r=subprocess.run(['curl','-sS','-g','-L','--retry','3','--max-time','900','-w','%{http_code} %{size_download}','-o',f,u],capture_output=True,text=True); print(f,r.stdout,r.stderr[:200],flush=True)
P=[]
for i in range(4):
    a=-180+90*i; get(f"https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=BlueMarble_NextGeneration&CRS=EPSG:4326&BBOX=-90,{a},90,{a+90}&WIDTH=2700&HEIGHT=5400&FORMAT=image/jpeg&STYLES=",f'e{i}.jpg'); P.append(np.asarray(Image.open(f'e{i}.jpg').convert('RGB')))
c=np.concatenate(P,1); Image.fromarray(c).resize((5400,2700),Image.BOX).save('earth_photo.png')
get("https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[(-89.99):8:(89.99)][(-179.99):8:(179.99)]",'zw.nc')
q=nc.Dataset('zw.nc'); z=np.ma.filled(q['z'][:],0).astype(np.float32)[::-1]; print(z.shape)
from scipy.ndimage import zoom
v=np.asarray(Image.fromarray(z).resize((5400,2700),Image.BOX)); u=np.clip(np.round(v+12000),0,65535).astype(np.uint16); Image.fromarray(np.dstack([u>>8,u&255,u*0]).astype(np.uint8)).save('earth_height.png')
