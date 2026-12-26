pip install -q numpy tifffile imagecodecs pandas openpyxl >/dev/null 2>&1
mkdir -p ../data/masks ../scripts masks; cp ../tools/masks25.npz ../data/masks/; cp ../tools/x_masks.py ../scripts/masks.py; rm -rf masks/history masks/now.json
date; timeout 5400 python3 ../scripts/masks.py --history; date; python3 ../scripts/masks.py
python3 - <<'P'
import tarfile,io,base64,json,glob
b=io.BytesIO(); t=tarfile.open(fileobj=b,mode='w:gz',compresslevel=9); t.add('masks/history'); t.add('masks/now.json'); t.close(); d=b.getvalue(); print(len(d)); json.dump(base64.b64encode(d).decode(),open('hist.json','w'))
P
