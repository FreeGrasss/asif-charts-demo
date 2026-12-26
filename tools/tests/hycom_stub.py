import os,json,datetime as dt
from playwright.sync_api import sync_playwright
J=json.load(open('/tmp/hyweb/hycom.json')); now=dt.date(2026,12,20); D=lambda n:str(now-dt.timedelta(days=n))
for k,f in J['fields'].items():
    ev=5 if k[0] in 'ts' and k[1:] in('100','300','700') else 1 if k in('thick','open','drift','conc') else 2
    f['days']=[D(n) for n in range(30,-1,-1) if n%ev==0]+(J['ahead'] if len(f['days'])>5 else [])
J['fields']['thick']['daily']=[D(n) for n in range(300,-1,-1)]
urls=[]
def serve(r):
    u=r.request.url.split('/asif-hycom/')[1]; urls.append(u); u=u.split('?')[0]
    if u=='hycom.json': return r.fulfill(body=json.dumps(J),headers={'Access-Control-Allow-Origin':'*'})
    k=u.split('/')[1]; p='/tmp/hyweb/'+u; p=p if os.path.exists(p) else '/tmp/hyweb/2026-12-20/'+k
    r.fulfill(path=p,headers={'Access-Control-Allow-Origin':'*'})
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    for w in (1300,390):
        g=b.new_page(viewport={'width':w,'height':950}); er=[]; g.on('pageerror',lambda e:er.append(str(e))); g.route('**/asif-hycom/**',serve); g.goto('http://localhost:8140/hycom.html'); g.wait_for_timeout(3000); A=g.evaluate
        N=lambda:A("[...document.querySelectorAll('#hy-pals button')].map(x=>x.textContent).join('|')")+' sel='+A("[...document.querySelectorAll('#hy-pals [aria-pressed=true]')].map(x=>x.textContent).join()")
        for k in('thick','open','drift','conc','sss','t300'): A(f"document.querySelector('[data-k={k}]').click()"); g.wait_for_timeout(200); print(w,k,N())
        A("document.querySelector('[data-k=thick]').click()"); g.wait_for_timeout(700); A("document.querySelector('.hy-pair').scrollIntoView()"); g.wait_for_timeout(300); g.screenshot(path=f'/tmp/t/s{w}.png')
        A("localStorage.setItem('hycom-colours',JSON.stringify({thick:'red',drift:'neon',sst:'neon'}))"); A("localStorage.setItem('hycom-look','{}')"); g.reload(); g.wait_for_timeout(2500); A("document.querySelector('[data-k=thick]').click()"); print('kept',N(),A("document.getElementById('hy-why').textContent")); A("document.querySelector('[data-k=drift]').click()"); print(N(),er); g.reload(); g.wait_for_timeout(2000); print('again',N(),er); g.close()
