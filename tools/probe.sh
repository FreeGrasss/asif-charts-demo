date -u; pip install -q playwright pillow 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1
sudo apt-get install -y -qq fonts-inter >/dev/null 2>&1; mkdir -p /tmp/w; tar xzf ../tools/pack_live2.tgz -C /tmp/w; OUT=$PWD; cd /tmp/w; timeout 3000 python shots.py jobs.json 2>&1 | tail -80
python - <<'Q'
import glob, json, re
from PIL import Image
for J in json.load(open("jobs.json")):
    F = sorted((glob.glob(J["name"] + "_*.png") + glob.glob(J["name"] + "_[0-9]*.jpg")), key=lambda f: int(re.findall(r"_(\d+)\.(?:png|jpg)", f)[-1])); im = [Image.open(f).convert("RGB") for f in F]
    if not im: continue
    phone = J.get("size") == "phone"; h = 760 if phone else 560; cols = 4 if phone else 2; im = [x.resize((int(x.width * h / x.height), h), Image.LANCZOS) for x in im]; w = max(x.width for x in im); rows = -(-len(im) // cols); o = Image.new("RGB", (cols * w + 8 * (cols - 1), rows * h + 8 * (rows - 1)), "white")
    for i, x in enumerate(im): o.paste(x, ((i % cols) * (w + 8), (i // cols) * (h + 8)))
    o.save(f"{J['name']}_s0.jpg", quality=86)
Q
cp B_*.jpg $OUT/; cp *_s*.jpg $OUT/ 2>/dev/null; cp *.gif $OUT/ 2>/dev/null; ls $OUT
for f in /tmp/w*/pE_0.png /tmp/w*/pF_0.png; do [ -f "$f" ] && cp "$f" "$OUT/raw_$(basename $f)"; done # RAW_KEEP
