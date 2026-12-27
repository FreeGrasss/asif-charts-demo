import json,os,urllib.request as U
B='https://freegrasss.github.io/asif-earth/radar/'; g=lambda p:U.urlopen(U.Request(B+p,headers={'User-Agent':'x'}),timeout=60).read()
os.makedirs('radar',exist_ok=True); j=g('radar.json'); open('radar/radar.json','wb').write(j); J=json.loads(j); print(J['made'],J['size'])
for p,v in J['places'].items():
    L=[q[0] for q in v['list']]; print(p,len(L),L[0],L[-1],J.get('bad')); os.makedirs(f'radar/{p}/s',exist_ok=True)
    y=min(L,key=lambda n:abs(int(n[:8])-(int(L[-1][:8])-10000)))
    for n in {L[-1],y,L[-2]}: open(f'radar/{p}/{n}.webp','wb').write(g(f'{p}/{n}.webp'))
    for n in L: open(f'radar/{p}/s/{n}.webp','wb').write(g(f'{p}/s/{n}.webp'))
