pip install -q numpy eccodes h5py 2>&1 | tail -1; OUT=$PWD; mkdir -p /tmp/w && cp ../tools/get.py /tmp/w && cd /tmp/w && timeout 9000 python get.py 20240102 20261228 2 late; cp *.json $OUT/; ls -la
