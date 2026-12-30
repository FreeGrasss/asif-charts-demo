pip install -q numpy pillow scipy netCDF4 h5py tifffile imagecodecs opencv-python-headless eccodes 2>&1 | tail -1
rm -rf g; mkdir g; cp ../tools/icemove.py ../tools/ice.py ../tools/globe.py g/; cd g; mkdir -p site/ice; echo '{}' > site/ice/ice.json
time python icemove.py n 2>&1 | grep -v "no wind"; cut -c1-300 site/ice/ice.json; ls site/ice/m | wc -l
cd ..; tar czf im.csv -C g/site ice; rm -rf g; ls -la im.csv
