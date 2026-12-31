pip install -q rasterio pyproj opencv-python-headless scipy pillow numpy 2>&1 | tail -1
T="$(cd "$(dirname "$0")" && pwd)"
timeout 1500 python $T/gibs9.py
timeout 4500 python $T/shack.py
rm -f radar/shack/s/*; ls -la radar/shack vis | head -80
