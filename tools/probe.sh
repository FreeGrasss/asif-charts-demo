pip install -q netCDF4 numpy pillow scipy xarray requests matplotlib pandas >/dev/null 2>&1
mkdir -p ../scripts ../data maps; for f in ../tools/x_*.py; do cp $f ../scripts/$(basename $f | sed 's/x_//'); done; cp ../tools/land-*.webp ../data/
python3 - <<'P'
import sys; sys.path.insert(0,'../scripts')
import own_maps as o,time
from PIL import Image
for h in ('Arctic','Antarctica'): t=time.time(); o.sharp(h,{}); print(round(time.time()-t),'s')
for n in ('Arctic','Arctic no snow','Antarctica'): Image.open(f'maps/Sharp ice {n} small.webp').save(f'new_{n.replace(" ","_")}.png')
P
