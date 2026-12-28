pip install -q gcsfs zarr xarray cftime pandas pillow scipy 2>&1 | tail -1
python ../tools/without_maps.py 2>&1 | grep -v Warning
cd without && tar cf ../without.tar.json . && cd .. && ls -la without.tar.json; ls without | wc -l
