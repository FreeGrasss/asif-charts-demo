pip install -q pandas >/dev/null 2>&1
B=https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv
for f in since1980 last3years; do curl -s -f -L -m 800 -o $f.csv $B/ibtracs.$f.list.v04r01.csv; ls -la $f.csv; done
python3 - <<'P'
import pandas as pd,json
C=['SID','SEASON','BASIN','NAME','ISO_TIME','NATURE','LAT','LON','WMO_WIND','WMO_PRES','USA_WIND','USA_PRES','TRACK_TYPE','BOM_WIND','TOKYO_WIND','NADI_WIND']
out={}
for f,a,b in (('since1980','1996-12-10','1997-04-05'),('last3years','2026-03-20','2026-05-05')):
    d=pd.read_csv(f+'.csv',usecols=C,skiprows=[1],low_memory=False,keep_default_na=False); d=d[(d.ISO_TIME>=a)&(d.ISO_TIME<=b+' 23')]; d['LAT']=d.LAT.astype(float); d['LON']=d.LON.astype(float)%360; d=d[(d.LON>110)&(d.LON<290)]
    for s,g in d.groupby('SID'):
        w=[max([float(x) for x in (r.WMO_WIND,r.USA_WIND,r.BOM_WIND,r.TOKYO_WIND,r.NADI_WIND) if x.strip()] or [0]) for r in g.itertuples()]
        print(s,g.NAME.iloc[0],g.TRACK_TYPE.iloc[0],g.ISO_TIME.iloc[0],g.ISO_TIME.iloc[-1],'max',max(w),'start',g.LAT.iloc[0],g.LON.iloc[0],'end',g.LAT.iloc[-1],g.LON.iloc[-1])
        out[s]={'name':g.NAME.iloc[0],'p':[[t,la,lo,q] for t,la,lo,q in zip(g.ISO_TIME,g.LAT,g.LON,w) if t[11:13] in('00','06','12','18')]}
json.dump(out,open('storms.json','w'))
P
rm -f since1980.csv last3years.csv
