python - <<'P'
import urllib.request as u,json,os,csv,io
from concurrent.futures import ThreadPoolExecutor
G="https://freegrasss.github.io/asif-globe/"
def get(n):
    os.makedirs('live/'+os.path.dirname(n),exist_ok=True)
    for k in range(3):
        try: open('live/'+n,'wb').write(u.urlopen(G+n,timeout=60).read()); return 1
        except Exception as e: err=e
    print(n,err); return 0
get('ice/ice.json'); get('anom/anom.json'); j=json.load(open('live/ice/ice.json')); a=json.load(open('live/anom/anom.json'))
L=[f'ice/y/{q[2]}.webp' for h in 'ns' for s in j['years'][h].values() for q in s]+[f'ice/warm/{q[1]}w.webp' for q in j['warm']['frames']]+[f"ice/level/{q[1]}l.webp" for q in j['level']['frames']]+[f"anom/{q[1]}a.webp" for q in a['frames']]+[f"ice/{h}{d}{s}.webp" for h in 'ns' for d in j['days'][h][-14:] for s in ('','h') if not s or d in j['fine'][h]]+[f"ice/drift/{h}{d}.webp" for h in 'ns' for d in j['drift'][h]]+['sea/land.webp']
with ThreadPoolExecutor(8) as p: print(sum(p.map(get,L)),len(L))
# the Arctic against the whole Earth, NASA's own zones
t=u.urlopen("https://data.giss.nasa.gov/gistemp/tabledata_v4/ZonAnn.Ts+dSST.csv",timeout=60).read().decode(); open('zon.csv','w').write(t); print(t[:300]); print('\n'.join(t.splitlines()[-4:]))
P
du -sh live; tar cf live.tar.json live
