pip install -q netCDF4 numpy pillow matplotlib scipy pandas xarray requests >/dev/null 2>&1
mkdir -p ../scripts ../data maps; cp ../tools/own_maps.py ../scripts/own_maps.py; cp ../tools/land-*.webp ../data/
python3 - <<'P'
import sys; sys.path.insert(0,'../scripts')
import own_maps as o, time
from PIL import Image
for h in ('Arctic','Antarctica'):
    t=time.time(); o.sharp(h,{}); print(round(time.time()-t),'s'); Image.open(f'maps/Sharp ice {h}.webp').save(f'new_{h}.png')
P
ls -la maps/snow.png
