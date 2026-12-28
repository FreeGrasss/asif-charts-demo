pip install -q netCDF4 xarray requests pillow pandas tifffile scipy imagecodecs 2>&1 | tail -1
python3 ../tools/summer2012.py 2>&1 | cut -c1-3500
python3 -c "
import tarfile;t=tarfile.open('try.tar.json','w');t.add('summer');t.close()"
