pip install -q scipy netCDF4 xarray pillow 2>&1 | tail -1
git clone -q --depth 1 https://github.com/asif-charts/asif-charts.github.io.git /tmp/m; cp ../tools/ice_maps.py /tmp/m/scripts/; H=$PWD; mkdir -p /tmp/m/charts/maps; cd /tmp/m/charts
python3 - <<'P'
import sys; sys.path.insert(0,'../scripts'); import ice_maps as m
m.OUT.mkdir(exist_ok=True,parents=True); m.CACHE.mkdir(exist_ok=True,parents=True)
s={}; m.osi_drift_map(s); print(s)
P
python3 -c "
from PIL import Image
for n in ('','no snow '): 
  pass
Image.open('maps/OSI SAF ice drift.webp').save('$H/drift.jpg',quality=93); Image.open('maps/OSI SAF ice drift no snow small.webp').save('$H/drift2.jpg',quality=90)"; ls -la maps
