date -u; pip install -q pillow numpy scipy tifffile opencv-python-headless imagecodecs netCDF4 pyproj 2>&1 | tail -1; git clone -q --depth 1 https://github.com/FreeGrasss/asif-globe /tmp/ag; cd /tmp/ag
cat > /tmp/ag/t.py <<'Q'
import icemove as I, datetime as D, numpy as np, pyproj, inspect, ice
now=D.datetime.now(D.timezone.utc).replace(tzinfo=None); L=I.files("n",now)
P=pyproj.Proj("+proj=stere +lat_0=90 +lat_ts=70 +lon_0=-45 +a=6378273 +b=6356889.449 +units=km")
def at(lo,la): x,y=P(lo,la); return int((I.Y0["n"]-y)/3.125-.5), int((x-I.X0["n"])/3.125-.5)
S={"Superior":(-88,47.8),"Michigan":(-87,43.8),"Huron":(-82.5,44.8),"Hudson":(-85,59),"Pole":(0,89),"Baltic":(20,58)}
for d in L[::12]+L[-3:]:
    a=I.read("n",d); v,c=np.unique(a[a>100],return_counts=True); print(d,dict(zip(v.tolist(),c.tolist())),{k:float(np.median(a[at(*q)[0]-6:at(*q)[0]+6,at(*q)[1]-6:at(*q)[1]+6])) for k,q in S.items()},flush=True)
s=np.stack([I.read("n",d)>100 for d in L[::6]]); print("always",s.all(0).sum(),"last",(I.read("n",L[-1])>100).sum(),"sometimes",(s.any(0)&~s.all(0)).sum())
print(inspect.getsource(ice.full))
Q
timeout 900 python t.py 2>&1 | tail -40
