import urllib.request as U, json, collections
from pyproj import Transformer
from shapely.geometry import shape, box
from shapely.ops import transform as tr
def g(u,d=None): return json.loads(U.urlopen(U.Request(u,data=d and json.dumps(d).encode(),headers={'User-Agent':'ASIF-Charts/1.0','Content-Type':'application/json'}),timeout=90).read())
P=[('thwaites',-104.5,-74.75,'3031',240),('petermann',-61,81,'3413',200),('nares',-67,80.3,'3413',260),('fram',-5,79.3,'3413',320),('north',-35,84,'3413',320),('79n',-19,79.4,'3413',200),('jakobshavn',-50.5,69.2,'3413',160),('utqiagvik',-156,71.5,'3413',300),('northpole',0,86.5,'3413',300),('severnaya',95,80,'3413',300)]
for n,lo,la,e,km in P:
    t=Transformer.from_crs(4326,int(e),always_xy=True); x,y=t.transform(lo,la); B=box(x-km*500,y-km*500,x+km*500,y+km*500)
    F=[]; u='https://planetarycomputer.microsoft.com/api/stac/v1/search'
    F=g(u,{"collections":["sentinel-1-grd"],"intersects":{"type":"Point","coordinates":[lo,la]},"datetime":"2026-12-13T00:00:00Z/2026-12-28T00:00:00Z","limit":200})['features']
    O=collections.defaultdict(list)
    for f in F: O[(f['id'][:6],f['id'].split('_')[2][-2:] ,f['properties']['datetime'][:10],f['id'].split('_')[7],f['properties'].get('sat:relative_orbit'),f['properties'].get('sat:orbit_state'))].append(f)
    print(n,len(F))
    for k,L in O.items():
        a=None
        for f in L:
            try: s=tr(t.transform,shape(f['geometry'])).buffer(0); a=s if a is None else a.union(s)
            except Exception as x_: print(x_)
        print('  ',k,len(L),round(a.intersection(B).area/B.area,2) if a is not None else None)
