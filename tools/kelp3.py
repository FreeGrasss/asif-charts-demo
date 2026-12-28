import requests,numpy as np,rasterio,json,time
from rasterio.vrt import WarpedVRT
from rasterio.transform import from_bounds as fb
from concurrent.futures import ThreadPoolExecutor
from scipy import ndimage
from PIL import Image,ImageDraw
W,S,E,N=-117.345,32.615,-117.195,32.895; H=1040; WD=int(H*(E-W)/(N-S)*np.cos(np.radians(32.75))); km2=(H and (N-S)*111.0/H)**2
P="https://planetarycomputer.microsoft.com/api/"; tok=requests.get(P+"sas/v1/token/landsat-c2-l2",timeout=60).json()["token"]
F=[]
for y in range(1984,2027):
    q={"collections":["landsat-c2-l2"],"bbox":[-117.30,32.64,-117.24,32.86],"datetime":f"{y}-01-01T00:00:00Z/{y}-12-31T00:00:00Z","query":{"eo:cloud_cover":{"lt":25},"landsat:wrs_path":{"eq":"040"}},"limit":200}
    for t in range(3):
        try: F+=requests.post(P+"stac/v1/search",json=q,timeout=90).json()["features"]; break
        except Exception as e: time.sleep(4)
F=[f for f in F if f["properties"]["platform"]!="landsat-7" or f["properties"]["datetime"]<"2003-06"]; print(len(F))
def one(f):
    try:
        B={}
        for b in ("nir08","red","green","blue","qa_pixel"):
            with rasterio.open(f["assets"][b]["href"]+"?"+tok) as d, WarpedVRT(d,crs="EPSG:4326",transform=fb(W,S,E,N,WD//3,H//3) if 0 else fb(W,S,E,N,WD,H),width=WD,height=H,resampling=rasterio.enums.Resampling.nearest if b=="qa_pixel" else rasterio.enums.Resampling.bilinear) as v: B[b]=v.read(1).astype(np.float32)
        s=lambda b:np.where(B[b]>0,B[b]*2.75e-5-.2,np.nan); return f["id"],f["properties"]["datetime"][:10],s("nir08"),s("red"),s("green"),s("blue"),B["qa_pixel"].astype(np.uint16)
    except Exception as e: return f["id"],repr(e)[:80]
with ThreadPoolExecutor(12) as X: R=[r for r in X.map(one,F)]
print("bad",[r for r in R if len(r)<4][:3]); R=[r for r in R if len(r)>4]
# land: high infrared in most pictures; the sea strip where kelp can grow: 150 m to 3.5 km from land, open coast only
med=np.nanmedian(np.stack([r[2] for r in R[::5]]),0); land=med>.09; land=ndimage.binary_opening(land,iterations=1); lab,n=ndimage.label(land); big=lab==1+np.argmax(ndimage.sum(land,lab,range(1,n+1))); px=(N-S)*111/H; dist=ndimage.distance_transform_edt(~big)*px; X9,Y9=np.meshgrid(np.linspace(W,E,WD),np.linspace(N,S,H)); west=np.zeros_like(big)
for j in range(H):
    c=np.where(big[j])[0]; west[j,:c[0] if len(c) else (int(WD*.72) if Y9[j,0]<32.67 else 0)]=1
zone=(dist>.12)&(dist<3.6)&west&(Y9>32.63)&((Y9<32.72)|((Y9>32.785)&(Y9<32.86))|(Y9<32.735)); print("zone km2",zone.sum()*km2)
out=[]
for id,d,nir,red,g,b,qa in R:
    bad=((qa>>1)&31)>0; cl=np.isnan(nir)|(((qa>>3)&3)>0)|(((qa>>1)&1)>0); f=cl[zone].mean()
    if f>.1: continue
    k=nir-red; k0=np.where(cl|big,np.nan,k); bg=np.nanmedian(k0[zone]); sd=np.nanpercentile(np.abs(k0[zone]-bg),50)*1.48; rough=float(sd); m=zone&~cl&(k-bg>max(.02,4*sd if sd<.01 else .04)); m=ndimage.binary_opening(m,iterations=1); out.append((d,round(float(m.sum()*km2),2),round(rough,4),round(float(np.nanmedian(nir[zone])),3),id))
by={}
for o in out: by.setdefault(o[0][:4],[]).append(o)
for y in sorted(by): L=sorted(by[y],key=lambda q:-q[1]); print(y,len(L),[(q[0][5:],q[1],q[2],q[3]) for q in L[:4]])
json.dump(out,open("kelp_landsat.json","w")); D={r[1]:r for r in R}
pick=[max(by[y],key=lambda q:q[1])[0] for y in sorted(by)]; ims=[]
for d in pick:
    r=D[d]; im=np.clip(np.nan_to_num(np.dstack([r[2]*2.6,r[4]*6,r[5]*6])),0,1)**.7; ims.append((d,Image.fromarray((im*255).astype(np.uint8)).resize((WD//3,H//3))))
M=Image.new("RGB",(WD//3*15,(H//3+12)*3)); Q=ImageDraw.Draw(M)
for n,(t,im) in enumerate(ims): x,y=n%15*(WD//3),n//15*(H//3+12); M.paste(im,(x,y+12)); Q.text((x+2,y),t,fill="white")
M.save("kelpl.jpg",quality=88)
