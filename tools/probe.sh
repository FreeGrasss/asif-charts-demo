pip install -q numpy netCDF4 2>&1 | tail -1; O=$PWD; B=https://noaa-cdr-ocean-heat-content-pds.s3.amazonaws.com; cd /tmp; for f in yearly pentad monthly; do curl -sf -o $f.nc $B/data/derived/heat_content_anomaly_0-2000_$f.nc; done; ls -la *.nc; python - <<'Q'
import netCDF4 as nc, numpy as np
for f in ("yearly","pentad","monthly"):
    d=nc.Dataset(f+".nc"); print("=====",f); print({k:str(getattr(d,k))[:300] for k in d.ncattrs()})
    for v in d.variables.values(): print(v.name, v.dimensions, v.shape, {k:str(getattr(v,k))[:160] for k in v.ncattrs() if k not in ("_FillValue",)})
    h=[v for v in d.variables.values() if v.ndim==4][0]; a=np.ma.filled(h[:,0].astype("f4"),np.nan); t=np.array(d["time"][:]); print(h.name,a.shape,t[:3],t[-3:],np.nanmin(a),np.nanmax(a))
    if f!="monthly": np.savez_compressed("/tmp/"+f+".npz",a=a,t=t,lat=np.array(d["lat"][:]),lon=np.array(d["lon"][:]))
    out={v.name:[None if not np.isfinite(x) else round(float(x),3) for x in np.ma.filled(v[:].astype("f8"),np.nan)] for v in d.variables.values() if v.ndim==1 and "_WO" in v.name or v.name=="time"}; import json; json.dump(out,open(f"/tmp/{f}_line.json","w"))
Q
cp yearly.npz $O/yearly.npz.json; cp pentad.npz $O/pentad.npz.json; cp *_line.json $O/; ls -la $O/*.npz.json
