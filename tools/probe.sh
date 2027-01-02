pip install -q tifffile imagecodecs netCDF4 scipy numpy 2>&1 | tail -1; cp ../tools/masks.py ../tools/masks_more.py ../scripts/; mkdir -p ../data/masks; cp ../tools/index25.npz ../tools/masks25.npz ../data/masks/; python ../scripts/masks_more.py --history bremen 2026 2>&1 | tail -12
python - <<'Q'
import json
h=json.load(open("masks/bremen/nsidc2023/5.json")); print(min(h),max(h),sum(v is not None for v in h["2026"]["e"]))
Q
tar czf masks_c.tgz.json masks/bremen masks/glance; ls -la masks_c.tgz.json
