import json,os,re,urllib.request as U
class R:
    def __init__(s,u):
        try: s.content=U.urlopen(U.Request(u,headers={'User-Agent':'ASIF Charts'}),timeout=60).read(); s.ok=True; s.status_code=200
        except Exception as e: s.content=b''; s.ok=False; s.status_code=str(e)
        s.text=s.content.decode('utf8','replace')
    def json(s): return json.loads(s.content)
class requests: get=R
from concurrent.futures import ThreadPoolExecutor as T
os.makedirs('f',exist_ok=True); B='https://freegrasss.github.io/asif-globe/'
w=requests.get(B+'weather.json').json(); json.dump(w['frames'],open('f/frames.json','w'))
def g(n):
    for s in ('h/',''):
        r=requests.get(B+s+n+'j.webp')
        if r.ok: open(f'f/{n}j.webp','wb').write(r.content); return s
    return 'none'
print(list(T(8).map(g,[q[1] for q in w['frames']])))
for u in ['https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/antarctica2015co2composite-noaa.txt','https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/antarctica2015co2composite.txt']:
    r=requests.get(u); print(u,r.status_code,len(r.content))
    if r.ok: open('f/co2core.txt','wb').write(r.content); break
r=requests.get('https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_mlo.csv'); open('f/mlo.csv','wb').write(r.content); print(r.text[-60:])
