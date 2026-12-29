pip install -q playwright pillow >/dev/null 2>&1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1
cat > /tmp/p.py <<'P'
import base64,io
from playwright.sync_api import sync_playwright as S
from PIL import Image
def out(n,b,w=900):
    i=Image.open(io.BytesIO(b)).convert('RGB'); i=i.resize((w,int(w*i.height/i.width))); f=io.BytesIO(); i.save(f,'JPEG',quality=72); print(f'IMG{n},'+base64.b64encode(f.getvalue()).decode())
with S() as p:
    b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for n,u in [('tour','earth.html?story=tour'),('berg','earth.html#ice/-52,69,5/72/air-ice-bergs')]:
        c=b.new_context(viewport={'width':1366,'height':768}); g=c.new_page(); E=[]
        g.on('pageerror',lambda e:E.append(str(e)[:200])); g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')")
        g.route('**/gc.zgo.at/**',lambda r:r.abort())
        g.goto('https://asif-charts.github.io/'+u,wait_until='domcontentloaded'); g.evaluate("document.querySelector('#moving').scrollIntoView()"); g.wait_for_function('window.asifMap',timeout=90000)
        g.wait_for_timeout(30000); g.evaluate("document.querySelector('#moving').scrollIntoView();window.scrollBy(0,-12)"); g.wait_for_timeout(2500); out(n,g.screenshot())
        print(n,'errors',E,'gear',g.evaluate("localStorage.getItem('asif-pace')"),'new',g.evaluate("fetch('https://freegrasss.github.io/asif-globe/test/globe.js').then(r=>r.text()).then(t=>t.includes('long9'))")); c.close()
    g=b.new_page(); g.route('**/gc.zgo.at/**',lambda r:r.abort())
    for u in ['earth.html','stories.html','radar.html','map.html','maps.html','changes.html','contribute.html#voice']:
        r=g.goto('https://asif-charts.github.io/'+u,wait_until='domcontentloaded'); a=u.split('#')[1] if '#' in u else ''; print(u,r.status if r else '-',g.title(), g.evaluate("a=>!a||!!document.getElementById(a)",a))
P
python3 /tmp/p.py
