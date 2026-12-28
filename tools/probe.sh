pip install -q scipy netCDF4 2>&1 | tail -1
cp ../tools/ice_maps.py ../tools/polar.py . ; python3 - <<'P'
import sys,datetime as dt,base64,json,re,tarfile,io,pathlib
sys.path.insert(0,'.'); import ice_maps as m
print(m.OSI,m.OSI_CAT)
pathlib.Path('zz').mkdir(exist_ok=True); n=0
for b in range(6):
    d=dt.date.today()-dt.timedelta(b)
    try: r=m.osi_file('conc',d); print(d,'conc',len(r) if r else None)
    except Exception as e: r=None; print(d,'conc',repr(e)[:200])
    if r and n<1: open(f'zz/conc-{d}.nc','wb').write(r); n+=1
    cat=m.fetch(m.OSI_CAT.format(kind='drift_lr/merged',y=d.year,m=d.month),tries=2); s=(cat or b'').decode(errors='ignore'); nn=sorted(set(re.findall(r'ice_drift_nh_[\w.-]*-'+d.strftime('%Y%m%d')+r'1200\.nc',s))); print(d,nn)
    if nn and b<4:
        r=m.fetch(m.OSI.format(kind='drift_lr/merged',y=d.year,m=d.month)+nn[0],tries=2)
        if r: open(f'zz/drift-{d}.nc','wb').write(r)
b=io.BytesIO(); t=tarfile.open(fileobj=b,mode='w:gz'); t.add('zz'); t.close(); json.dump(base64.b64encode(b.getvalue()).decode(),open('try.tar.json','w')); print(len(b.getvalue()))
P
