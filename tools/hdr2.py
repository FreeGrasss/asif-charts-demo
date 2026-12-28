G="GSFC_20171208_Archive_"
import json,urllib.request,urllib.parse,io,base64
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
I=[G+x if x[0]=="e" else x for x in ["e001294","e001908","e000361","e001909","e001911","e001773","e000987","e001529","e001599","e001723","e000736","201007090001HQ","201007040004HQ","iss017e013842","iss027e013302","iss036e009405","iss040e064788","iss066e146457","iss030e119777","e001714"]]
def get(u,t=120): return urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u,safe=":/~%?=&+"),headers={"User-Agent":"ASIF-Charts (asif-charts.github.io)"}),timeout=t).read()
out={}
for i in I:
    try:
        L=[x["href"] for x in json.loads(get("https://images-api.nasa.gov/asset/"+i))["collection"]["items"]]; L=[x.replace("http://","https://") for x in L if x.lower().endswith((".jpg",".jpeg",".png"))]; u=next((x for x in L if "~orig" in x and not x.endswith(".png")),None) or next((x for x in L if "~large" in x),L[0])
        m=Image.open(io.BytesIO(get(u))).convert("RGB"); s=m.size; m.thumbnail((2000,2000)); b=io.BytesIO(); m.save(b,"JPEG",quality=84); d=json.loads(get("https://images-api.nasa.gov/search?"+urllib.parse.urlencode({"nasa_id":i})))["collection"]["items"][0]["data"][0]; out[i]=[base64.b64encode(b.getvalue()).decode(),d.get("title"),(d.get("description") or "")[:420]]; print(i,s,flush=True)
    except Exception as e: print(i,"ERR",e,flush=True)
json.dump(out,open("hdr2.tar.json","w"))
