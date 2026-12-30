date -u; for u in ice/ice.json test/deep.js test/story.js stories/deep/deep.json weather.json; do curl -sS -m 30 -o /dev/null -w "$u %{http_code} %{size_download}\n" https://freegrasss.github.io/asif-globe/$u; done
pip install -q playwright pillow 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1
mkdir -p /tmp/w; tar xzf ../tools/live.tgz -C /tmp/w; OUT=$PWD; cd /tmp/w; timeout 600 python shots.py jobs.json 2>&1 | tail -20
python - <<'Q'
import glob
from PIL import Image
F = sorted(glob.glob("v1_*.png")) + sorted(glob.glob("v2_*.png")); im = [Image.open(f).convert("RGB") for f in F]; im = [x.resize((int(x.width * 520 / x.height), 520)) for x in im]; o = Image.new("RGB", (sum(x.width + 8 for x in im), 520), "white"); a = 0
for x in im: o.paste(x, (a, 0)); a += x.width + 8
o.save("live.jpg", quality=86)
Q
cp live.jpg $OUT/; date -u
