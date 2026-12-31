import urllib.request, io, time, datetime as D
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
G="https://gibs.earthdata.nasa.gov/wmts"
def get(p,l,d,s,z,r,c,x):
    try: b=urllib.request.urlopen(f"{G}/{p}/best/{l}/default/{d}/{s}/{z}/{r}/{c}.{x}",timeout=40); q=b.read(); return Image.open(io.BytesIO(q)).convert("RGBA"),len(q),b.headers.get("Access-Control-Allow-Origin"),b.headers.get("Cache-Control")
    except Exception as e: return None,0,repr(e)[:60],""
L=[("VIIRS_SNPP_CorrectedReflectance_TrueColor","250m","jpg"),("VIIRS_NOAA20_CorrectedReflectance_TrueColor","250m","jpg"),("VIIRS_NOAA21_CorrectedReflectance_TrueColor","250m","jpg"),("MODIS_Terra_CorrectedReflectance_TrueColor","250m","jpg"),("MODIS_Aqua_CorrectedReflectance_TrueColor","250m","jpg"),("VIIRS_SNPP_Brightness_Temperature_BandI5_Night","250m","png"),("VIIRS_NOAA20_Brightness_Temperature_BandI5_Night","250m","png"),("VIIRS_NOAA21_Brightness_Temperature_BandI5_Night","250m","png"),("VIIRS_NOAA20_Brightness_Temperature_BandI5_Day","250m","png"),("MODIS_Aqua_Brightness_Temp_Band31_Night","1km","png"),("VIIRS_NOAA20_DayNightBand_At_Sensor_Radiance","500m","png"),("VIIRS_SNPP_DayNightBand_At_Sensor_Radiance","500m","png")]
t=D.datetime.utcnow()
for p,h in (("epsg3413","n"),("epsg3031","s")):
    for l,s,x in L:
        for back in (0,1,2):
            d=f"{t-D.timedelta(days=back):%Y-%m-%d}"
            with ThreadPoolExecutor(8) as ex: R=list(ex.map(lambda q:get(p,l,d,s,1,q//4,q%4,x),range(16)))
            ok=[r for r in R if r[0]]
            if not ok: print(h,l,d,"nothing",R[0][2],flush=True); continue
            W=ok[0][0].width; o=Image.new("RGBA",(4*W,4*W),(90,0,60,255))
            for q,r in enumerate(R):
                if r[0]: o.alpha_composite(r[0],(q%4*W,q//4*W))
            import numpy as np; a=np.asarray(o); full=1-((a[...,0]==90)&(a[...,2]==60)).mean(); print(h,l,d,len(ok),"tiles of",W,"KB",sum(r[1] for r in ok)//1000,"filled %.2f mean %.0f"%(full,a[...,:3].mean()),ok[0][2],ok[0][3],flush=True); o.convert("RGB").resize((900,900)).save(f"g_{h}_{l}_{back}.jpg",quality=82)
# close by: Fram Strait and the Beaufort Sea at the finest steps
for l,s,x in L[5:8]:
    for z in (3,4):
        d=f"{t-D.timedelta(days=1):%Y-%m-%d}"; n=2**(z+1); res=8192/2**z*512
        for name,X,Y in (("fram",800e3,-900e3),("beaufort",-1700e3,400e3)):
            c,r=int((X+4194304)//res),int((4194304-Y)//res); o=Image.new("RGBA",(1536,1024))
            for i in range(3):
                for j in range(2):
                    q=get("epsg3413",l,d,s,z,r+j,c+i,x)
                    if q[0]: o.alpha_composite(q[0].resize((512,512)),(i*512,j*512))
            o.convert("RGB").save(f"c_{name}_{l}_{z}.jpg",quality=85)
