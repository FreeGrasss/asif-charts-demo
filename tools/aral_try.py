import urllib.request,io,base64,json
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
B=(57.6,47.2,62.2,43.2)
def g(a):
    y,m,d,s=a
    try: return a,urllib.request.urlopen(f"https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={y}-{m:02d}-{d:02d}&BBOX={B[3]},{B[0]},{B[1]},{B[2]}&CRS=EPSG:4326&LAYERS=MODIS_{s}_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=276&HEIGHT=240",timeout=90).read()
    except Exception as e: return a,None
L=[(y,m,d,"Terra") for y in range(2000,2027) for m,d in ((8,4),(8,10),(8,16),(8,21),(8,26),(9,2))]
S=Image.new("RGB",(6*140+40,27*122)); D=ImageDraw.Draw(S)
with ThreadPoolExecutor(4) as p:
    for i,(a,b) in enumerate(p.map(g,L)):
        r,c=divmod(i,6); D.text((2,r*122+50),str(a[0]),fill="yellow")
        if b: m=Image.open(io.BytesIO(b)).convert("RGB").resize((138,120)); S.paste(m,(40+c*140,r*122))
b=io.BytesIO(); S.save(b,"JPEG",quality=80); json.dump(base64.b64encode(b.getvalue()).decode(),open("aral.tar.json","w")); print("aral ok")
