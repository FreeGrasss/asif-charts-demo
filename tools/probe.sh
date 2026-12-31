pip install -q rasterio pyproj opencv-python-headless scipy pillow numpy 2>&1 | tail -1
T="$(cd "$(dirname "$0")" && pwd)"
timeout 2600 python $T/c41.py
