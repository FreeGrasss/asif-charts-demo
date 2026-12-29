pip install -q playwright pillow >/dev/null 2>&1; python3 -m playwright install --with-deps chromium >/dev/null 2>&1
cat > /tmp/p.py <<'P'
import base64,io
from playwright.sync_api import sync_playwright as S
from PIL import Image
def out(n,b,w=900):
    i=Image.open(io.BytesIO(b)).convert('RGB'); i=i.resize((w,int(w*i.height/i.width))); f=io.BytesIO(); i.save(f,'JPEG',quality=72); print(f'IMG{n},'+base64.b64encode(f.getvalue()).decode())
with S() as p:
    b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for n,u,v,m in [('berg','earth.html#ice/-52,69,5/72/air-ice-bergs',(1366,768),0),('home','earth.html',(1366,768),0),('weather','weather.html',(1366,768),0),('phone','earth.html',(390,844),1)]:
        c=b.new_context(viewport={'width':v[0],'height':v[1]},device_scale_factor=2 if m else 1,is_mobile=bool(m),has_touch=bool(m)); g=c.new_page(); E=[]
        g.on('pageerror',lambda e:E.append(str(e)[:200])); g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x');window.goatcounter={no_onload:true}")
        g.route('**/gc.zgo.at/**',lambda r:r.abort())
        g.goto('https://asif-charts.github.io/'+u,wait_until='domcontentloaded'); g.evaluate("document.querySelector('#moving').scrollIntoView()")
        try: g.wait_for_function('window.asifMap',timeout=90000)
        except Exception: print(n,'NO MAP')
        g.wait_for_timeout(20000); g.evaluate("document.querySelector('#moving').scrollIntoView();window.scrollBy(0,-12)"); g.wait_for_timeout(2500); out(n,g.screenshot(),900 if not m else 390)
        print(n,'errors',E,'pace',g.evaluate("localStorage.getItem('asif-pace')"),'new',g.evaluate("fetch('https://freegrasss.github.io/asif-globe/test/globe.js').then(r=>r.text()).then(t=>t.includes('sendRow'))"),'link',g.evaluate("location.hash")); c.close()
P
python3 /tmp/p.py
