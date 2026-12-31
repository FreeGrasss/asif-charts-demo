import json, urllib.request, tarfile; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
S="https://freegrasss.github.io/asif-globe/"; B=Path("site")
def u(a):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(a,headers={"User-Agent":"ASIF Charts"}),timeout=90).read()
        except Exception as e: err=e
    print("missing",a,repr(err)[:100])
def g(n):
    d=u(S+n)
    if d is None: return
    p=B/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(d)
for n in ("sea/sea.json","sea.json"): g(n)
for f in ("sea/sea.json","sea.json"):
    p=B/f
    if p.exists(): j=json.loads(p.read_text()); print(f,json.dumps(j)[:1500])
with tarfile.open("sea.tgz","w:gz") as t: t.add("site")
