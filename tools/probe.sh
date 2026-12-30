mkdir -p gd/drift; python3 - <<'P'
import urllib.request as u, json
B="https://freegrasss.github.io/asif-globe/ice/"; g=lambda p:u.urlopen(u.Request(B+p,headers={"User-Agent":"x"}),timeout=60).read()
j=g("ice.json"); open("gd/ice.json","wb").write(j); d=json.loads(j); print({k:str(v)[:200] for k,v in d.items()})
L=d["drift"]["n"][-16:]; print(L)
for q in L: open(f"gd/drift/n{q}.webp","wb").write(g(f"drift/n{q}.webp"))
P
tar czf gd.csv gd; rm -rf gd
