date -u; pip install -q playwright pillow numpy 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1
OUT=$PWD; mkdir -p /tmp/w; cd /tmp/w; git clone -q --depth 1 https://github.com/FreeGrasss/asif-globe.git; cd asif-globe
for i in 1 2; do timeout 600 python tools/tests/clicks.py 2>&1 | tail -14; done
