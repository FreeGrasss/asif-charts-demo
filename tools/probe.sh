pip install -q pillow numpy 2>&1 | tail -1; OUT=$PWD; mkdir -p /tmp/w && cp ../tools/gibs.py /tmp/w && cd /tmp/w && timeout 1200 python gibs.py; cp *.jpg $OUT/
