H=https://freegrasss.github.io/asif-hycom
for u in 2026-12-05/drift 2026-12-20/drift 2026-12-20/S_drift 2026-12-28/drift 2026-12-28/S_drift 2026-12-28/thick 2026-12-29/thick 2027-01-02/thick; do echo "$u $(curl -s -o /dev/null -w '%{http_code}' $H/$u.webp)"; done
curl -s $H/hycom.json | python3 -c "
import json,sys; j=json.load(sys.stdin); print(j['updated'] if 'updated' in j else '',j['now'],list(j['fields'])); [print(k,len(v['days']),v['days'][0],v['days'][-1],v.get('dir')) for k,v in j['fields'].items()]"
