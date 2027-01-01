"""Do the lines of the water on the Map of the Arctic (seaflow.js) stay whole when the map moves? Run it after every change there: start `python3 -m http.server 8791` in the repository, then python3 tools/tests/mapmove.py [another seaflow.js].
It zooms, drags, opens the full screen, changes the depth and turns the wheel, and measures the longest piece of every line in every picture, with and without a graphics card. "lines that jump" has to be 0 everywhere.
30 December 2026: a new version was tested standing still, and drew long lines right across the map as soon as Freegrass moved it."""
import sys
from playwright.sync_api import sync_playwright as P
with P() as p:
    for mode, args in (("gl", ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]), ("nogl", ["--disable-gpu", "--disable-3d-apis"])):
        b = p.chromium.launch(args=args); c = b.new_context(viewport={"width": 1100, "height": 760}); c.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')")
        # the longest piece of any line that is drawn, read from the ring itself, in every picture after a move
        g = c.new_page(); err = []; g.on("pageerror", lambda e: err.append(str(e)[:300])); g.route("**/gc.zgo.at/**", lambda r: r.abort())
        src = open("seaflow.js").read() if len(sys.argv) < 2 else open(sys.argv[1]).read()
        a = "seenView = v; picture1(); };"; assert src.count(a) == 1
        src = src.replace(a, "seenView = v; picture1(); { let far = 0, bad = 0; const block = FOLD * ROWS * 4; for (let k = 0; k < many; k++) { const h = head * block + k * 4, old = Math.min(TAIL - 1, ring[h + 2] | 0); if (old < 3) continue; for (let j = 1; j <= old; j++) { const A = (head + TAIL - j + 1) % TAIL * block + k * 4, B = (head + TAIL - j) % TAIL * block + k * 4, q = Math.hypot(ring[A] - ring[B], ring[A + 1] - ring[B + 1]); if (q > far) far = q; if (q > 12) bad++; } } (window.FAR ??= []).push([Math.round(far * 10) / 10, bad]); } };")
        g.route("**/seaflow.js*", lambda r: r.fulfill(body=src, content_type="text/javascript"))
        g.goto("http://localhost:8791/map.html"); g.wait_for_selector(".at-water:not([hidden])", timeout=60000); g.wait_for_timeout(5000); g.evaluate("document.querySelector('.at-stage').scrollIntoView({block:'center'})"); g.wait_for_timeout(1000)
        def worst(name): q = g.evaluate("FAR.splice(0)"); print(mode, name, len(q), "pictures; longest step", max(x[0] for x in q), "cells; lines that jump", sum(x[1] for x in q), flush=True)
        worst("quiet"); q = g.locator(".at-stage").bounding_box()
        for z in ("1.5", "1.5", "1.5", "0.667", "0.667", "1.5", "1.5"): g.click(f"[data-z='{z}']"); g.wait_for_timeout(420)
        worst("zoom"); g.mouse.move(q["x"] + 350, q["y"] + 350); g.mouse.down()
        for i in range(12): g.mouse.move(q["x"] + 350 - 20 * i, q["y"] + 350 - 14 * i); g.wait_for_timeout(60)
        g.locator(".at-stage").screenshot(path=f"/tmp/mv_{mode}_1.png"); g.mouse.up(); g.wait_for_timeout(300); g.locator(".at-stage").screenshot(path=f"/tmp/mv_{mode}_2.png"); worst("drag")
        g.click("[data-full]"); g.wait_for_timeout(300); g.screenshot(path=f"/tmp/mv_{mode}_3.png"); g.wait_for_timeout(1500); worst("full screen"); g.keyboard.press("Escape"); g.wait_for_timeout(300); g.locator(".at-stage").screenshot(path=f"/tmp/mv_{mode}_4.png"); g.wait_for_timeout(1000); worst("back")
        g.click("[data-depth='300']"); g.wait_for_timeout(3000); worst("depth"); g.mouse.move(q["x"] + 300, q["y"] + 300); g.mouse.click(q["x"] + 300, q["y"] + 300)
        for i in range(6): g.mouse.wheel(0, -120 if i < 3 else 240); g.wait_for_timeout(150)
        g.wait_for_timeout(600); worst("wheel"); print(err)
        # a wide full screen, zoomed out: beside the map only the dark of the page (the last row of the map was stretched to the edge there, 30 December 2026)
        from PIL import Image
        w = b.new_context(viewport={"width": 1500, "height": 760}).new_page(); w.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')"); w.route("**/gc.zgo.at/**", lambda r: r.abort()); w.goto("http://localhost:8791/map.html"); w.wait_for_selector(".at-water:not([hidden])", timeout=60000); w.wait_for_timeout(3000); w.click("[data-full]"); w.wait_for_timeout(900)
        for _ in range(3): w.click("[data-z='0.667']"); w.wait_for_timeout(500)
        w.wait_for_timeout(1500); w.screenshot(path=f"/tmp/mv_{mode}_5.png"); im = Image.open(f"/tmp/mv_{mode}_5.png").convert("RGB"); c = [im.getpixel((14, y)) for y in range(140, 620, 5)]; print(mode, "beside the map:", "ok" if max(max(abs(a - b) for a, b in zip(v, c[0])) for v in c) < 12 else "STRIPES", c[0], flush=True); b.close()
