pip install -q playwright >/dev/null 2>&1
cat > /tmp/p.py <<'P'
from playwright.sync_api import sync_playwright as P
import base64
out=open('probe.csv','a')
def w(*a): out.write(' '.join(map(str,a)).replace('\n',' | ')+'\n'); out.flush()
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for n,vp,u in(('pc',(1280,850),'weather.html'),('cur',(1280,850),'weather.html#cur/-45,80,1.6,0,O/all/air'),('phone',(390,844),'weather.html'),('earth',(1280,850),'earth.html')):
        g=b.new_context(viewport={'width':vp[0],'height':vp[1]}).new_page(); g.route('**gc.zgo.at/**',lambda r:r.abort()); g.add_init_script("localStorage.setItem('asif-units','metric')")
        g.on('pageerror',lambda e:w('ERR',n,str(e)[:200],(e.stack or '')[:300]))
        try:
            g.goto('https://asif-charts.github.io/'+u,wait_until='domcontentloaded'); g.wait_for_function('!!window.asifMap&&!!window.asifStory',timeout=120000); g.wait_for_timeout(15000)
            w(n,g.evaluate("[asifMap.kind(),asifMap.mode(),document.querySelector('#moving').dataset.mode,document.querySelector('.gl-when').textContent,document.querySelector('.gl-say').hidden,asifMap.marks().veil,document.documentElement.scrollWidth,[...document.querySelectorAll('.st-spot')].filter(e=>e.style.visibility!='hidden').length].join(' ; ')"))
            g.evaluate("document.querySelector('.gl-stage').scrollIntoView()"); g.wait_for_timeout(1500); w('IMG'+n+','+base64.b64encode(g.screenshot(type='jpeg',quality=50)).decode())
        except Exception as e: w('FAIL',n,str(e)[:300])
        g.close()
P
timeout 420 python3 /tmp/p.py 2>&1 | tail -2 >> probe.csv
