pip install -q numpy tifffile imagecodecs pandas openpyxl scipy >/dev/null 2>&1
mkdir -p ../data/masks ../scripts masks; cp ../tools/x_masks.py ../scripts/masks.py
curl -s -f -o one.tif https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/geotiff/2026/12_Dec/N_20261224_concentration_v4.0.tif; curl -s -f -o m.msk https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/Arctic_region_mask_Meier_AnnGlaciol2007.msk
curl -s https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/ | grep -o 'href="[^"]*"'
python3 ../tools/index.py ../tools/masks25.npz one.tif ../data/masks/index25.npz
python3 - <<'P'
import sys,json; sys.path.insert(0,'../scripts')
import masks as M,pandas as pd,numpy as np,tifffile
raw=np.frombuffer(open('m.msk','rb').read(),np.uint8)[-448*304:].reshape(448,304); T={15:1,14:2,13:3,12:4,3:5,11:6,10:7,9:8,8:9,7:10,6:11,5:12,4:13,2:14}
r=np.zeros_like(raw)
for a,b in T.items(): r[raw==a]=b
q=tifffile.imread('one.tif'); wet=(q!=2530)&(q!=2540); mine=M.MASKS['nsidc2007']; dif=(r!=mine)&wet; print('differ',dif.sum(),'raw codes there',np.unique(raw[dif],return_counts=True))
from collections import Counter; print(Counter((int(raw[i,j]),int(mine[i,j])) for i,j in zip(*np.nonzero(dif))).most_common(20))
M.MASKS['nsidc2007']=r
O=["central_arctic","canadian_archipelago","beaufort_sea","chukchi_sea","bering_sea","east_siberian_sea","laptev_sea","kara_sea","barents_sea","greenland_sea","baffin_bay","gulf_of_st_lawrence","hudson_bay","sea_of_okhotsk"]
d=pd.read_csv('../tools/x_reg.csv').set_index('date'); own=M.official()
days,out=M.many([(k,v) for k,v in sorted(own.items()) if k[:4] in('2012',)]); print(len(days),out)
for w in (0,1):
    for i,n in enumerate(O):
        s=pd.Series({k:v['nsidc2007'][2*i+w] for k,v in days.items()},dtype=float); a=s.rolling(5).mean(); x=pd.concat([a,d[f"{n}_{('extent','area')[w]}_km2"]/1000],axis=1).dropna(); x=x[[k[5:]>'01-05' for k in x.index]]; e=x.iloc[:,0]-x.iloc[:,1]; print(('ext','area')[w],n,'mean %.2f max %.2f'%(e.mean(),e.abs().max()))
np.savez_compressed('r.npz',r=r); import base64; json.dump(base64.b64encode(open('r.npz','rb').read()).decode(),open('raw2007.json','w'))
P
