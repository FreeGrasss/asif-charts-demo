pip install -q numpy tifffile imagecodecs pandas openpyxl scipy >/dev/null 2>&1
mkdir -p ../data/masks ../scripts masks; cp ../tools/x_masks.py ../scripts/masks.py; rm -rf masks/history masks/now.json
curl -s -f -o one.tif https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/geotiff/2026/12_Dec/N_20261224_concentration_v4.0.tif; curl -s -f -o m.msk https://noaadata.apps.nsidc.org/NOAA/G02135/seaice_analysis/Arctic_region_mask_Meier_AnnGlaciol2007.msk
python3 ../tools/index.py ../tools/masks25.npz one.tif m.msk ../data/masks/index25.npz
timeout 2300 python3 ../scripts/masks.py --history; python3 ../scripts/masks.py
python3 - <<'P'
import tarfile,io,base64,json
b=io.BytesIO(); t=tarfile.open(fileobj=b,mode='w:gz',compresslevel=9); t.add('masks/history'); t.add('masks/now.json'); t.add('../data/masks/index25.npz',arcname='index25.npz'); t.close(); json.dump(base64.b64encode(b.getvalue()).decode(),open('hist.json','w'))
P
