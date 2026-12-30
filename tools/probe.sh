OUT=$PWD; pip install -q pillow numpy 2>&1 | tail -1; cp ../tools/nasa2.py /tmp/; cd /tmp; timeout 1500 python nasa2.py; cp nasa_*.jpg nasa.json $OUT/
