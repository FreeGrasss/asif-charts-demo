import urllib.request, io, re, datetime as D, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
G="https://gibs.earthdata.nasa.gov/wmts"
x=urllib.request.urlopen(f"{G}/epsg3413/best/1.0.0/WMTSCapabilities.xml",timeout=120).read().decode()
L=[]
for b in re.findall(r"<Layer>.*?</Layer>",x,re.S):
    n=re.search(r"<ows:Identifier>([^<]+)</ows:Identifier>",b)[1]
    if re.search(r"Bright|BandI|Band31|_I5|M15|Thermal|SurfaceTemp|Sea_Ice|Ice_Surface",n):
        s=re.search(r"<TileMatrixSet>([^<]+)<",b); f=re.search(r"<Format>([^<]+)<",b); d=re.search(r"<Default>([^<]+)<",b); c=re.search(r'xlink:href="([^"]+\.xml)"',b); L.append((n,s and s[1],f and f[1],d and d[1])); print(L[-1],c and c[1],flush=True)
def get(l,d,s,z,r,c,x):
    try: return Image.open(io.BytesIO(urllib.request.urlopen(f"{G}/epsg3413/best/{l}/default/{d}/{s}/{z}/{r}/{c}.{x}",timeout=40).read())).convert("RGBA")
    except Exception as e: return None
t=D.datetime.utcnow()
for n,s,f,_ in L:
    if not re.search(r"(VIIRS_(NOAA2\d|SNPP).*(BandI5|I5)|MODIS_(Aqua|Terra).*Band31).*(Night|Day)",n): continue
    x="png" if "png" in f else "jpg"
    for back in (1,2):
        d=f"{t-D.timedelta(days=back):%Y-%m-%d}"
        with ThreadPoolExecutor(8) as ex: R=list(ex.map(lambda q:get(n,d,s,1,q//4,q%4,x),range(16)))
        if not any(R): print(n,d,"nothing",flush=True); continue
        W=next(q for q in R if q).width; o=Image.new("RGBA",(4*W,4*W),(90,0,60,255))
        for q,r in enumerate(R):
            if r: o.alpha_composite(r,(q%4*W,q//4*W))
        a=np.asarray(o); print(n,s,d,"filled %.2f"%(1-((a[...,0]==90)&(a[...,2]==60)).mean()),flush=True); o.convert("RGB").resize((900,900)).save(f"k_{n}_{back}.jpg",quality=84)
        if back==1:
            z=3; res=8192/2**z*512
            for name,X,Y in (("fram",400e3,-300e3),("beaufort",-2300e3,900e3)):
                c,r=int((X+4194304)//res),int((4194304-Y)//res); o=Image.new("RGB",(1536,1024))
                for i in range(3):
                    for j in range(2):
                        q=get(n,d,s,z,r+j,c+i,x)
                        if q: o.paste(q.convert("RGB").resize((512,512)),(i*512,j*512))
                o.save(f"m_{name}_{n}.jpg",quality=86)
