date -u; pip install -q playwright pillow 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1; mkdir -p /tmp/w; tar xzf ../tools/pack_f2.tgz -C /tmp/w; OUT=$PWD; cd /tmp/w
timeout 1500 python flick2.py forecastlong live; cp live_*.jpg $OUT/; mkdir -p $OUT/new; timeout 1500 python flick2.py forecastlong new globe.js; cp new_*.jpg $OUT/; ls $OUT
