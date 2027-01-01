date -u; pip install -q numpy pillow scipy pyproj rasterio opencv-python-headless 2>&1 | tail -1
cat > /tmp/fl.py <<'P'
import sys, re, datetime as dt; sys.path.insert(0, sys.argv[1]); import radar as R
R.PLACES.clear(); R.PLACES.update({"floe": ("floe", 171.3, 81.57, 3413, 260), "wide": ("wide", 171.3, 81.57, 3413, 700)})
for p, a in (("floe", "2026-11-20"), ("wide", "2026-12-15")):
    L = R.passes(p, a, "2027-01-02"); print(p, len(L), "passes", flush=True)
    for l in L[:60]: print("  ", l[0]["properties"]["datetime"][:16], l[0]["id"][:16], len(l), round(R.cover(p, l), 2), flush=True)
    if p == "floe": G = [l for l in L if R.cover(p, l) > .35]
n = 0
for l in G:
    if n > 7: break
    k = re.sub(r"\D", "", l[0]["properties"]["datetime"])[:12]
    try: print("made", k, round(R.make("floe", l, k), 2), flush=True); n += 1
    except Exception as e: print("no", k, repr(e)[:200], flush=True)
P
O=$PWD; cd /tmp; python /tmp/fl.py $O/../tools; cp /tmp/radar/floe/*.webp $O/ 2>/dev/null; ls $O
