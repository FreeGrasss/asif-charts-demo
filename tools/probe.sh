H=https://freegrasss.github.io/asif-globe
curl -s $H/ice/ice.json | python3 -c "
import json,sys; j=json.load(sys.stdin); print({k:(len(v),v[0],v[-1]) for k,v in j['drift'].items()}, j['driftframe'])"
curl -s https://asif-charts.github.io/earth.html | grep -o "Danish Meteorological Institute"; curl -s https://asif-charts.github.io/data/changes.json | grep -c "Icebergs on the globe"
