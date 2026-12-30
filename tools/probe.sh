OUT=$PWD; pip install -q pillow numpy 2>&1 | tail -1; cd /tmp
cat > nasa.py <<'Q'
import json,urllib.request,urllib.parse,io
from PIL import Image,ImageDraw
import numpy as np
Qs=["sea ice floes","ice floes dark water","broken sea ice ocean","sea ice eddies greenland","sea ice swirls","ice edge ocean","marginal ice zone","icebergs open water","iceberg from above ocean","pancake ice","grease ice","new ice forming","open water between ice","melting sea ice","drifting sea ice","IceBridge sea ice open water","IceBridge iceberg","ICESCAPE ice ocean","Chukchi Sea ice","Fram Strait","East Greenland sea ice","Labrador sea ice","Baffin Bay ice","Beaufort Sea ice","Amundsen Sea ice","Bellingshausen Sea ice","Weddell Sea ice","iceberg space station","icebergs South Atlantic space station","sea ice space station","ice Sea of Okhotsk","Kamchatka sea ice","Hudson Bay ice","melange ice fjord","oceans melting greenland iceberg","brash ice"]
seen={}
for q in Qs:
    for pg in (1,2):
        try: r=json.loads(urllib.request.urlopen("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"q":q,"media_type":"image","page":pg,"page_size":60}),timeout=40).read())
        except Exception as e: break
        for it in r["collection"]["items"]:
            d=it["data"][0]; n=d["nasa_id"]
            if n in seen or not it.get("links"): continue
            t=(d.get("title","")+d.get("description","")).lower()
            if not ("ice" in t): continue
            seen[n]=(it["links"][0]["href"],d.get("title","")[:80],d.get("description","")[:220].replace("\n"," "),d.get("date_created","")[:10],d.get("photographer",""))
print(len(seen))
from concurrent.futures import ThreadPoolExecutor
def get(n):
    try: return n,Image.open(io.BytesIO(urllib.request.urlopen(seen[n][0].replace(" ","%20"),timeout=30).read())).convert("RGB")
    except Exception: return n,None
good=[]
with ThreadPoolExecutor(12) as ex:
    for n,im in ex.map(get,seen):
        if im is None or im.width<im.height*1.1: continue
        a=np.asarray(im.resize((90,60))).astype(float); m=a.mean(); L=a.mean(-1); dark=(L<75).mean(); light=(L>150).mean(); blue=a[...,2].mean()-a[...,0].mean()
        if dark>.35 and light>.03 and m<125 and blue>-4: good.append((n,im,dark))
print(len(good)); good=good[:240]
for s in range(0,len(good),48):
    o=Image.new("RGB",(6*330,8*232),"white"); x=ImageDraw.Draw(o)
    for i,(n,im,m) in enumerate(good[s:s+48]):
        t=im.copy(); t.thumbnail((324,206)); X,Y=i%6*330,i//6*232; o.paste(t,(X,Y)); x.text((X+2,Y+210),f"{s+i} {n[:44]}",fill="black")
    o.save(f"nasa_{s//48}.jpg",quality=80)
json.dump([[i,n,round(m,2),*seen[n]] for i,(n,im,m) in enumerate(good)],open("nasa.json","w"))
Q
python nasa.py; cp nasa_*.jpg nasa.json $OUT/
