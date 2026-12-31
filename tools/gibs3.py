import urllib.request, io, re, json, datetime as D
from PIL import Image
G="https://gibs.earthdata.nasa.gov/wmts"
x=urllib.request.urlopen(f"{G}/epsg3413/best/1.0.0/WMTSCapabilities.xml",timeout=120).read().decode(); out={}
for b in re.findall(r"<Layer>.*?</Layer>",x,re.S):
    n=re.search(r"<ows:Identifier>([^<]+)</ows:Identifier>",b)[1]
    if n in("VIIRS_NOAA20_Brightness_Temp_BandI5_Night","VIIRS_NOAA20_Brightness_Temp_BandI5_Day"):
        print(n,re.findall(r'href="([^"]+)"',b)); c=None
        for u in [q for q in re.findall(r'href="([^"]+)"',b) if "olormap" in q]+[f"https://gibs.earthdata.nasa.gov/colormaps/v1.3/{q}.xml" for q in (n,"VIIRS_Brightness_Temp_BandI5_Night","VIIRS_Brightness_Temp_BandI5","VIIRS_Brightness_Temp_Band_I5","MODIS_Brightness_Temp_Band31_Night","MODIS_Aqua_Brightness_Temp_Band31_Night")]:
            try: c=urllib.request.urlopen(u,timeout=60).read().decode(); print("map",u); break
            except Exception as e: print(u,repr(e)[:50])
        if c: out[n]=[(tuple(map(int,q[0].split(","))),q[1]) for q in re.findall(r'rgb="([\d,]+)"[^>]*?value="([^"]+)"',c)]; print(len(out[n]),out[n][:2],out[n][-2:],c[:900])
json.dump(out,open("cmap.json","w"))
t=D.datetime.now(D.timezone.utc)-D.timedelta(days=1); d=f"{t:%Y-%m-%d}"; l="VIIRS_NOAA20_Brightness_Temp_BandI5_Night"
for name,X,Y in (("fram",400e3,-300e3),("beaufort",-1700e3,500e3),("kara",1300e3,300e3)):
    for z in (3,4):
        res=8192/2**z*512; c,r=int((X+4194304)//res),int((4194304-Y)//res); o=Image.new("RGB",(1536,1024))
        for i in range(3):
            for j in range(2):
                try: q=Image.open(io.BytesIO(urllib.request.urlopen(f"{G}/epsg3413/best/{l}/default/{d}/250m/{z}/{r+j}/{c+i}.png",timeout=40).read())); o.paste(q.convert("RGB"),(i*512,j*512)); print(name,z,q.size,q.mode)
                except Exception as e: print(name,z,repr(e)[:60])
        o.save(f"t_{name}_{z}.png")
