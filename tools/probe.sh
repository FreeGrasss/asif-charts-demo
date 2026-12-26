pip install -q netCDF4 numpy requests eccodes pillow >/dev/null 2>&1
timeout 2600 python3 ../tools/elnino_film.py --normal
python3 -c "
import glob
from PIL import Image
for f in glob.glob('climate/elnino/film-*.webp'): Image.open(f).save(f[:-5]+'.png')"
