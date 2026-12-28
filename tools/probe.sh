pip install -q netCDF4 xarray requests pillow scipy 2>&1 | tail -1
python3 ../tools/rise_map.py > r.log 2>&1 & python3 ../tools/ozone_maps.py > o.log 2>&1 & python3 ../tools/coral_maps.py > c.log 2>&1 & wait
tail -45 r.log; echo; cat o.log; echo; cat c.log
python3 -c "
import tarfile;t=tarfile.open('try.tar.json','w');[t.add(k) for k in ('ozone','coral','rise')];t.close()"
