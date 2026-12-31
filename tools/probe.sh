pip install -q numpy tifffile imagecodecs 2>&1 | tail -1; OUT=$PWD; mkdir -p /tmp/w && cp ../tools/raw25.py /tmp/w && cd /tmp/w && timeout 6000 python raw25.py 2023 2024; cp *.json $OUT/
