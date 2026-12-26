pip install -q numpy tifffile imagecodecs pandas openpyxl scipy >/dev/null 2>&1
mkdir -p ../data/masks ../scripts masks; cp ../tools/x_masks.py ../scripts/masks.py; rm -rf masks/history masks/now.json
curl -s -f -o one.tif https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/geotiff/2026/12_Dec/N_20261224_concentration_v4.0.tif; python3 ../tools/index.py ../tools/masks25.npz one.tif ../data/masks/index25.npz
python3 - <<'P'
import sys; sys.path.insert(0,'../scripts')
import masks as M,pandas as pd,numpy as np
O=["central_arctic","canadian_archipelago","beaufort_sea","chukchi_sea","bering_sea","east_siberian_sea","laptev_sea","kara_sea","barents_sea","greenland_sea","baffin_bay","gulf_of_st_lawrence","hudson_bay","sea_of_okhotsk"]
d=pd.read_csv('../tools/x_reg.csv').set_index('date'); own=M.official()
days,out=M.many([(k,v) for k,v in sorted(own.items()) if k[:4] in('2012','2025')]); print(len(days),out)
for w in (0,1):
    for i,n in enumerate(O):
        s=pd.Series({k:v['nsidc2007'][2*i+w] for k,v in days.items()},dtype=float); r=s.rolling(5).mean(); x=pd.concat([r,d[f"{n}_{('extent','area')[w]}_km2"]/1000],axis=1).dropna(); x=x[[k[5:]>'01-05' for k in x.index]]; e=x.iloc[:,0]-x.iloc[:,1]; print(('ext','area')[w],n,'mean %.2f max %.2f'%(e.mean(),e.abs().max()))
P
