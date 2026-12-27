pip install -q scipy | tail -1; cp ../tools/agemaps.py . ; cp ../tools/ice.py ../tools/globe.py . ; python agemaps.py; tar cf age.tar.json age; ls -la age.tar.json
