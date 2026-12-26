cp ../tools/globe.py ../tools/ice.py . ; pip install -q scipy 2>&1 | tail -1
python ice.py warm level 2>&1 | tail; tar cf ice2.tar.json site
