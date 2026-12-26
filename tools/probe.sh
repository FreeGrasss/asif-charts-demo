pip install -q numpy pillow netCDF4 requests >/dev/null 2>&1
python3 - <<'P'
import requests,numpy as np,netCDF4
from PIL import Image
B="https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[(-2.0):60:(46.0)][(%s):60:(%s)]"
out=[]
for i,(a,b) in enumerate([("88.0","179.9"),("-180.0","-48.0")]):
    r=requests.get(B%(a,b),timeout=600); print(r.status_code,len(r.content)); open(f'e{i}.nc','wb').write(r.content)
    d=netCDF4.Dataset(f'e{i}.nc'); lo=np.array(d.variables[[k for k in d.variables if k.startswith('lon')][0]]); la=np.array(d.variables[[k for k in d.variables if k.startswith('lat')][0]]); z=np.array(d.variables['z'][:]).squeeze().astype(float); print(lo[0],lo[-1],la[0],la[-1],z.shape); out.append(z)
z=np.concatenate(out,1); print(z.shape,z.min(),z.max())
rgb=np.zeros(z.shape+(3,),np.uint8); rgb[...,0]=np.where(z>0,np.clip(1+z/25,1,255),0); rgb[...,1]=np.where(z<=0,np.clip(-z/2,0,255),0); rgb[...,2]=np.where(z<=0,np.clip(-z/40,0,255),0)
import os
os.makedirs(os.environ.get('OUT','.'),exist_ok=True)
Image.fromarray(rgb[::-1]).save('relief.png')
P
cp relief.png /tmp/relief.png
