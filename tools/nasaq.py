import urllib.request,urllib.parse,json,io,time
from PIL import Image,ImageDraw
Q=["arctic sea ice sunset","icescape sea ice","arctic ocean sea ice Healy","operation icebridge sea ice sun","iceberg greenland sunset","sea ice low sun","arctic sunrise space station ice","melt ponds arctic","icebreaker sea ice","Greenland icebergs fjord","polar bear sea ice NASA","midnight sun arctic","aurora earth ice space station","sea ice floes space station"]
seen={}
for q in Q:
    try:
        d=json.load(urllib.request.urlopen("https://images-api.nasa.gov/search?media_type=image&page_size=24&q="+urllib.parse.quote(q),timeout=60))
        for it in d["collection"]["items"]:
            a=it["data"][0]; k=a["nasa_id"]
            if k in seen or not it.get("links"): continue
            seen[k]=(a.get("title","")[:70],a.get("date_created","")[:10],(a.get("photographer") or a.get("secondary_creator") or "")[:40],it["links"][0]["href"])
    except Exception as e: print("E",q,e)
print(len(seen)); T=[]
for k,v in seen.items():
    try:
        im=Image.open(io.BytesIO(urllib.request.urlopen(urllib.parse.quote(v[3],safe=":/%~"),timeout=40).read())).convert("RGB")
        if im.width<im.height*1.2: continue
        im.thumbnail((300,200)); T.append((k,v,im))
    except Exception as e: pass
for s in range(0,len(T),56):
    S=Image.new("RGB",(8*304,7*216),"white"); D=ImageDraw.Draw(S)
    for i,(k,v,im) in enumerate(T[s:s+56]):
        x,y=i%8*304,i//8*216; S.paste(im,(x,y)); D.text((x+2,y+202),f"{s+i} {k[-34:]}",fill="black")
    S.save(f"nasa{s//56}.jpg",quality=80)
for i,(k,v,im) in enumerate(T): print(i,k,"|",*v[:3])
