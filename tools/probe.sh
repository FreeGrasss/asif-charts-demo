python3 - <<'P'
import json,re,urllib.request,concurrent.futures as cf,datetime as dt
d=json.load(open('../tools/x_live.json')); U={}
for k in ('news','climate','nature','energy','top'):
    for x in d[k]:
        if x.get('final'): U[x['final']]=(k,x['date'],x['title'])
def pub(u):
    try: t=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; ASIF Charts; +https://forum.arctic-sea-ice.net)'}),timeout=25).read(900000).decode('utf8','replace')
    except Exception as e: return 'ERR '+str(e)[:40],''
    out=[]
    for r in (r'"datePublished"\s*:\s*"([^"]+)"',r'<meta[^>]+(?:property|name|itemprop)=["\'](?:article:published_time|og:published_time|datePublished|date|pubdate|publish-date|parsely-pub-date|dc\.date(?:\.issued)?|sailthru\.date|citation_date|publication_date)["\'][^>]*content=["\']([^"\']+)',r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:article:published_time|date|pubdate|parsely-pub-date)["\']',r'<time[^>]+datetime=["\']([^"\']+)'):
        m=re.findall(r,t,re.I); out.append(m[0][:25] if m else '')
    if 'esa.int' in u: out.append(' '.join(re.findall(r'.{60}20(?:21|20)\b.{30}',re.sub(r'\s+',' ',t))[:4])[:500])
    return out
with cf.ThreadPoolExecutor(6) as p:
    for (u,(k,a,t)),r in zip(U.items(),p.map(pub,U)): print(k,a,t[:50],'|',u[:70],'|',r)
P
