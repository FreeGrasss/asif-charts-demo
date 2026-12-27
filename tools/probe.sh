pip install -q scipy | tail -1; cp ../tools/agemaps.py ../tools/ice.py ../tools/globe.py . ; python agemaps.py | tail -3; tar cf age.tar.json age; ls -la age.tar.json
