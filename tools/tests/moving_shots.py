# go.sh moving_shots.py [phone] <the part of the link after #>@<hours from now> ...   (the numbers in /tmp/gw/globe and /tmp/ga/globe: the branches flow-weather, flow-sea, flow-air of asif-gifs)
import os,sys,json
phone='phone' in sys.argv and not sys.argv.remove('phone')
from playwright.sync_api import sync_playwright as P
def serve(r):
    u=r.request.url.split('/asif-globe/')[1].split('?')[0]; h={'Access-Control-Allow-Origin':'*'}
    for d in ('/tmp/gweather/globe/','/tmp/ga/globe/','/tmp/gsea/'):
        if os.path.exists(d+u): return r.fulfill(path=d+u,headers=h)
    r.fulfill(status=404,headers=h)
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']); g=b.new_page(viewport={'width':390,'height':844} if phone else {'width':1300,'height':900}); g.on('pageerror',lambda e:print('ERR',e)); g.on('console',lambda m:print('C',m.text) if m.type=='error' and 'ERR_' not in m.text else None); g.route('**/asif-globe/**',serve)
    for i,(h,t) in enumerate([a.split('@') for a in sys.argv[1:]]):
        g.goto('about:blank'); g.goto('http://localhost:8140/weather.html#'+h); g.wait_for_function('window.asifMap',timeout=60000); g.evaluate("document.querySelector('.night').scrollIntoView()"); g.wait_for_timeout(9000); g.evaluate("t=>asifMap.set({t:asifMap.now()+t,play:false})",float(t or 0)); g.wait_for_timeout(7000); g.screenshot(path=f'/tmp/t/gl{i}.png'); print(h,g.locator('.gl-when').inner_text())
