pip install -q playwright pillow >/dev/null 2>&1
cat > /tmp/p.py <<'P'
from playwright.sync_api import sync_playwright as P
import time
out=open('probe.csv','a')
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for n,w,h in(('pc',1280,850),('phone',390,844)):
        g=b.new_context(viewport={'width':w,'height':h}).new_page(); g.route('**/*goatcounter*/**',lambda r:r.abort()); g.route('**gc.zgo.at/**',lambda r:r.abort()); g.add_init_script("localStorage.setItem('asif-units','metric')")
        g.on('pageerror',lambda e:out.write(f'ERR {n},{e}\n'))
        g.goto('https://asif-charts.github.io/earth.html',wait_until='domcontentloaded'); g.wait_for_function('!!window.asifStory',timeout=120000); g.wait_for_timeout(9000)
        out.write(n+','+str(g.evaluate("[document.querySelectorAll('.gl-tour').length,[...document.querySelectorAll('[data-look][aria-pressed=true]')].map(b=>b.textContent).join(),[...document.querySelectorAll('.st-spot')].filter(e=>e.style.visibility!='hidden').length,document.querySelector('.gl-in').scrollHeight,document.documentElement.scrollWidth]")).replace(',',';')+'\n')
        g.click('.gl-tour'); g.wait_for_timeout(9000); L=g.evaluate("asifStory.lines().map(s=>s.x.slice(0,40))"); j=[i for i,x in enumerate(L) if x.startswith('Under the ice')][0]
        g.evaluate(f"asifStory.tell({j});asifStory.go(true)"); g.wait_for_timeout(9000); s=g.evaluate("[asifMap.kind(),document.querySelector('.gl-name').textContent,asifStory.at()[2]]"); out.write(n+','+str(s).replace(',',';')+'\n')
        import base64; f=g.locator('.gl-stage').screenshot(type='jpeg',quality=55); out.write(f'IMG{n},'+base64.b64encode(f).decode()+'\n')
P
python3 /tmp/p.py || echo fail >> probe.csv
