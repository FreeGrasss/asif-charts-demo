import requests,json,re
S=requests.Session()
r=S.get("https://pasta.lternet.edu/package/eml/knb-lter-sbc/74",timeout=60); rev=r.text.split()[-1] if r.ok else None; print("rev",r.status_code,rev)
if rev:
    m=S.get(f"https://pasta.lternet.edu/package/metadata/eml/knb-lter-sbc/74/{rev}",timeout=60).text
    print(re.findall(r"<objectName>(.*?)</objectName>|<size[^>]*>(\d+)</size>",m)[:6]); print(re.findall(r"<pubDate>(.*?)</pubDate>|<endDate>\s*<calendarDate>(.*?)</calendarDate>",m)[:4]); i=m.find("<intellectualRights"); print(re.sub(r"<[^>]+>"," ",m[i:i+1500])[:900])
    print(S.get(f"https://pasta.lternet.edu/package/data/eml/knb-lter-sbc/74/{rev}",timeout=60).text)
from datetime import date
def items(lo,hi):
    q={"collections":["sentinel-2-l2a"],"bbox":[-117.30,32.64,-117.24,32.86],"datetime":f"{lo}T00:00:00Z/{hi}T00:00:00Z","query":{"eo:cloud_cover":{"lt":12}},"limit":100,"sortby":[{"field":"properties.datetime","direction":"asc"}]}
    j=S.post("https://earth-search.aws.element84.com/v1/search",json=q,timeout=90).json(); return [(f["id"],f["properties"]["datetime"][:10],round(f["properties"]["eo:cloud_cover"],1)) for f in j.get("features",[])]
for a,b in (("2026-01-01","2026-12-28"),("2025-04-01","2025-07-30"),("2017-03-01","2017-06-30"),("2020-03-01","2020-06-30"),("2023-04-01","2023-07-30")):
    try: L=items(a,b); print(a,len(L),L)
    except Exception as e: print(a,repr(e)[:200])
