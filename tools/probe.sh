mkdir -p m; cd m; B=https://freegrasss.github.io/asif-globe; curl -s -o air.json $B/air.json; curl -s -o weather.json $B/weather.json
python3 - <<'P'
import json; j=json.load(open('air.json')); print(j['run'],j['gas']['ch4']); open('l','w').write("\n".join("ch4"+f[1]+".webp" for f in j['frames'][:20]))
P
for f in $(cat l); do curl -s -f -O $B/$f || echo no $f; done; ls | head -5; cd ..; tar cf m.tar.json m
