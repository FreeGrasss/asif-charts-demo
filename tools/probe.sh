date -u; pip install -q playwright pillow numpy 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1
OUT=$PWD; mkdir -p /tmp/w; cd /tmp/w; git clone -q --depth 30 https://github.com/FreeGrasss/asif-globe.git; cd asif-globe
for c in 11a86d4 main; do git checkout -q $c; echo "== $c"; timeout 600 python tools/tests/clicks.py 2>&1 | tail -14; sed 's/wait_for_timeout(700)/wait_for_timeout(2500)/' tools/tests/clicks.py > tools/tests/clicks2.py; echo "-- longer"; timeout 600 python tools/tests/clicks2.py 2>&1 | tail -14; rm tools/tests/clicks2.py; done
