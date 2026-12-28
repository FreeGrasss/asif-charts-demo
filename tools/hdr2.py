import json,urllib.request,urllib.parse,io,base64
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
I=["201007040006HQ","GSFC_20171208_Archive_e001514","GSFC_20171208_Archive_e001612","GSFC_20171208_Archive_e000909","GSFC_20171208_Archive_e001754","GSFC_20171208_Archive_e000502","iss007e14883","GSFC_20171208_Archive_e001527","iss028e007274","iss023e057948","art002e016299","iss073e0420604","iss043e059141","iss031e035310","GSFC_20171208_Archive_e001755","GSFC_20171208_Archive_e001294","GSFC_20171208_Archive_e001908","iss074e0573450","GSFC_20171208_Archive_e000948"]
def get(u,t=120): return urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u,safe=":/~%?=&+"),headers={"User-Agent":"ASIF-Charts (asif-charts.github.io)"}),timeout=t).read()
out={}
for i in I:
    try:
        L=[x["href"] for x in json.loads(get("https://images-api.nasa.gov/asset/"+i))["collection"]["items"]]; L=[x.replace("http://","https://") for x in L if x.lower().endswith((".jpg",".jpeg",".png"))]; u=next((x for x in L if "~orig" in x and not x.endswith(".png")),None) or next((x for x in L if "~large" in x),L[0])
        m=Image.open(io.BytesIO(get(u))).convert("RGB"); s=m.size; m.thumbnail((2000,2000)); b=io.BytesIO(); m.save(b,"JPEG",quality=84); d=json.loads(get("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"nasa_id":i})))["collection"]["items"][0]["data"][0]; out[i]=[base64.b64encode(b.getvalue()).decode(),d.get("title"),(d.get("description") or "")[:420]]; print(i,s,flush=True)
    except Exception as e: print(i,"ERR",e,flush=True)
json.dump(out,open("hdr2.tar.json","w"))
