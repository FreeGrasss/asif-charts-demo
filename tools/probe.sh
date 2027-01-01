date -u; pip install -q numpy pillow scipy pyproj rasterio opencv-python-headless 2>&1 | tail -1
cat > /tmp/fl.py <<'P'
import sys, re; sys.path.insert(0, sys.argv[1]); import radar as R
from PIL import Image
R.PLACES.clear(); R.PLACES.update({"floe": ("floe", 171.3, 81.57, 3413, 300)})
L = R.passes("floe", "2026-12-01", "2027-01-02"); G = [l for l in L if R.cover("floe", l) > .2]; print(len(G), "with something", flush=True); last = ""
for l in G:
    k = re.sub(r"\D", "", l[0]["properties"]["datetime"])[:12]
    try: print("made", k, l[0]["id"][:3], round(R.make("floe", l, k), 2), flush=True); Image.open(f"radar/floe/{k}.webp").convert("L").save(f"/tmp/out_{k}.jpg", quality=82)
    except Exception as e: print("no", k, repr(e)[:200], flush=True)
P
O=$PWD; cd /tmp; timeout 1500 python /tmp/fl.py $O/../tools; cp /tmp/out_*.jpg $O/; ls -la $O
