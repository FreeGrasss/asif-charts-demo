pip install -q playwright >/dev/null 2>&1
cat > /tmp/p.py <<'P'
from playwright.sync_api import sync_playwright as P
import base64
out=open('probe.csv','a')
def w(*a): out.write(' '.join(map(str,a)).replace('\n',' | ')+'\n'); out.flush()
ST="""(()=>{const q=s=>[...document.querySelectorAll(s)].filter(e=>e.offsetParent),t=e=>e.textContent.trim();return JSON.stringify({kind:asifMap.kind(),mode:asifMap.mode(),on:q('.gl-side [aria-pressed=true]').map(t).join(', '),span:q('.gl-span').map(t).join(),note:document.querySelector('.gl-note').textContent.slice(0,90),say:document.querySelector('.gl-say').hidden,side:document.querySelector('.gl-side').offsetHeight,stage:document.querySelector('.gl-stage').offsetHeight,wide:document.documentElement.scrollWidth,page:q('.gl-back').map(t).join()})})()"""
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for n,vp,u in(('pc',(1366,768),'weather.html'),('earth',(1366,768),'earth.html'),('phone',(390,844),'earth.html')):
        g=b.new_context(viewport={'width':vp[0],'height':vp[1]}).new_page(); g.route('**gc.zgo.at/**',lambda r:r.abort()); g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')")
        g.on('pageerror',lambda e:w('ERR',n,str(e)[:200],(e.stack or '')[:300]))
        def c(q,ms=6000):
            r=g.evaluate("q=>{const e=document.querySelector(q); if(!e||!e.offsetParent||e.disabled) return 'NOT THERE '+q; e.click(); return ''}",q); g.wait_for_timeout(ms); 
            if r: w(n,r)
        try:
            g.goto('https://asif-charts.github.io/'+u,wait_until='domcontentloaded'); g.evaluate("document.querySelector('#moving').scrollIntoView()"); g.wait_for_function('!!window.asifMap&&!!window.asifStory&&!!window.asifNames',timeout=120000); g.wait_for_timeout(12000)
            w(n,g.evaluate(ST)); g.evaluate("document.querySelector('#moving').scrollIntoView();window.scrollBy(0,-16)"); g.wait_for_timeout(1500); w('IMG'+n+','+base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode())
            if n=='pc':
                c('[data-m=ecmwf]',9000); w('ecmwf',g.evaluate(ST)); c('[data-m=gdps]',9000); w('canada',g.evaluate(ST)); c('[data-m=ukmo]',9000); w('uk',g.evaluate(ST)); c('[data-m=gfs]',5000); c('.gl-span',500); c('[data-b=w]',12000); w('week back',g.evaluate(ST)); c('[data-mode=sea]',12000); w('sea',g.evaluate(ST)); c('.gl-deep [data-k=cur400]',9000); w('400 m',g.evaluate(ST)); w('IMGsea,'+base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode())
                for k in ('sst','anom','swell','floor','coral'): c(f'.gl-maps [data-k={k}]',6000); w(k,g.evaluate(ST))
                c('[data-mode=climate]',8000)
                for k in ('without','rise','level','ozone','sunwind','dial','warm'): c(f'.gl-maps [data-k={k}]',5000); w(k,g.evaluate(ST))
            if n=='earth':
                for k in ('flow','thick','age','years'): c(f'.gl-maps [data-k={k}]',7000); w(k,g.evaluate(ST))
                c('.gl-maps [data-k=thick]',5000)
                for k in ('euro','sat'): c(f'[data-fam] [data-k={k}]',7000); w(k,g.evaluate(ST))
                c('[data-mode=ice]',500); c('.gl-maps [data-k=ice]',4000); g.evaluate("asifMap.go([40,75,4])"); g.wait_for_timeout(9000); w('card',g.evaluate("JSON.stringify([asifNames.state().pop,document.querySelector('.tale-card').hidden])")); g.evaluate("document.querySelector('.tale-card .st-px')?.click()"); g.wait_for_timeout(5000); g.evaluate("asifMap.go([-40,72,3])"); g.wait_for_timeout(9000); w('after the cross',g.evaluate("JSON.stringify([asifNames.state().pop,document.querySelector('.tale-card').hidden,localStorage.getItem('asif-story-cards')])"))
            if n=='phone':
                g.evaluate("document.querySelector('.gl-side').scrollIntoView()"); g.wait_for_timeout(800); w('IMGmenu,'+base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode()); c('[data-go=marks]',1500); w('IMGmarks,'+base64.b64encode(g.screenshot(type='jpeg',quality=55)).decode())
        except Exception as e: w('FAIL',n,str(e)[:300])
        g.close()
P
timeout 520 python3 /tmp/p.py 2>&1 | tail -2 >> probe.csv
