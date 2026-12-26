B=https://ftp.cpc.ncep.noaa.gov/NMME/realtime_anom
for m in CFSv2 CanESM5 GEM5.2_NEMO NCAR_CCSM4 NCAR_CESM1; do echo "== $m"; curl -s -m 60 $B/$m/2026120800/ | grep -oE '>[^<]*tmpsfc[^<]*</a>[^<]*(<[^>]*>[^<]*){0,4}' | sed 's/<[^>]*>/ /g' | head -5; done
F=$(curl -s $B/CFSv2/2026120800/ | grep -oE 'href="[^"]*tmpsfc[^"]*"' | sed 's/href="//;s/"//' | head -1); curl -s -o a.nc "$B/CFSv2/2026120800/$F"; curl -s -o b.nc $B/ENSMEAN/2026120800/NMME.tmpsfc.202612.ENSMEAN.anom.nc
curl -s -o g.nc https://downloads.psl.noaa.gov/Datasets/godas/pottmp.2026.nc; curl -s -r 0-0 -o /dev/null -w "%{http_code} 1982\n" https://downloads.psl.noaa.gov/Datasets/godas/pottmp.1982.nc; curl -s https://www.pmel.noaa.gov/tao/wwv/data/wwv.dat | (head -6; tail -3)
python3 - <<'P'
import netCDF4 as n
for f in ('a.nc','b.nc','g.nc'):
    try:
        d=n.Dataset(f); print(f,{k:(v.dimensions,v.shape,getattr(v,'units','')) for k,v in d.variables.items()}); print({k:str(d.getncattr(k))[:120] for k in d.ncattrs()})
        for k in d.variables:
            if d[k].ndim==1 and d[k].size<60: print(k,d[k][:])
    except Exception as e: print(f,e,open(f,'rb').read(200))
P
