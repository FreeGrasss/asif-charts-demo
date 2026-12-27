import urllib.request as U, json
def g(u,n=1500,d=None):
    try:
        r=U.urlopen(U.Request(u,data=d,headers={'User-Agent':'ASIF-Charts/1.0 (https://asif-charts.github.io/)','Content-Type':'application/json'}),timeout=60); b=r.read(); print('OK',r.status,len(b),r.headers.get('content-type'),u[:150]); print(b[:n].decode('utf8','replace')); return b
    except Exception as e: print('NO',u[:150],repr(e)[:200])
g('https://www.polarview.aq/robots.txt'); g('https://www.polarview.aq/antarctic',600)
q={"collections":["sentinel-1-grd"],"bbox":[-112,-76,-98,-74],"datetime":"2026-12-15T00:00:00Z/2026-12-28T00:00:00Z","limit":12}
b=g('https://planetarycomputer.microsoft.com/api/stac/v1/search',0,json.dumps(q).encode())
if b:
    for f in json.loads(b)['features']: print(f['id'],f['properties']['datetime'],{k:v['href'][:120] for k,v in f['assets'].items() if k in('hh','vv','thumbnail','rendered_preview')})
q["collections"]=["sentinel-1-grd"]
b=g('https://stac.dataspace.copernicus.eu/v1/search',0,json.dumps(q).encode())
if b:
    for f in json.loads(b)['features']: print(f['id'],f['properties']['datetime'],{k:v['href'][:150] for k,v in list(f['assets'].items())[:6]})
b=g('https://api.daac.asf.alaska.edu/services/search/param?platform=Sentinel-1&processingLevel=GRD_MD&intersectsWith=POINT(-105+-74.8)&start=2026-12-10T00:00:00Z&maxResults=8&output=geojson',0)
if b:
    for f in json.loads(b)['features']: p=f['properties']; print(p['sceneName'],p['startTime'],p.get('bytes'),p.get('browse'),p.get('url'))
