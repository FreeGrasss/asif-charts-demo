import os,sys,json
from playwright.sync_api import sync_playwright as P
def serve(r):
    u=r.request.url.split('/globe/')[1].split('?')[0]; h={'Access-Control-Allow-Origin':'*'}
    for d in ('/tmp/gw/globe/','/tmp/ga/globe/'):
        if os.path.exists(d+u): return r.fulfill(path=d+u,headers=h)
    r.fulfill(status=404,headers=h)
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); g=b.new_page(viewport={'width':1300,'height':900}); g.on('pageerror',lambda e:print('ERR',e)); g.on('console',lambda m:print('C',m.text) if m.type=='error' and 'ERR_' not in m.text else None); g.route('**/asif-gifs/globe/**',serve)
    for i,(h,t) in enumerate([a.split('@') for a in sys.argv[1:]]):
        g.goto('about:blank'); g.goto('http://localhost:8140/globe.html#'+h); g.wait_for_function('window.asifGlobe',timeout=60000); g.evaluate("document.querySelector('.night').scrollIntoView()"); g.wait_for_timeout(9000); g.evaluate("t=>asifGlobe.set({t:asifGlobe.now()+t,play:false})",float(t or 0)); g.wait_for_timeout(7000); g.screenshot(path=f'/tmp/t/gl{i}.png'); print(h,g.locator('.gl-when').inner_text())
