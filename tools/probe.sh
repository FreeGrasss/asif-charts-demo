date -u; pip install -q playwright pillow 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1
mkdir -p /tmp/w; tar xzf ../tools/pack_c.tgz -C /tmp/w; OUT=$PWD; cd /tmp/w; timeout 5400 python shots.py jobs.json 2>&1 | tail -80
python - <<'Q'
import glob, json, re
from PIL import Image
for J in json.load(open("jobs.json")):
    F = sorted(glob.glob(J["name"] + "_*.jpg"), key=lambda f: int(re.findall(r"_(\d+)\.jpg", f)[-1])); print(J["name"], len(F)); W = 200 if J["size"] == "phone" else 400
    if not F: continue
    im = [Image.open(f).convert("RGB") for f in F]; im = [x.resize((W, int(x.height * W / x.width)), Image.LANCZOS) for x in im]; C = 12 if J["size"] == "phone" else 6; h = max(x.height for x in im); o = Image.new("RGB", (C * (W + 6), -(-len(im) // C) * (h + 6)), "white")
    for i, x in enumerate(im): o.paste(x, ((i % C) * (W + 6), (i // C) * (h + 6)))
    o.save("all_" + J["name"] + ".jpg", quality=84)
Q
mkdir -p $OUT/st; cp *.jpg $OUT/st/; ls $OUT/st | wc -l; date -u
