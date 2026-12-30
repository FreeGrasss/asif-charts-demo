mkdir -p $PWD/live && cd live; B=https://freegrasss.github.io/asif-globe; python3 - <<'P'
import json,urllib.request as U,os,concurrent.futures as F
B="https://freegrasss.github.io/asif-globe/"; g=lambda n: U.urlopen(B+n,timeout=60).read()
def save(n):
    try: b=g(n)
    except Exception as e: return n+" "+str(e)
    os.makedirs(os.path.dirname(n) or ".",exist_ok=True); open(n,"wb").write(b); return None
s=json.loads(g("sea/sea.json")); print({k:(v if not isinstance(v,(list,dict)) else (str(v)[:90])) for k,v in s.items()}); L=["sea/sea.json","sea/land.webp","weather.json","deep/deep.json","deep/land400.webp","ice/ice.json","ice/warm.json"]
days=[q[1] for k,v in s.items() if isinstance(v,list) and k!="waves" for q in v]
L+=[f"sea/{n}{x}.webp" for n in sorted(set(days)) for x in ("c","s","t","")]; d=json.loads(g("deep/deep.json")); L+=[f"deep/{q[1]}c400.webp" for q in d["frames"][:4]]+[f"deep/{q[1]}{x}.webp" for q in d["frames"][:4] for x in ("400","_400","c")]
w=json.loads(g("weather.json")); now=w["now"][:13].replace("-","").replace("T",""); W=[q[1] for q in w["frames"] if now<=q[1]<=str(int(now[:8])+1)+"12"]; L+=[f"{n}{x}.webp" for n in W for x in ("","p","r")]
with F.ThreadPoolExecutor(8) as e: r=[x for x in e.map(save,L) if x]
print(len(L),"asked, missing",r[:60])
P
cd ..; tar czf live.csv live; rm -rf live; ls -la live.csv
