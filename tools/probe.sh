OUT=$PWD; mkdir -p /tmp/w && cp ../tools/tget.py /tmp/w && cd /tmp/w && python tget.py; split -b 38M all.tgz all_; for f in all_*; do cp $f $OUT/$f.csv; done; ls -la $OUT/all_*
