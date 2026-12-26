pip install -q netCDF4 numpy matplotlib pillow pandas >/dev/null 2>&1
python3 ../tools/own_maps.py; python3 -c "
import glob
from PIL import Image
for f in glob.glob('*/*harp*small.webp')+glob.glob('temperature/World sea*.webp'): Image.open(f).save(f[:-5]+'.png')
Image.open('maps/Sharp ice Arctic.webp').crop((500,700,1300,1300)).save('maps/crop.png')"
