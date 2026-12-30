mkdir -p wd; python3 - <<'P'
import urllib.request as u, json, datetime as D
from concurrent.futures import ThreadPoolExecutor
B="https://freegrasss.github.io/asif-globe/"; g=lambda p:u.urlopen(u.Request(B+p,headers={"User-Agent":"x"}),timeout=60).read()
w=json.loads(g("weather.json")); print(w["run"],w["r"]["u"],w["r"]["t"],w["frames"][0],w["frames"][-1]); open("wd/weather.json","w").write(json.dumps(w))
b=json.loads(g("past/centres.json")); print(str(b)[:300])
J=[]; t=D.datetime(2026,11,19)
now={f[0]:f[1] for f in w["frames"]}
while t<=D.datetime(2027,1,5):
    k=t.strftime("%Y-%m-%dT%H:00Z"); n=t.strftime("%Y%m%d%H")
    J.append((n,n+".webp") if k in now else (n,"past/"+n+".webp")); t+=D.timedelta(hours=6)
def one(q):
    try: open("wd/"+q[0]+".webp","wb").write(g(q[1])); return 1
    except Exception as e: return f"{q} {e}"
print([r for r in ThreadPoolExecutor(6).map(one,J) if r!=1][:20],len(J))
P
tar czf wd.csv wd; rm -rf wd; ls -la wd.csv
