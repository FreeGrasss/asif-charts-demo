cd "$GITHUB_WORKSPACE"; pip install -q playwright; cat > /tmp/l.py <<'P'
from playwright.sync_api import sync_playwright as P
B='https://freegrasss.github.io/asif-charts-demo/'
with P() as p:
    b=p.chromium.launch(channel='chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    for n,u,q,w in (('hycom','hycom.html#maps','#hycom',9000),('weather','weather.html#map','.gl-stage, .gl-map, #globe, .glb',16000),('map','map.html','.at-stage',9000),('years','charts.html#years','.timechart',6000)):
        g=b.new_page(viewport={'width':1400,'height':950},device_scale_factor=1.5); g.goto(B+u,wait_until='load'); g.wait_for_timeout(w); g.screenshot(path=f'charts/d_{n}.png')
        e=g.query_selector(q); print(n,e and e.bounding_box(),g.evaluate("[...document.querySelectorAll('canvas')].map(c=>[c.className,c.id,c.parentElement.className,c.clientWidth,c.clientHeight])"),flush=True)
        try: e and e.screenshot(path=f'charts/e_{n}.png')
        except Exception as x: print(x)
P
python3 /tmp/l.py
