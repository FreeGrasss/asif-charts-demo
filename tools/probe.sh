python3 - <<'P'
import urllib.request,json
for n in ["natlan","world2"]:
    d=json.loads(urllib.request.urlopen(urllib.request.Request(f"https://climatereanalyzer.org/clim/sst_daily/json_2clim/oisst2.1_{n}_sst_day.json",headers={"User-Agent":"ASIF-Charts"}),timeout=90).read())
    for x in d:
        if x['name']=='2026': print(n,[i+1 for i,v in enumerate(x['data']) if v is None],x['data'][335:])
P
