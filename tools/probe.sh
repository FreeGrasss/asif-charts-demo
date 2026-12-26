pip install -q netCDF4 numpy >/dev/null 2>&1
python3 - <<'P'
import ftplib,io,netCDF4,numpy as np,urllib.request
f=ftplib.FTP('osisaf.met.no',timeout=60); f.login()
for d in ('/reprocessed/ice','/reprocessed/ice/conc-cont-reproc-amsr/v3p0/2025/03'):
    print(d,[x.rsplit('/',1)[-1] for x in f.nlst(d)][:14])
D={}
for n,p in (('ssmis','/reprocessed/ice/conc-cont-reproc/v3p0/2025/03/ice_conc_nh_ease2-250_icdr-v3p0_202503151200.nc'),('amsr','/reprocessed/ice/conc-cont-reproc-amsr/v3p0/2025/03/ice_conc_nh_ease2-250_icdr-v3p0-amsr_202503151200.nc')):
    b=io.BytesIO(); f.retrbinary('RETR '+p,b.write); d=netCDF4.Dataset('x',memory=b.getvalue()); D[n]=d
    print(n,list(d.variables),{k:str(getattr(d,k))[:700] for k in d.ncattrs() if k in('title','comment','summary','product_id','references','history')})
    v=np.ma.filled(d['ice_conc'][0].astype(float),np.nan); s=np.ma.filled(d['status_flag'][0],0); print(' >=15:',np.nansum(v>=15)*625/1e6,'>=1',np.nansum(v>=1)*625/1e6,'nan',np.isnan(v).sum(),'flags',{int(k):int((s==k).sum()) for k in np.unique(s)}, getattr(d['status_flag'],'flag_descriptions','')[:900], getattr(d['status_flag'],'flag_meanings',''))
    for w in d.variables:
        if 'raw' in w: r=np.ma.filled(d[w][0].astype(float),np.nan); q=np.where(np.isfinite(r),r,v); print(' raw merged >=15',np.nansum(q>=15)*625/1e6)
P
