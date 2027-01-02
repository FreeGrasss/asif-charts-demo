pip install -q numpy netCDF4 scipy pillow 2>&1 | tail -1; O=$PWD; mkdir -p /tmp/q && cd /tmp/q && python $O/../tools/heat_maps.py && tar cf $O/heat.tar.json stories
