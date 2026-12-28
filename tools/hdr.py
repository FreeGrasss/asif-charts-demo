import json,urllib.request,urllib.parse,io,base64,sys
from PIL import Image,ImageDraw
Q={"seaice":"IceBridge sea ice","leads":"Arctic sea ice lead IceBridge","melt":"melt ponds sea ice ICESCAPE","greenland":"IceBridge Greenland glacier","antarctica":"IceBridge Antarctica","iceberg":"iceberg IceBridge","hurricane":"hurricane eye space station","aurora":"aurora space station","storm":"thunderstorm clouds space station","fire":"wildfire smoke space station","atmos":"Earth limb atmosphere sunset space station","blue":"Blue Marble Earth Apollo 17","beringsea":"Bering Sea phytoplankton bloom","river":"Lena River delta","pacific":"Pacific Ocean clouds sunglint space station","moon":"Earthrise Artemis Orion Earth Moon"}
def get(u,t=60): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"ASIF-Charts (asif-charts.github.io)"}),timeout=t).read()
out={}; sheets={}
for k,q in Q.items():
    try: d=json.loads(get("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"q":q,"media_type":"image","page_size":40})))["collection"]["items"]
    except Exception as e: print(k,e); continue
    S=Image.new("RGB",(1500,20+4*175),"black"); D=ImageDraw.Draw(S); n=0; out[k]=[]
    for it in d:
        i=it["data"][0]; h=[l["href"] for l in it.get("links",[]) if l.get("render")=="image" or l["href"].endswith("jpg")]
        if not h: continue
        try: m=Image.open(io.BytesIO(get(next((x for x in h if "small" in x or "thumb" in x),h[-1]),30))).convert("RGB")
        except Exception as e: continue
        if m.width<m.height*1.05: continue
        m.thumbnail((300,170)); S.paste(m,((n%5)*300,20+(n//5)*175)); D.text(((n%5)*300+4,22+(n//5)*175),str(n),fill="yellow"); out[k].append([i["nasa_id"],i.get("title","")[:90],i.get("center"),i.get("date_created","")[:10],(i.get("photographer") or i.get("secondary_creator") or "")[:40]]); n+=1
        if n==20: break
    D.text((4,4),k,fill="white"); b=io.BytesIO(); S.save(b,"JPEG",quality=72); sheets[k]=base64.b64encode(b.getvalue()).decode(); print(k,n,flush=True)
json.dump({"out":out,"sheets":sheets},open("hdr.tar.json","w"))
