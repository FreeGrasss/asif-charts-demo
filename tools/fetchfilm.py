import requests,json,os,re
from concurrent.futures import ThreadPoolExecutor as T
os.makedirs('f',exist_ok=True); B='https://freegrasss.github.io/asif-globe/'
w=requests.get(B+'weather.json').json(); json.dump(w['frames'],open('f/frames.json','w'))
def g(n):
    for s in ('h/',''):
        r=requests.get(B+s+n+'j.webp')
        if r.ok: open(f'f/{n}j.webp','wb').write(r.content); return s
    return 'none'
print(list(T(8).map(g,[q[1] for q in w['frames']])))
src=open('history.py').read(); 
for u in ['https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/antarctica2015co2composite-noaa.txt','https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/antarctica2015co2composite.txt']:
    r=requests.get(u); print(u,r.status_code,len(r.content))
    if r.ok: open('f/co2core.txt','wb').write(r.content); break
r=requests.get('https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_annmean_mlo.csv'); open('f/mlo.csv','wb').write(r.content); print(r.text[-60:])
