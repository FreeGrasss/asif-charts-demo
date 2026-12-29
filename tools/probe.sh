pip install -q playwright >/dev/null 2>&1
cat > /tmp/p.py <<'P'
from playwright.sync_api import sync_playwright as P
out=open('probe.csv','a')
def w(*a): out.write(' '.join(map(str,a)).replace('\n',' | ')[:600]+'\n'); out.flush()
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    g=b.new_context(viewport={'width':1300,'height':850}).new_page(); g.route('**gc.zgo.at/**',lambda r:r.abort()); g.add_init_script("localStorage.setItem('asif-units','metric')")
    g.on('pageerror',lambda e:w('ERR',str(e)[:200],(e.stack or '')[:300])); g.on('console',lambda m:w('CON',m.text[:200]) if m.type=='error' and 'ERR_FAILED' not in m.text else None); g.on('response',lambda r:w('HTTP',r.status,r.url[-80:]) if r.status>399 else None)
    g.goto('https://asif-charts.github.io/enso.html',wait_until='domcontentloaded'); g.wait_for_timeout(12000)
    g.evaluate("document.querySelector('.en-stage').scrollIntoView()"); w('stage hidden',g.evaluate("document.querySelector('.en-stage').hidden"),'buttons',g.evaluate("[...document.querySelectorAll('.en-stage button, .en-ctl button')].map(b=>b.className+':'+b.textContent.trim().slice(0,12)).join(' ')"))
    g.evaluate("document.querySelector('.en-play')?.click()")
    for i in range(8):
        g.wait_for_timeout(8000); w(i,'hidden',g.evaluate("document.querySelector('.en-stage').hidden"),g.evaluate("(document.querySelector('.en-tell')?.textContent||'').slice(0,70)+' | '+(document.querySelector('.en-date')?.textContent||'')"))
        g.evaluate("document.querySelector('.en-leap, [data-next]')?.click()") if i%2 else None
P
timeout 300 python3 /tmp/p.py 2>&1 | tail -2 >> probe.csv
