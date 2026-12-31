import sys, os, re, datetime as dt, json
sys.argv=["x"]; os.environ["RADAR"]="60"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import radar9 as R
from pathlib import Path
from PIL import Image
R.OUT=Path("radar"); R.OUT.mkdir(exist_ok=True)
R.PLACES["c41"]=("C-41",99.95,-65.83,"+proj=stere +lat_0=-90 +lat_ts=-66 +lon_0=99.95 +ellps=WGS84 +units=m",96)
def one(l):
    n=re.sub(r"\D","",l[0]["properties"]["datetime"])[:12]
    try:
        c=R.make("c41",l,n); f=Path(f"radar/c41/{n}.webp"); Image.open(f).convert("L").save(f"c41_{n}.jpg",quality=90); print("made",n,l[0]["id"][:3],"IW" if "_IW_" in l[0]["id"] else "EW",round(c,3),flush=True)
    except Exception as e: print("left out",n,repr(e)[:200],flush=True)
nm=lambda l: re.sub(r"\D","",l[0]["properties"]["datetime"])[:12]
for l in R.passes("c41",dt.date(2026,12,1),dt.date(2026,12,31)):
    c=R.cover("c41",l); print(nm(l),l[0]["id"][:3],round(c,2),flush=True)
    if c>.4: one(l)
for k in range(0,26):
    mid=dt.date(2026,11,24)-dt.timedelta(days=15*k)
    try:
        L=[(round(R.cover("c41",l),2),l) for l in R.passes("c41",mid-dt.timedelta(days=6),mid+dt.timedelta(days=6))]
        if L:
            c,l=max(L,key=lambda q:q[0]); print("back",mid,c); 
            if c>.8: one(l)
    except Exception as e: print("back failed",mid,repr(e)[:150],flush=True)
for y in (2025,2024,2023,2022,2021):
    for m in (3,):
        try:
            L=[(round(R.cover("c41",l),2),l) for l in R.passes("c41",dt.date(y,m,1),dt.date(y,m,28))]; c,l=max(L,key=lambda q:q[0]); print("year",y,c)
            if c>.8: one(l)
        except Exception as e: print("year failed",y,repr(e)[:150],flush=True)
