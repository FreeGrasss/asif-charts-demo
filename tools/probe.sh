cat > rd.py <<'P'
import urllib.request, urllib.error, time
R = {"com": "https://rdap.verisign.com/com/v1/domain/", "net": "https://rdap.verisign.com/net/v1/domain/", "org": "https://rdap.publicinterestregistry.org/rdap/domain/", "earth": "https://rdap.identitydigital.services/rdap/domain/", "world": "https://rdap.identitydigital.services/rdap/domain/", "live": "https://rdap.identitydigital.services/rdap/domain/"}
N = "livingglobe thelivingglobe storyglobe globestories earthtold turntheearth spintheearth spintheglobe watchtheearth earthunfolds blueandwhite oneblueearth thisblueearth thisishome ourblueglobe earthinyourhand earthinyourhands handfulofearth openglobe freeglobe globefree earthpulse pulseofearth earthasitis theearthlive earthlive earthstories earthlight holdtheearth heldearth wholeearthlive smallearth littleearth lonelyblue onlyhome theonlyhome onlyearth theonlyearth onlyoneearth thewholeearth homeglobe earthtoday theearthtoday earthnow iceandearth iceglobe turningearth theturningearth wanderingearth earthspins roundearth seetheearth lookatearth askearth askearthnow heyearth helloearth dearearth worldinmotion earthinmotion globeinmotion movingearth livingearth thelivingearth breathingearth thebreathingearth asifcharts asifglobe asif".split()
import json
for n in N:
    out = []
    for t, u in R.items():
        for k in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(u + f"{n}.{t}", headers={"Accept": "application/rdap+json", "User-Agent": "asif-charts name check"}), timeout=20) as r: r.read(); out.append("-"); break
            except urllib.error.HTTPError as e:
                if e.code == 404: out.append("FREE." + t); break
                if e.code == 429: time.sleep(5); continue
                out.append(f"?{e.code}"); break
            except Exception as e: time.sleep(2)
        else: out.append("?")
        time.sleep(.25)
    print(n, " ".join(out), flush=True)
P
timeout 1500 python3 rd.py
