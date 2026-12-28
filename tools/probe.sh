pip install -q requests rasterio pillow scipy; timeout 1700 python ../tools/kelp_maps.py; tar cf - kelp | base64 -w0 > t.b64; python -c "
import json;json.dump({'t':open('t.b64').read()},open('try.tar.json','w'))"
