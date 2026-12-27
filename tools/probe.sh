cp ../tools/globe.py ../tools/ice.py . ; pip install -q scipy | tail -1
python ice.py drift 2>&1 | tail -2; tar cf dr.tar.json site
