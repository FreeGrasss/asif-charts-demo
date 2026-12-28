pip install -q netCDF4 xarray requests pillow pandas 2>&1 | tail -1
python3 ../tools/sun_data.py 2>&1 | cut -c1-3000
python3 -c "
import tarfile;t=tarfile.open('try.tar.json','w');t.add('sun');t.close()"
