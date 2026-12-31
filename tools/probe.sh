OUT=$PWD; mkdir -p /tmp/w && cp ../tools/tget.py /tmp/w && cd /tmp/w && python tget.py; split -b 80M all.tgz $OUT/all.tgz.
