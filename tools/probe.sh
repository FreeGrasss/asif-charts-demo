pip install -q netCDF4 numpy requests eccodes pillow >/dev/null 2>&1
curl -s https://ftp.cpc.ncep.noaa.gov/godas/pentad/1997/godas.P.19970105.grb.inv | awk 'NR%20==1||NR>198' ; curl -s https://www.ncei.noaa.gov/data/outgoing-longwave-radiation-daily/access/ | grep -o 'href="olr[^"]*199[678]0101[^"]*\|href="olr[^"]*202[56]0101[^"]*'
timeout 2400 python3 ../tools/elnino_film.py --all
python3 - <<'P'
from PIL import Image,glob
P
python3 -c "
import glob
from PIL import Image
for f in glob.glob('climate/elnino/film-*.webp'): Image.open(f).save(f[:-5]+'.png')"
python3 - <<'P'
import requests,numpy as np,netCDF4
from PIL import Image
B="https://coastwatch.pfeg.noaa.gov/erddap/griddap/ETOPO_2022_v1_15s.nc?z[(-37.0):60:(46.0)][(%s):60:(%s)]"; out=[]
for i,(a,b) in enumerate([("88.0","179.9"),("-180.0","-48.0")]):
    r=requests.get(B%(a,b),timeout=600); open(f'e{i}.nc','wb').write(r.content); d=netCDF4.Dataset(f'e{i}.nc'); out.append(np.array(d.variables['z'][:]).squeeze().astype(float))
z=np.concatenate(out,1); print(z.shape); rgb=np.zeros(z.shape+(3,),np.uint8); rgb[...,0]=np.where(z>0,np.clip(1+z/25,1,255),0); rgb[...,1]=np.where(z<=0,np.clip(-z/2,0,255),0); rgb[...,2]=np.where(z<=0,np.clip(-z/40,0,255),0); Image.fromarray(rgb[::-1]).save('relief.png')
P
