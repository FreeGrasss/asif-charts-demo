date -u; pip install -q playwright pillow 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1; which ffmpeg || (sudo apt-get install -y -q ffmpeg 2>&1 | tail -1)
curl -s https://api.github.com/repos/FreeGrasss/asif-globe/releases/tags/weather > rel.json; python - <<'P'
import json, subprocess
r = json.load(open("rel.json"))
for a in r["assets"]: print(a["name"], a["size"]); subprocess.run(["curl", "-sL", "-o", a["name"], a["browser_download_url"]])
P
ls -la; F=$(ls -t *.mp4 | head -1); ffprobe -v error -show_entries stream=width,height,avg_frame_rate,nb_frames,codec_name,pix_fmt -show_entries format=duration,bit_rate -of default=nw=1 "$F"
for t in 0 0.5 3 8 15 22 29 30 30.6 31.2 31.8 45 60 61 75 89.5; do ffmpeg -v error -y -ss $t -i "$F" -frames:v 1 -q:v 3 f_$t.jpg; done
python - <<'P'
from PIL import Image
import glob
L = ["0", "0.5", "3", "8", "15", "22", "29", "30", "30.6", "31.2", "31.8", "45", "60", "61", "75", "89.5"]
im = [Image.open(f"f_{t}.jpg").resize((960, 540), Image.LANCZOS) for t in L if glob.glob(f"f_{t}.jpg")]
for k in range(0, len(im), 4):
    o = Image.new("RGB", (1928, 1088), "white")
    for i, x in enumerate(im[k:k + 4]): o.paste(x, ((i % 2) * 968, (i // 2) * 548))
    o.save(f"sheet_{k // 4}.jpg", quality=86)
Image.open("f_8.jpg").save("full.jpg", quality=90)
P
python - <<'P'
from playwright.sync_api import sync_playwright as P
with P() as p:
    b = p.chromium.launch()
    for n, w, h in (("pc", 1366, 800), ("phone", 390, 844)):
        g = b.new_page(viewport={"width": w, "height": h}); err = []; g.on("pageerror", lambda e: err.append(str(e)[:200])); g.on("console", lambda m: m.type == "error" and err.append(m.text[:200]))
        g.goto("https://freegrasss.github.io/asif-globe/daily/"); g.wait_for_timeout(9000); g.screenshot(path=f"page_{n}.png", full_page=True); print(n, err, g.evaluate("document.body.innerText")[:1500])
        links = g.evaluate("[...document.querySelectorAll('a')].map(a => [a.textContent.trim(), a.href])"); print(links)
P
rm -f *.mp4 f_*.jpg; ls -la
