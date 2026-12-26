pip install -q numpy pillow eccodes netCDF4 scipy h5py >/dev/null 2>&1
cd ..; time python tools/globe.py deep; ls -la site/deep | head -40; for f in site/deep/*c400.webp site/deep/land400.webp; do python -c "
import sys;from PIL import Image;Image.open('$f').save('charts/'+'$f'.split('/')[-1][:-5]+'.png')"; done; cp site/deep/deep.json charts/deep.json
