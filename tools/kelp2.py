import requests,numpy as np,rasterio
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds
from PIL import Image,ImageDraw
W,S,E,N=-117.345,32.615,-117.195,32.895; H=1200; WD=int(H*(E-W)/(N-S)*np.cos(np.radians(32.75)))
ids="S2A_11SMS_20170421_0 S2A_11SMS_20200505_1 S2A_11SMS_20230629_0 S2C_11SMS_20250519_0 S2B_11SMS_20250723_0 S2C_11SMS_20260417_0 S2A_11SMS_20260429_1 S2C_11SMS_20260514_0 S2A_11SMS_20260625_0 S2A_11SMS_20260715_0 S2B_11SMS_20260718_0 S2C_11SMS_20260802_0 S2A_11SMS_20260817_1 S2C_11SMS_20260825_0 S2C_11SMS_20260901_0 S2B_11SMS_20260926_0 S2C_11SMS_20261014_0 S2B_11SMS_20261026_0 S2A_11SMS_20261112_0 S2B_11SMS_20261205_0".split(); ims=[]
from rasterio.transform import from_bounds as fb
for i in ids:
    try:
        j=requests.get(f"https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/{i}_L2A",timeout=60).json(); A=j["assets"]; P=[]
        off=0 if j["properties"].get("earthsearch:boa_offset_applied") else 0
        for b in ("nir","red","green","blue"):
            with rasterio.open(A[b]["href"]) as d, WarpedVRT(d,crs="EPSG:4326",transform=fb(W,S,E,N,WD,H),width=WD,height=H,resampling=rasterio.enums.Resampling.bilinear) as v: P.append(v.read(1).astype(np.float32)/1e4)
        nir,r,g,b=P; k=nir-r; sea=nir<.12; print(i,j["properties"].get("earthsearch:boa_offset_applied"),j["properties"].get("s2:processing_baseline"),[round(float(np.percentile(x,50)),3) for x in P])
        rgb=np.dstack([nir*2.6,g*6,b*6]) ; rgb=np.clip(rgb,0,1)**.7; im=Image.fromarray((rgb*255).astype(np.uint8)); np.savez_compressed(f"k_{i[10:18]}.npz",a=(np.clip(np.dstack(P),0,1)*1e4).astype(np.uint16)); im.save(f"k_{i[10:18]}.jpg",quality=88); ims.append((i[10:18],im))
    except Exception as e: print(i,repr(e)[:200])
w,h=ims[0][1].size; w2,h2=w//2,h//2; M=Image.new("RGB",(w2*7,(h2+14)*3)); D=ImageDraw.Draw(M)
for n,(t,im) in enumerate(ims): x,y=n%7*w2,n//7*(h2+14); M.paste(im.resize((w2,h2)),(x,y+14)); D.text((x+3,y),t,fill="white")
M.save("kelp.jpg",quality=88)
