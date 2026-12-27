pip install -q tifffile scipy 2>&1 | tail -1; cp ../tools/march_maps.py .; python march_maps.py 2>&1 | tail -20; tar cf march.tar.json march
