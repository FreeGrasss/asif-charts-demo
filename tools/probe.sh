pip install -q "zarr>=3" gcsfs xarray tifffile scipy requests pandas pillow 2>&1 | tail -1
timeout 1200 python ../tools/gale.py
cd gale && tar cf - . | base64 -w0 > ../t.b64 && cd .. && python -c "
import json;json.dump({'t':open('t.b64').read()},open('try.tar.json','w'))"
