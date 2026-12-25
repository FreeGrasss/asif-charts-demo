import re,sys,html
from playwright.sync_api import sync_playwright as P
import glob,os
src='/tmp/live'
pages=[f for f in sorted(glob.glob('*.html')) if 'http-equiv="refresh"' not in open(f).read()]
def serve(route):
    p=src+'/'+route.request.url.split('/asif-gifs/')[1].split('?')[0]
    return route.fulfill(path=p) if os.path.exists(p) else route.abort()
out=open('/tmp/text.txt','w')
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    for f in pages:
        for w in(1200,390):
            c=b.new_context(viewport={'width':w,'height':900}); g=c.new_page(); errs=[]; bad=[]
            g.on('pageerror',lambda e:errs.append(str(e))); g.on('response',lambda r:bad.append((r.status,r.url)) if r.status>=400 and 'localhost' in r.url else None)
            g.route('**/asif-gifs/**',serve)
            g.goto('http://localhost:8140/'+f,wait_until='domcontentloaded'); g.wait_for_timeout(900)
            for y in range(0,min(14000,g.evaluate('document.body.scrollHeight')),700): g.evaluate(f'scrollTo(0,{y})'); g.wait_for_timeout(60)
            g.wait_for_timeout(500)
            ov=g.evaluate('document.documentElement.scrollWidth-innerWidth')
            wide=g.evaluate('''()=>[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2&&!e.closest('.table-wrap')&&!e.closest('svg')).slice(0,3).map(e=>e.tagName+'.'+e.className)''') if ov>1 else []
            print(f,w,'overflow',ov,wide,errs,bad[:4])
            if w==1200:
                a=g.evaluate("[...document.querySelectorAll('main img')].filter(i=>!i.alt).length"); 
                if a: print('   images without alt',a)
                out.write(f'\n##### {f} | {g.title()}\n'+g.locator('header').inner_text().split('This season')[0]+'\n'+g.locator('main').inner_text()+'\n--footer--\n'+(g.locator('footer').inner_text() if g.locator('footer').count() else 'NONE')+'\n')
            c.close()
