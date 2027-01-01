date -u
curl -s https://freegrasss.github.io/asif-hycom/euro/euro.json | head -c 1500; echo
curl -s https://freegrasss.github.io/asif-hycom/hycom.json | python3 -c "
import json,sys; d=json.load(sys.stdin); print(d['now'], d['ahead']); print('thick days', sorted(k[:10] for k in d.get('made',{}) if k.endswith('/thick'))[:3], '...', len([k for k in d.get('made',{}) if k.endswith('/thick')]))"
