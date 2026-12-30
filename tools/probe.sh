pip install -q numpy pillow scipy tifffile imagecodecs opencv-python-headless 2>&1 | tail -1
rm -rf g; mkdir -p g/site/sea g/site/ice/m/way g/site/ice/drift; cp ../tools/arctic.py ../tools/icemove.py ../tools/ice.py ../tools/globe.py g/ ; cd g
S=https://freegrasss.github.io/asif-globe; curl -s $S/weather.json -o site/weather.json; curl -s $S/sea/sea.json -o site/sea/sea.json; curl -s $S/sea/land.webp -o site/sea/land.webp; curl -s $S/ice/ice.json -o site/ice/ice.json
python - <<'P'
import json,urllib.request as u
from concurrent.futures import ThreadPoolExecutor as T
S="https://freegrasss.github.io/asif-globe/"; w=json.load(open("site/weather.json")); s=json.load(open("site/sea/sea.json")); m=json.load(open("site/ice/ice.json")).get("move",{}).get("n"); print("run",w["run"],"move",m and m["days"][-3:], m and m["fit"])
L=[f[1]+x+".webp" for f in w["frames"] for x in ("","p","r")]+[f"sea/{f[1]}c.webp" for f in s["currents"]]
if m: L+=["ice/m/way/n_ahead.webp"]+[f"ice/m/way/n{d}.webp" for d in m["ways"][-2:]]+[f"ice/m/n{d}.webp" for d in m["days"]]+[f"ice/m/n{d}h.webp" for d in m["fine"]]+[f"ice/m/way/n{d}.webp" for d in m["ways"]]+[f"ice/drift/mn{d}.webp" for d in m["drift"]]
def g(n):
    try: open("site/"+n,"wb").write(u.urlopen(S+n,timeout=60).read()); return 0
    except Exception as e: print(n,e); return 1
print(len(L),"files, missing",sum(T(16).map(g,L)))
P
curl -s https://asif-charts.github.io/charts/records/records.json -o site/records.json
python arctic.py show; cd ..; tar czf day.csv -C g site; ls -la day.csv; rm -rf g
