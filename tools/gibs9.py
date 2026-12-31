# NASA GIBS, VIIRS NOAA-20 in colour, 250 m, the squares round the iceberg, a picture a day
import urllib.request as U, io, math, datetime as dt, sys
from PIL import Image
from pyproj import Transformer
from concurrent.futures import ThreadPoolExecutor
x,y=Transformer.from_crs(4326,3031,always_xy=True).transform(99.6,-65.95); H=4194304; z=5; px=512; n=2**(z+1); res=2*H/(n*px); print("m a pixel",res,x,y)
cx=(x+H)/res; cy=(H-y)/res; half=360
def tile(d,layer,r,c):
    u=f"https://gibs.earthdata.nasa.gov/wmts/epsg3031/best/{layer}/default/{d}/250m/{z}/{r}/{c}.jpg"
    try: return Image.open(io.BytesIO(U.urlopen(U.Request(u,headers={"User-Agent":"ASIF-Charts/1.0"}),timeout=60).read())).convert("RGB")
    except Exception as e: print(d,layer,r,c,repr(e)[:80]); return None
import os; os.makedirs("vis",exist_ok=True)
def day(d,layer,tag):
    out=Image.new("RGB",(2*half,2*half)); x0,y0=int(cx-half),int(cy-half)
    for r in range(y0//px,(y0+2*half)//px+1):
        for c in range(x0//px,(x0+2*half)//px+1):
            t=tile(d,layer,r,c)
            if t: out.paste(t,(c*px-x0,r*px-y0))
    out.save(f"vis/{tag}_{d}.jpg",quality=88)
D=[(dt.date(2026,12,31)-dt.timedelta(days=i)).isoformat() for i in range(0,34)]
with ThreadPoolExecutor(4) as p: list(p.map(lambda d: day(d,"VIIRS_NOAA20_CorrectedReflectance_TrueColor","n20"),D))
