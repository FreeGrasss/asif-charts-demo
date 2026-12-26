from playwright.sync_api import sync_playwright as P
import sys      # stills of the film of El Niño: python tools/tests/elnino_shots.py 2,2 7,1 (chapter,sentence), with the site on localhost:8140; pictures in /tmp/t
L=[(0,0),(0,1),(1,1),(1,4),(1,6),(2,2),(2,4),(3,0),(3,5),(4,1),(4,3),(5,1),(5,2),(6,2),(6,4),(6,5)]
if len(sys.argv)>1: L=[tuple(map(int,q.split(','))) for q in sys.argv[1:]]
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    g=b.new_page(viewport={'width':1300,'height':850}); g.on('pageerror',lambda e:print('ERR',e)); g.on('console',lambda m:m.type=='error' and 'load res' not in m.text and print('C',m.text[:300])); g.add_init_script("localStorage.setItem('asif-units','metric')"); g.goto('http://localhost:8140/enso.html'); g.evaluate("document.querySelector('.en-stage').scrollIntoView({block:'center'})"); g.wait_for_function('window.asifNino',timeout=60000); [q.click() for q in g.query_selector_all('button') if q.inner_text().startswith("Metric")][:1]
    for k,(s,l) in enumerate(L):
        g.evaluate(f"asifNino.tell({s},{l});asifNino.run(true)"); g.wait_for_timeout(15000); g.query_selector('.en-stage').screenshot(path=f'/tmp/t/s{k}.png')
    print(len(L),g.evaluate('asifNino.state()'))
