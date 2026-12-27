pip install -q eccodes scipy | tail -1; cp ../tools/globe.py . ; timeout 1500 python globe.py ecmwf 2>&1 | tail -8; cd site; tar cf ../towns.tar.json ecmwf/towns; ls -la ../towns.tar.json
