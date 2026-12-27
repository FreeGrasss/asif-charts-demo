pip install -q pandas matplotlib numpy 2>&1 | tail -1; mkdir -p w/climate; cd w; python ../../scripts/look.py ../../scripts/climate.py 2>&1 | tail -5; cat climate/*status.json; cp climate/*.png ..
