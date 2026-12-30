pip install -q numpy pillow scipy tifffile imagecodecs opencv-python-headless 2>&1 | tail -1
rm -rf g; mkdir -p g/tools/icemove; cp ../tools/icemove.py ../tools/ice.py ../tools/globe.py g/; cp ../tools/history.py g/tools/icemove/; cd g
python tools/icemove/history.py n 2013 2013-01-10; python tools/icemove/history.py n 2012 2012-07-03
ls -la hist | head; ls hist/maps | head -40; cat hist/*.json | cut -c1-900
cd ..; tar czf hi.csv -C g/hist maps; rm -rf g
