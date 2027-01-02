"""every page of the live site, computer and phone: errors, missing files, empty pictures, things that stick out, and one picture a page"""
import json, re, sys, urllib.request, concurrent.futures as cf
from playwright.sync_api import sync_playwright as P
from PIL import Image
import io
U = "https://asif-charts.github.io/"; PAGES = open("pages.txt").read().split(); T = open("text.txt", "w"); LINKS = {}
def sheet(b, name, colh, cols=6):
    m = Image.open(io.BytesIO(b)).convert("RGB"); k = 460 / m.width; m = m.resize((460, int(m.height * k)), Image.LANCZOS); n = min(cols, -(-m.height // colh)); o = Image.new("RGB", (n * 470, colh), "white")
    for i in range(n): o.paste(m.crop((0, i * colh, 460, min(m.height, (i + 1) * colh))), (i * 470, 0))
    o.save(name, quality=82); return m.height / colh
with P() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for f in PAGES:
        for w, h, phone in ((1366, 768, 0), (390, 844, 1)):
            c = b.new_context(viewport={"width": w, "height": h}, **({"has_touch": True, "is_mobile": True} if phone else {})); g = c.new_page(); err, bad = [], []
            g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')"); g.on("pageerror", lambda e: err.append(str(e)[:200])); g.on("console", lambda m: m.type == "error" and "Failed to load" not in m.text and err.append("CON " + m.text[:200])); g.on("response", lambda r: r.status >= 400 and bad.append(f"{r.status} {r.url[-90:]}")); g.on("requestfailed", lambda r: "ERR_ABORTED" not in (r.failure or "") and bad.append(f"{r.failure} {r.url[-90:]}")); g.route("**/*goatcounter*/**", lambda r: r.abort()); g.route("**/*zgo.at/**", lambda r: r.abort())
            try:
                g.goto(U + f, wait_until="domcontentloaded", timeout=60000); g.wait_for_timeout(2500); H = g.evaluate("document.body.scrollHeight")
                for y in range(0, min(H, 30000), 600): g.evaluate(f"scrollTo(0,{y})"); g.wait_for_timeout(180)
                g.wait_for_timeout(2500); g.evaluate("scrollTo(0,0)"); g.wait_for_timeout(600)
                over = g.evaluate("document.documentElement.scrollWidth-innerWidth"); wide = g.evaluate("[...document.querySelectorAll('main *, footer *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2&&e.offsetParent&&!e.closest('.table-wrap')&&!e.closest('svg')).slice(0,3).map(e=>e.tagName+'.'+e.className)") if over > 1 else []
                empty = g.evaluate("[...document.images].filter(i=>i.complete&&!i.naturalWidth&&i.offsetParent).map(i=>i.src.slice(-70))"); off = g.evaluate("[...document.querySelectorAll('.missing,.paused,.watch-note,.stale')].filter(e=>e.offsetParent).map(e=>e.textContent.trim().slice(0,160))"); dots = g.evaluate("[...document.querySelectorAll('main *')].filter(e=>e.offsetParent&&!e.children.length&&/^(…|\\.\\.\\.|Loading.*|NaN.*|undefined.*|null)$/i.test(e.textContent.trim())).slice(0,6).map(e=>e.tagName+'#'+e.id+'.'+e.className+': '+e.textContent.trim().slice(0,40))")
                shot = g.screenshot(full_page=True, type="jpeg", quality=80); n = sheet(shot, f"{'ph' if phone else 'pc'}_{f.replace('.html', '')}.jpg", 1150)
                print(f, "phone" if phone else "pc", "| height", H, "| sticks out", over, wide, "| errors", err[:4], "| missing", bad[:6], "| empty pictures", empty[:5], "| notes", off[:5], "| dots", dots, flush=True)
                if not phone:
                    T.write(f"\n##### {f} | {g.title()}\n" + g.locator("main").inner_text() + "\n")
                    for a in g.evaluate("[...document.querySelectorAll('a[href]')].map(a=>a.href)"): LINKS.setdefault(a.split("#")[0], set()).add(f); 
                    for a in g.evaluate("[...document.querySelectorAll('a[href*=\"#\"]')].map(a=>a.getAttribute('href'))"):
                        q = a.split("#"); LINKS.setdefault("ANCHOR " + (q[0] or f) + "#" + q[1], set()).add(f)
                    LINKS.setdefault("IDS", {})[f] = g.evaluate("[...document.querySelectorAll('[id]')].map(e=>e.id)")
            except Exception as e: print(f, phone, "FAILED", str(e)[:300], flush=True)
            c.close()
    b.close()
IDS = LINKS.pop("IDS"); A = {k: v for k, v in LINKS.items() if k.startswith("ANCHOR ")}; W = [k for k in LINKS if k.startswith("http")]
for k, v in A.items():
    q, i = k[7:].split("#", 1); q = q or "index.html"; q = q.replace("./", "") or "index.html"
    if q in IDS and i and i not in IDS[q]: print("no such place on the page:", k[7:], sorted(v)[:4])
SKIP = ("forum.arctic-sea-ice.net", "goatcounter", "translate.google", "twitter.com", "x.com", "facebook", "youtube", "researchgate", "doi.org", "sciencedirect", "wiley", "ams", "science.org", "nature.com", "tandfonline")
def look(u):
    if any(s in u for s in SKIP): return None
    for m in ("HEAD", "GET"):
        try: return urllib.request.urlopen(urllib.request.Request(u, method=m, headers={"User-Agent": "Mozilla/5.0 (ASIF Charts link check)"}), timeout=25).status
        except urllib.error.HTTPError as e: s = e.code
        except Exception as e: s = repr(e)[:80]
    return s
with cf.ThreadPoolExecutor(12) as ex: R = list(ex.map(look, W))
print(len(W), "links,", sum(r is None for r in R), "not looked at")
for u, r in zip(W, R):
    if r is not None and r != 200: print("link", r, u[:150], sorted(LINKS[u])[:3])
