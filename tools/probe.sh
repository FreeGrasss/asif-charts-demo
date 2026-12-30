date -u; pip install -q pillow numpy scipy tifffile opencv-python-headless imagecodecs netCDF4 pyproj 2>&1 | tail -1; OUT=$PWD; git clone -q --depth 1 https://github.com/FreeGrasss/asif-globe /tmp/ag; cd /tmp/ag
cat > /tmp/ag/t.py <<'Q'
import icemove as I, datetime as D, numpy as np, pyproj
now=D.datetime.now(D.timezone.utc).replace(tzinfo=None); L=I.files("n",now); print(len(L),L[0],L[-1],[d for d in L if "20261010"<=d<="20261122"])
P=pyproj.Proj("+proj=stere +lat_0=90 +lat_ts=70 +lon_0=-45 +a=6378273 +b=6356889.449 +units=km")
def at(lo,la): x,y=P(lo,la); return int((I.Y0["n"]-y)/3.125-.5), int((x-I.X0["n"])/3.125-.5)
S={"Superior":(-88,47.8),"Michigan":(-87,43.8),"Huron":(-82.5,44.8),"Hudson":(-85,59),"Pole":(0,89)}
def show(d,t=""):
    a=I.read("n",d); print(d,t,{k:(lambda j,i:(a[max(0,j-8):j+8,i-8:i+8].min(),a[j-8:j+8,i-8:i+8].max(),round(float(np.median(a[j-8:j+8,i-8:i+8])))))(*at(*v)) for k,v in S.items()},flush=True)
for d in ("20261010","20261016","20261017","20261018","20261118","20261119","20261207","20261209"): 
    if d in L: show(d,"AWI")
g=I.holes("n",L); print(g, len(I.holes.made))
for d in g[:5]+g[18:22]: show(d,"Bremen")
Q
timeout 900 python t.py 2>&1 | tail -30
cd /tmp; cat > nasa.py <<'Q'
import json,urllib.request,urllib.parse,io
from PIL import Image,ImageDraw
import numpy as np
Qs=["arctic sea ice sunset","sea ice low sun icebridge","sea ice night","icebreaker healy ice evening","aurora ice arctic","northern lights space station","moon over sea ice","iceberg greenland sunset","arctic ocean twilight","polar night","sea ice beaufort icebridge","fram strait ice","chukchi sea ice icescape","leads sea ice icebridge","noctilucent clouds space station","earth limb arctic night","aurora borealis canada space station","greenland fjord ice dark","sea ice floes aerial","thule greenland sunset"]
seen={}
for q in Qs:
    for pg in (1,2):
        try: r=json.loads(urllib.request.urlopen("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"q":q,"media_type":"image","page":pg,"page_size":60}),timeout=40).read())
        except Exception as e: print(q,e); break
        for it in r["collection"]["items"]:
            d=it["data"][0]; n=d["nasa_id"]
            if n in seen or not it.get("links"): continue
            seen[n]=(it["links"][0]["href"],d.get("title","")[:70],d.get("description","")[:160].replace("\n"," "),d.get("date_created","")[:10])
print(len(seen))
from concurrent.futures import ThreadPoolExecutor
def get(n):
    try:
        im=Image.open(io.BytesIO(urllib.request.urlopen(seen[n][0].replace(" ","%20"),timeout=30).read())).convert("RGB"); return n,im
    except Exception: return n,None
good=[]
with ThreadPoolExecutor(12) as ex:
    for n,im in ex.map(get,seen):
        if im is None or im.width<im.height*1.15: continue
        a=np.asarray(im.resize((90,60))).astype(float); m=a.mean(); 
        if 22<m<105 and a.std()>18: good.append((n,im,m))
print(len(good)); good=good[:240]
for s in range(0,len(good),60):
    o=Image.new("RGB",(6*330,10*232),"white"); x=ImageDraw.Draw(o)
    for i,(n,im,m) in enumerate(good[s:s+60]):
        t=im.copy(); t.thumbnail((324,206)); X,Y=i%6*330,i//6*232; o.paste(t,(X,Y)); x.text((X+2,Y+210),f"{s+i} {n[:44]}",fill="black")
    o.save(f"nasa_{s//60}.jpg",quality=80)
json.dump([[i,n,round(m),*seen[n]] for i,(n,im,m) in enumerate(good)],open("nasa.json","w"))
Q
python nasa.py; cp nasa_*.jpg nasa.json $OUT/; ls -la $OUT
