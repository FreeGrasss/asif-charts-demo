pip install -q netCDF4 numpy pillow 2>&1 | tail -1; cp ../tools/panama_maps.py . ; timeout 2000 python panama_maps.py 2>&1 | tail -30; tar cf ../panama.tar.json panama
