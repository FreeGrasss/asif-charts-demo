pip install -q numpy pillow scipy netCDF4 h5py tifffile imagecodecs opencv-python-headless eccodes 2>&1 | tail -1
rm -rf g; mkdir g; cp ../tools/icemove.py ../tools/ice.py ../tools/globe.py g/; cd g; mkdir -p site/ice; echo '{}' > site/ice/ice.json
time python icemove.py n s; cat site/ice/ice.json | cut -c1-1200; du -sh site work_move; ls -la site/ice/m | head -40; ls -la site/ice/m/way | tail -8
cd ..; tar czf im.csv -C g/site ice; tar czf wm.csv -C g work_move; rm -rf g; ls -la *.csv | grep "im\|wm"
