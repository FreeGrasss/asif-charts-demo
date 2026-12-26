import os, re, subprocess, pathlib, numpy as np, xarray as xr
n=pathlib.Path.home()/".netrc"; n.write_text(f"machine urs.earthdata.nasa.gov login {os.environ['EARTHDATA_USERNAME']} password {os.environ['EARTHDATA_PASSWORD']}\n"); n.chmod(0o600)
B="https://daacdata.apps.nsidc.org/pub/DATASETS/nsidc0780_seaice_masks_v1/"
def get(u,f):
    subprocess.run(["curl","-s","-n","-L","-b","/tmp/cj","-c","/tmp/cj","--max-time","200","-o",f,u],check=True); return f
out={}
def walk(u,d=0):
    t=open(get(u,"l.html"),errors="replace").read()
    for h in re.findall(r'href="([^"?]+)"',t):
        h=h.replace(u,"").replace(u[u.index("/pub"):],"")
        if not h or h.startswith(("/","http","..","java","#")): continue
        print("  "*d+h)
        if h.endswith("/") and d<3: walk(u+h,d+1)
        elif h.endswith(".nc") and re.search("25(\\.0)?km",h) and "EASE" not in h.upper():
            x=xr.open_dataset(get(u+h,"m.nc"),decode_cf=False)
            for v in x.data_vars:
                print(h,v,x[v].shape,{k:str(s)[:1100] for k,s in x[v].attrs.items() if "flag" in k or "name" in k})
                if x[v].ndim==2: out[h[:-3]+"|"+v]=x[v].values
walk(B); np.savez_compressed("n2023.npz",**out); os.rename("n2023.npz","n2023.npz.json"); os.remove(n)
