import json, urllib.request; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
S="https://freegrasss.github.io/asif-globe/"; B=Path("site")
def g(n):
    p=B/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(urllib.request.urlopen(urllib.request.Request(S+n,headers={"User-Agent":"ASIF Charts"}),timeout=60).read())
g("weather.json"); g("ice/ice.json"); w=json.loads((B/"weather.json").read_text()); m=json.loads((B/"ice/ice.json").read_text())["move"]["n"]
L=[f"{q[1]}{k}.webp" for q in w["frames"] for k in("","p","r")]+[f"ice/drift/mn{m['days'][-1]}.webp","ice/m/way/n_ahead.webp"]+[f"ice/m/way/n{d}.webp" for d in m["ways"][-2:]]
with ThreadPoolExecutor(8) as ex: list(ex.map(g,L))
print("have",len(L),w["run"],m["days"][-1])
