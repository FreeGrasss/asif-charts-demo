import sys, os, re, datetime as dt, json
sys.argv=["x"]; os.environ["RADAR"]="60"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import radar9 as R
from pathlib import Path
R.OUT=Path("radar"); R.OUT.mkdir(exist_ok=True)
R.PLACES["shack"]=("Shackleton Ice Shelf",99.6,-65.95,3031,180)
L=R.passes("shack",dt.date(2026,11,10),dt.date(2026,12,31)); rows=[]
for l in L:
    n=re.sub(r"\D","",l[0]["properties"]["datetime"])[:12]; c=R.cover("shack",l); rows.append((n,l[0]["id"][:3],"IW" if "_IW_" in l[0]["id"] else "EW",round(c,2),l)); print(n,l[0]["id"][:3],len(l),round(c,2),flush=True)
# the iceberg itself has to be in it: every pass that covers most of the place, one a day
seen=set()
for n,s,m,c,l in rows:
    if c<.5 or n[:8] in seen: continue
    seen.add(n[:8])
    try: print("made",n,m,R.make("shack",l,n),flush=True)
    except Exception as e: print("left out",n,repr(e)[:200],flush=True)
from PIL import Image
for f in sorted(Path("radar/shack").glob("*.webp")): Image.open(f).convert("L").save(f"shack_{f.stem}.jpg",quality=86)
