pip install -q rasterio pyproj scipy opencv-python-headless pillow | tail -1; RADAR=2.6 python ../tools/radar.py | tail -2; tar cf rl.tar.json radar; ls -la rl.tar.json
