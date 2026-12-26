cp ../tools/globe.py ../tools/ice.py . ; pip install -q scipy 2>&1 | tail -1
python -c "import ice; ice.DAYS=20; ice.days(); ice.level(); ice.years()" 2>&1 | tail -40; du -sh site/ice site/ice/level
tar cf ice.tar.json site
python - <<'P'
import urllib.request as u,json,os
from concurrent.futures import ThreadPoolExecutor
G="https://freegrasss.github.io/asif-globe/"; H="https://freegrasss.github.io/asif-hycom/"
def get(b,n):
    os.makedirs('live/'+os.path.dirname(b.split('/')[3]+'/'+n),exist_ok=True)
    try: open('live/'+b.split('/')[3]+'/'+n,'wb').write(u.urlopen(b+n,timeout=60).read()); return 1
    except Exception as e: print(n,e); return 0
for n in ("weather.json","air.json","sea/sea.json","anom/anom.json","deep/deep.json","past/weather.json","ice.webp","sea/land.webp"): get(G,n)
w=json.load(open('live/asif-globe/weather.json')); print({k:(v if len(str(v))<300 else len(v)) for k,v in w.items() if k not in('hl',)})
now=u.__name__ and __import__('datetime').datetime.utcnow().isoformat()
fr=[f for f in w['frames'] if '2026-12-25T'<f[0]<'2026-12-31']; jobs=[(G,f[1]+s+'.webp') for f in fr for s in ('','p','r')]+[(G,f[1]+'i.webp') for f in []]
hy=json.load(u.urlopen(H+"hycom.json")) if 0 else None
for n in ("hycom.json","hycom/hycom.json"): get(H,n)
import glob; j=[f for f in glob.glob('live/asif-hycom/**/hycom.json',recursive=True)]; h=json.load(open(j[0])); print(j,{k:(v if len(str(v))<400 else str(v)[:300]) for k,v in h.items()})
base=os.path.dirname(j[0]).split('asif-hycom')[1].strip('/')+('/' if '/hycom/' in j[0] else '')
for d in [h['now']]+h['ahead']: jobs+= [(H,f'{base}{d}/thick.webp')]
with ThreadPoolExecutor(8) as p: print(sum(p.map(lambda a:get(*a),jobs)),len(jobs))
P
du -sh live; ls -la live/asif-hycom/*/* | head; tar cf live.tar.json live; split -b 35M live.tar.json live.part. ; for f in live.part.*; do mv $f $f.json; done; rm live.tar.json
