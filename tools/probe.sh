cp ../tools/greenland_maps.py .; python greenland_maps.py 2>&1 | tail -20; tar cf greenland.tar.json greenland
