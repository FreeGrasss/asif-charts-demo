H=https://freegrasss.github.io/asif-hycom/euro; curl -s $H/euro.json; echo; python3 - <<'P'
import urllib.request,json,base64
H="https://freegrasss.github.io/asif-hycom/"; g=lambda u:urllib.request.urlopen(H+u).read(); j=json.loads(g("euro/euro.json")); o={"euro.json":base64.b64encode(g("euro/euro.json")).decode()}
for d in j["list"][2:5]: o[d]=base64.b64encode(g(f"euro/{d}.webp")).decode()
json.dump({"p":o},open("try.json","w"))
P
curl -s https://freegrasss.github.io/asif-globe/test/ | grep -o 'globe.js?v=[0-9]*'; curl -s https://freegrasss.github.io/asif-globe/test/globe.js | grep -c '    euro: {'
