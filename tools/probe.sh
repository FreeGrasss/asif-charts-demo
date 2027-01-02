python3 - > probe.csv 2>&1 <<'P'
import urllib.request as u,csv,io
t=u.urlopen(u.Request("https://ads.nipr.ac.jp/vishop/data/SeaIceExtentGraph/seasonal_n.csv",headers={"User-Agent":"asif-charts"}),timeout=60).read().decode()
R=list(csv.reader(io.StringIO(t))); h=[x.strip() for x in R[0]]; i=h.index("2002"); print(h[:3],h[-2:],len(R))
for r in R[1:]:
    if r[0].strip()[:3] in("Nov","Dec","11","12","Jan","1") or r[0].strip() in("November","December","January"): 
        if r[1].strip() in("1","20","21","22","23","31","01"): print(r[0],r[1],"2002:",r[i],"2003:",r[i+1],"2026/27:",r[-2:])
P
