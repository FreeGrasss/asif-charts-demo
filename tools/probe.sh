pip install -q pillow numpy 2>&1 | tail -1; OUT=$PWD; mkdir -p /tmp/w && cp ../tools/gibs2.py /tmp/w && cd /tmp/w && timeout 1200 python gibs2.py; cp *.jpg $OUT/
