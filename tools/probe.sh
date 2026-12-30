date -u; pip install -q playwright pillow 2>&1 | tail -1; python -m playwright install --with-deps chromium 2>&1 | tail -1
cat > /tmp/d.py <<'Q'
from playwright.sync_api import sync_playwright as P
with P() as p:
    b = p.chromium.launch()
    for n, (w, h, m) in {"dpc": (1366, 768, 0), "dph": (390, 844, 1)}.items():
        c = b.new_context(viewport={"width": w, "height": h}, **({"has_touch": True, "is_mobile": True, "device_scale_factor": 2} if m else {})); g = c.new_page(); err = []; g.on("pageerror", lambda e: err.append(str(e)[:200])); g.on("console", lambda q: q.type == "error" and err.append(q.text[:200]))
        g.goto("https://freegrasss.github.io/asif-globe/daily/"); g.wait_for_timeout(6000); g.screenshot(path=f"{n}.png", full_page=True); print(n, err, g.inner_text("body")[:900].replace("\n", " | ")); print([(a.inner_text()[:40], a.get_attribute("href")) for a in g.locator("a").all()][:12])
Q
python /tmp/d.py; date -u
