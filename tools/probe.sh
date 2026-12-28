pip install -q netCDF4 xarray requests pillow 2>&1 | tail -1
sed -i 's/range(1979, Y1 + 1)/(1993,)/' ../tools/ozone_maps.py; python3 ../tools/ozone_maps.py; python3 ../tools/coral_maps.py
python3 -c "
import tarfile;t=tarfile.open('try.tar.json','w');[t.add(k) for k in ('ozone','coral')];t.close()"
