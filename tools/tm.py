import icemove as M, numpy as np, datetime as D; from pathlib import Path
H="n"; L=sorted(p.stem for p in (M.W/"n").glob("2*.tiff")); d=L[-1]; at={q:D.datetime.strptime(q,"%Y%m%d")+D.timedelta(hours=18) for q in L}; land=np.min([M.read("n",q) for q in L[-4:]],0)>100; B=Path("tm"); B.mkdir(exist_ok=True)
try: M.warmth("n",L,M.read("n",L[0]).shape)
except Exception as e: print("warmth",repr(e)[:120])
day,_,_=M.maker("n",at,{},B,land,[d],[d]); day(d); print([ (p.name,p.stat().st_size) for p in B.glob("*")])
