import json,urllib.request,urllib.parse,io,sys
from PIL import Image,ImageDraw
import numpy as np
from concurrent.futures import ThreadPoolExecutor
Qs=[("operation icebridge",8),("icebridge",8),("sea ice",10),("arctic ocean",5),("new ice",3),("nilas",1),("frazil ice",2),("grease ice",2),("thin ice sea",3),("refrozen lead",2),("lead sea ice",3),("arctic ice",5),("antarctic sea ice",5),("ICESCAPE",4),("Healy",3),("polynya",2),("ice crystals sea",2),("melt pond",3),("glacier ice water",3),("iceberg",6),("frozen ocean",3),("DC-8 antarctica",3),("P-3B greenland",3),("ice floe",3)]
seen={}
def ask(a):
    q,pg=a
    try: return json.loads(urllib.request.urlopen("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"q":q,"media_type":"image","page":pg,"page_size":100}),timeout=50).read())["collection"]["items"]
    except Exception: return []
with ThreadPoolExecutor(8) as ex:
    for L in ex.map(ask,[(q,p) for q,n in Qs for p in range(1,n+1)]):
        for it in L:
            d=it["data"][0]; n=d["nasa_id"]; t=(d.get("title","")+" "+d.get("description","")).lower()
            if n in seen or not it.get("links") or not any(k in t for k in (" ice","ice ","iceberg","polynya","frozen")): continue
            if n.startswith("PIA") and any(k in t for k in ("mars","saturn","jupiter","pluto","europa","ceres","moon","enceladus","mercury")): continue
            seen[n]=(it["links"][0]["href"],d.get("title","")[:80],d.get("description","")[:300].replace("\n"," "),d.get("date_created","")[:10],d.get("photographer",""))
print(len(seen))
def get(n):
    try: return n,Image.open(io.BytesIO(urllib.request.urlopen(seen[n][0].replace(" ","%20"),timeout=30).read())).convert("RGB")
    except Exception: return n,None
good=[]
with ThreadPoolExecutor(16) as ex:
    for n,im in ex.map(get,seen):
        if im is None or im.width<im.height*1.1: continue
        a=np.asarray(im.resize((90,60))).astype(float); L=a.mean(-1); sat=(a.max(-1)-a.min(-1)); warm=(a[...,0]>a[...,2]+18).mean()
        if 25<L.mean()<112 and warm<.12 and L.std()>10 and (L<8).mean()<.3: good.append((n,im,L.mean()))
good.sort(key=lambda g:g[2]); print(len(good)); good=good[:300]
for s in range(0,len(good),60):
    o=Image.new("RGB",(6*330,10*232),"white"); x=ImageDraw.Draw(o)
    for i,(n,im,m) in enumerate(good[s:s+60]):
        t=im.copy(); t.thumbnail((324,206)); X,Y=i%6*330,i//6*232; o.paste(t,(X,Y)); x.text((X+2,Y+210),f"{s+i} {n[:44]}",fill="black")
    o.save(f"nasa_{s//60}.jpg",quality=80)
json.dump([[i,n,round(m,2),*seen[n]] for i,(n,im,m) in enumerate(good)],open("nasa.json","w"))
