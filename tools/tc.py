import numpy as np, icemove as M, newice as N
from pathlib import Path
q=np.load("tools/icemove/clim25.npz"); sea,A,S=q["sea"],q["area"]/1000.,q["seas"]; L=sorted(p.stem for p in (M.W/"n").glob("2*.tiff"))[-12:]
for w,f in (("old",lambda d:M.read("n",d)),("new",lambda d:M.filled("n",d))):
    print(w); 
    for d in L:
        c=N.coarse(f(d)); c=N.fill(c,c>100); m=(c>=15)&sea; print(d, round(float((A*m).sum())), {N.NAMES[n][:9]:round(float((A*m)[S==n].sum())) for n in (2,5,10,11,13,14)}, "no value", int((f(d)==111).sum()))
