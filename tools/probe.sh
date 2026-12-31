pip install -q numpy pillow scipy tifffile imagecodecs netCDF4 2>&1 | tail -1; OUT=$PWD; mkdir -p /tmp/w; cd /tmp/w; cat > a.py <<'P'
import ftplib, io, re, datetime as D, numpy as np, tifffile, sys, urllib.request
from PIL import Image
OUT=sys.argv[1]; now=D.datetime.utcnow(); f=ftplib.FTP("ftp.awi.de",timeout=60); f.login(); names={}
for y,m in ((2026,10),(2026,11),(2026,12),(2027,1)):
    d=f"/sea_ice/product/amsr2/v110/nh/{y}/{m:02d}"
    try: L=f.nlst(d)
    except Exception as e: print(d,repr(e)[:80]); continue
    for l in L:
        q=re.search(r"nh_SIC-LEADS_(\d{8})(\d\d)_(\d+)\.tiff$",l)
        if q: names[(q[1],q[2])]=l
K=sorted(names); print(len(K),K[-6:]); 
for k in K[-5:]:
    try: print(k,names[k].split("/")[-1],f.size(names[k]),f.sendcmd("MDTM "+names[k]))
    except Exception as e: print(k,repr(e)[:80])
prev=None; pd=None
for k in K:
    if k[1]!="12" and k[0]<"20261228": continue
    b=io.BytesIO(); f.retrbinary("RETR "+names[k],b.write); a=tifffile.imread(io.BytesIO(b.getvalue()))
    ice=(a>=15)&(a<=100); A=9.765625
    if k[1]=="12":
        if prev is not None:
            p=prev; lost=((p>=50)&(p<=100)&(a<5)).sum()*A/1e3; none=((p<=100)&(a>100)).sum()*A/1e3; new=((a>=50)&(a<=100)&(p<5)).sum()*A/1e3
            print(k[0],"after",pd,"extent %.0f"%(ice.sum()*A/1e3),"lost %.0f"%lost,"no value %.0f"%none,"came %.0f"%new,"values>100",{int(v):int(n) for v,n in zip(*np.unique(a[a>100],return_counts=True))},flush=True)
        prev=a; pd=k[0]
    else: print(k,"extent %.0f"%(ice.sum()*A/1e3),flush=True)
    if k[0]>="20261229": Image.fromarray(np.where(a>100,a//2+60 if False else 60,(a*1.5+100).clip(0,255)).astype(np.uint8)[::4,::4]).save(f"{OUT}/{k[0]}{k[1]}.png.json",format="PNG")
f.close()
try:
    h=urllib.request.urlopen("https://data.seaice.uni-bremen.de/amsr2/asi_daygrid_swath/n3125/netcdf/2026/",timeout=60).read().decode(); q=sorted(set(re.findall(r"asi-AMSR2-n3125-(\d{8})-v[\d.]+\.nc",h))); print("Bremen last",q[-3:])
except Exception as e: print(repr(e)[:120])
P
python a.py $OUT
