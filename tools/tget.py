import json, urllib.request, tarfile, re; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
S="https://freegrasss.github.io/asif-globe/"; B=Path("site")
def u(a,n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(a,headers={"User-Agent":"ASIF Charts"}),timeout=90).read()
        except Exception as e: err=e
    print("missing",a,repr(err)[:100]); return None
def g(n):
    d=u(S+n)
    if d is None: return
    p=B/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(d)
for f in ("","ecmwf/","gdps/","ukmo/"):
    g(f+"weather.json"); w=json.loads((B/f/"weather.json").read_text()); print(f or "gfs",w["run"],w["now"],len(w["frames"]),w["layers"],w["frames"][0][0],w["frames"][-1][0],len(w["hl"]))
    with ThreadPoolExecutor(12) as ex: list(ex.map(g,[f"{f}{q[1]}{k}.webp" for q in w["frames"] for k in ("","p","r")]))
for n in ("ice/ice.json","ice/m/new.json","ice/m/new.webp","arctic.json"): g(n)
m=json.loads((B/"ice/ice.json").read_text())["move"]["n"]
for n in [f"ice/drift/mn{m['days'][-1]}.webp","ice/m/way/n_ahead.webp"]+[f"ice/m/way/n{d}.webp" for d in m["ways"][-2:]]: g(n)
Path("metar").mkdir(exist_ok=True)
for h in range(24):
    d=u(f"https://tgftp.nws.noaa.gov/data/observations/metar/cycles/{h:02d}Z.TXT"); d and Path(f"metar/{h:02d}.txt").write_bytes(d)
w=u("https://freegrasss.github.io/asif-gifs/forecast/forecast.json"); w and Path("forecast.json").write_bytes(w)
with tarfile.open("all.tgz","w:gz") as t: t.add("site"); t.add("metar"); w and t.add("forecast.json")
print(Path("all.tgz").stat().st_size/1e6)
