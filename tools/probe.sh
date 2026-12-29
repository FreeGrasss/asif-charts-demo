pip install -q playwright >/dev/null 2>&1
cat > /tmp/p.py <<'P'
from playwright.sync_api import sync_playwright as P
import sys
out=open('probe.csv','a')
def w(*a): out.write(' '.join(map(str,a)).replace('\n',' | ')+'\n'); out.flush()
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--enable-precise-memory-info'])
    g=b.new_context(viewport={'width':1000,'height':700}).new_page(); g.route('**/*goatcounter*/**',lambda r:r.abort()); g.route('**gc.zgo.at/**',lambda r:r.abort()); g.add_init_script("localStorage.setItem('asif-units','metric')")
    g.on('pageerror',lambda e:w('ERR',str(e)[:200],(e.stack or '')[:500])); g.on('crash',lambda *_:w('CRASH')); 
    g.on('requestfailed',lambda r:w('REQ',r.url[-90:],r.failure)); g.on('response',lambda r:w('HTTP',r.status,r.url[-90:]) if r.status>399 else None); g.on('console',lambda m:w('CON',m.text[:200]) if m.type=='error' else None); g.goto('https://asif-charts.github.io/earth.html',wait_until='domcontentloaded')
    try: g.wait_for_function('!!window.asifMap',timeout=90000)
    except Exception: w('NOMAP',g.evaluate("document.querySelector('.gl-say')?.textContent+' '+[...document.scripts].map(s=>s.src).join()"))
    g.wait_for_timeout(10); g.wait_for_timeout(8000)
    g.evaluate("document.querySelector('.gl-stage').scrollIntoView();window.N9=0;(function f(){N9++;requestAnimationFrame(f)})();window.L9=0;let l=performance.now();setInterval(()=>{const n=performance.now();L9=Math.max(L9,n-l);l=n},50)")
    def show(t,s=5000):
        try:
            g.evaluate('L9=0'); n=g.evaluate('N9'); g.wait_for_timeout(s); w(t,'frames',g.evaluate('N9')-n,'longest stop ms',round(g.evaluate('L9')),'heap MB',g.evaluate('Math.round(performance.memory.usedJSHeapSize/1e6)'),g.evaluate("asifMap.kind()+' '+document.querySelector('.gl-when').textContent+' '+document.querySelector('.gl-note').textContent"))
        except Exception as e: w('FAIL',t,str(e)[:200])
    show('ice'); g.click('[data-k=flow]',force=True); show('flow'); show('flow later')
    for sel in ('[data-p=past]','[data-p="120"]','[data-p=all]','[data-b=w]','[data-b=m]','[data-b=m3]'):
        g.evaluate("s=>document.querySelector(s).click()",sel); show(sel); show(sel+' later',9000)
    for z in ([-20,79,8],[-45,90,1],[-60,-75,3],[0,-90,1.2],[-45,90,1.25]): g.evaluate("z=>asifMap.go(z)",z); show(str(z))
P
timeout 400 python3 /tmp/p.py 2>&1 | tail -3 >> probe.csv
