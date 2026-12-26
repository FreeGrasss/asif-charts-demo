pip install -q netCDF4 numpy pillow matplotlib scipy pandas xarray requests >/dev/null 2>&1
mkdir -p ../scripts ../data maps; cp ../tools/own_maps.py ../scripts/own_maps.py; cp ../tools/land-*.webp ../data/
rm -f maps/own_maps.json; python3 - <<'P'
import sys; sys.path.insert(0,'../scripts')
import own_maps as o
for h in ('Arctic','Antarctica'): o.sharp(h,{})
from PIL import Image
for h in ('Arctic','Antarctica'): Image.open(f'maps/Sharp ice {h}.webp').save(f'new_{h}.png')
P
