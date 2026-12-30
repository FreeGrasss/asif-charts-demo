date -u; pip install -q pillow numpy scipy tifffile opencv-python-headless imagecodecs netCDF4 pyproj xarray 2>&1 | tail -1; OUT=$PWD; git clone -q --depth 1 https://github.com/FreeGrasss/asif-globe /tmp/ag; cd /tmp/ag; cp $OUT/../tools/icemove.py .
timeout 1200 python icemove.py n 2>&1 | grep -v punycode | tail -12
cat > t.py <<'Q'
import icemove as I, numpy as np, pyproj
from PIL import Image
from ice import D as BOX
P=pyproj.Proj("+proj=stere +lat_0=90 +lat_ts=70 +lon_0=-45 +a=6378273 +b=6356889.449 +units=km")
def at(lo,la): x,y=P(lo,la); return int((I.Y0["n"]-y)/3.125-.5), int((x-I.X0["n"])/3.125-.5)
S={"SupE":(-85.5,47.2),"SupW":(-90,47.3),"MichN":(-86.5,45),"Huron":(-82.5,44.8)}
for d in ("20261020","20261029","20261030","20261110","20261208"):
    import os
    if not os.path.exists(BOX/"m"/f"n{d}.webp"): print(d,"none"); continue
    a=I.read("n",d); m=np.asarray(Image.open(BOX/"m"/f"n{d}.webp").convert("L"))/2.5
    print(d,{k:(np.unique(a[at(*q)[0]-4:at(*q)[0]+4,at(*q)[1]-4:at(*q)[1]+4]).tolist()[:6], round(float(m[at(*q)[0]//2,at(*q)[1]//2]))) for k,q in S.items()})
Q
python t.py; ls $OUT/../tools 2>/dev/null | head -2; mkdir -p $OUT/mm; cp $(python -c "from ice import D; print(D)")/m/n2026102[01].webp $OUT/mm/
