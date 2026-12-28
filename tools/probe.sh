cat > lb.py <<'P'
import urllib.request, io, datetime as dt, pathlib, time
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor
O=pathlib.Path("lb"); O.mkdir(exist_ok=True)
U="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={d}&BBOX=-67.2,-65.5,-64.2,-57.5&CRS=EPSG:4326&LAYERS=MODIS_{s}_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=640&HEIGHT=540"
def one(a):
    d,s=a
    for _ in range(3):
        try: return d,s,Image.open(io.BytesIO(urllib.request.urlopen(U.format(d=d,s=s),timeout=90).read())).convert("RGB")
        except Exception as e: err=e; time.sleep(4)
    print(d,s,err); return d,s,None
def sheet(n,L):
    with ThreadPoolExecutor(3) as p: R=[r for r in p.map(one,L) if r[2]]
    c=Image.new("RGB",(8*200,((len(R)+7)//8)*170))
    for i,(d,s,m) in enumerate(R):
        q=m.resize((198,167)); ImageDraw.Draw(q).text((3,3),f"{d} {s[0]}",fill="red"); c.paste(q,(i%8*200,i//8*170))
    c.save(O/f"{n}.jpg",quality=80); print(n,len(R))
D=dt.date
sheet("a",[(D(2002,1,20)+dt.timedelta(k),"Terra") for k in range(80)])
sheet("b",[(D(2021,12,25)+dt.timedelta(k),s) for k in range(0,40) for s in ("Terra","Aqua")])
sheet("c",[(D(y,2,1)+dt.timedelta(k),"Terra") for y in (2001,2003,2005,2012,2016,2026) for k in range(0,24,2)])
sheet("d",[(D(2024,1,25)+dt.timedelta(k),"Terra") for k in range(40)]+[(D(2026,2,1)+dt.timedelta(k),"Aqua") for k in range(0,24)])
P
timeout 480 python lb.py; tar czf lb.tar.json lb; ls -la lb
