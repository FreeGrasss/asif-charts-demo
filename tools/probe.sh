cp ../tools/{polar,ice_maps,buoys}.py ../scripts/; cp ../tools/land-antarctica-mask.png ../data/; [ -f ../data/land-antarctica.webp ] || cp ../tools/land-antarctica.webp ../data/; cp -n ../tools/land-arctic-wide*.webp ../data/; pip install -q scipy | tail -1
python - <<'P'
import sys; sys.path.insert(0,'../scripts')
import ice_maps,json,pathlib
s={}
pathlib.Path('antarctic').mkdir(exist_ok=True)
ice_maps.OUT=pathlib.Path('antarctic'); ice_maps.CACHE=ice_maps.OUT; ice_maps.nsidc_maps(s,'south'); print(s)
ice_maps.OUT=pathlib.Path('maps'); ice_maps.CACHE=ice_maps.OUT; ice_maps.nsidc_maps(s,'north'); print(s)
P
python ../scripts/buoys.py 2>&1 | tail -4
tar cf m.tar.json antarctic/*.webp buoys/*.webp "maps/NSIDC change 7 days small.webp"
