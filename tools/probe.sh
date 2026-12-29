pip install -q playwright >/dev/null 2>&1
cat > /tmp/p.py <<'P'
from playwright.sync_api import sync_playwright as P
import base64
out=open('probe.csv','a')
def w(*a): out.write(' '.join(map(str,a)).replace('\n',' | ')+'\n'); out.flush()
ST="JSON.stringify([asifNames.state().pop,document.querySelector('.tale-card').hidden,asifNames.cards(),localStorage.getItem('asif-story-cards'),asifMap.here().join(),asifStory.shows?.()])"
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    g=b.new_context(viewport={'width':1000,'height':600}).new_page(); g.route('**gc.zgo.at/**',lambda r:r.abort()); g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')")
    g.on('pageerror',lambda e:w('ERR',str(e)[:200],(e.stack or '')[:300]))
    g.goto('https://asif-charts.github.io/earth.html',wait_until='domcontentloaded'); g.evaluate("document.querySelector('#moving').scrollIntoView()"); g.wait_for_function('!!window.asifMap&&!!window.asifStory&&!!window.asifNames',timeout=120000); g.wait_for_timeout(9000)
    g.evaluate("asifMap.set({play:false});asifMap.go([40,75,4])")
    for i in range(10):
        g.wait_for_timeout(4000); s=g.evaluate(ST); w(i,s)
        if '"barents"' in s: break
    w('IMGcard,'+base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode())
    g.evaluate("document.querySelector('.tale-card .st-px')?.click()"); g.wait_for_timeout(9000); w('cross',g.evaluate(ST)); g.evaluate("asifMap.go([-40,72,3])")
    for i in range(6): g.wait_for_timeout(4000); w('greenland',i,g.evaluate(ST))
P
timeout 300 python3 /tmp/p.py 2>&1 | tail -2 >> probe.csv
