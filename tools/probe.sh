pip install -q rasterio pyproj opencv-python-headless scipy pillow numpy 2>&1 | tail -1
T="$(cd "$(dirname "$0")" && pwd)"
timeout 2500 python $T/shack.py
ls -la shack_*
