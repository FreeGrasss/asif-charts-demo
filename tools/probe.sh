cat > rd.py <<'P'
import urllib.request, urllib.error, time, json, socket
B = {t: s[1][0] for s in json.load(urllib.request.urlopen("https://data.iana.org/rdap/dns.json", timeout=30))["services"] for t in s[0]}
print({t: B.get(t) for t in ("com", "net", "org", "earth", "world", "live", "blue", "info", "space", "one", "eu", "be")}, flush=True)
def who(h, q):
    s = socket.create_connection((h, 43), timeout=15); s.sendall((q + "\r\n").encode()); o = b""
    while True:
        b = s.recv(4096)
        if not b: break
        o += b
    return o.decode("utf8", "replace")
def ask(d):
    t = d.rsplit(".", 1)[1]
    if t in ("eu", "be"):
        try: o = who({"eu": "whois.eu", "be": "whois.dns.be"}[t], d); return "FREE" if "Status:\tAVAILABLE" in o or "Status: AVAILABLE" in o else "taken" if "NOT AVAILABLE" in o or "Registrar" in o else "? " + o[-80:].replace("\n", " ")
        except Exception as e: return "? " + str(e)[:40]
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(B[t].rstrip("/") + "/domain/" + d, headers={"Accept": "application/rdap+json", "User-Agent": "Mozilla/5.0 asif-charts name check"}), timeout=20) as r: j = json.load(r); return "taken " + next((e["eventDate"][:10] for e in j.get("events", []) if e["eventAction"] == "registration"), "")
        except urllib.error.HTTPError as e:
            if e.code == 404: return "FREE"
            if e.code == 429: time.sleep(6); continue
            return f"?{e.code}"
        except Exception as e: time.sleep(2)
    return "?"
print("control google.earth", ask("google.earth"), "| google.blue", ask("google.blue"), "| dns.eu", ask("eurid.eu"), "| vrt.be", ask("vrt.be"), flush=True)
for n in "tinybluedot ourtinybluedot thetinybluedot atinybluedot bluedot thebluedot ourbluedot ourbluedots bluedotglobe livingbluedot palebluedot thisbluedot onebluedot heybluedot".split():
    print(n, " | ".join(f".{t} {ask(n + '.' + t)}" for t in ("com", "org", "net", "earth", "world", "live", "space", "info", "eu", "be") if not time.sleep(.2)), flush=True)
for d in "tinydot.blue ourtinydot.blue thetinydot.blue our.blue ourearth.blue earthis.blue tinyearth.blue dot.blue tiny.blue our-tiny-blue-dot.org our-tiny-blue-dot.com tiny-blue-dot.org tiny-blue-dot.com turntheearth.earth spintheearth.earth heyearth.earth asif-charts.org asifcharts.earth asif-charts.com".split(): print(d, ask(d), flush=True); time.sleep(.3)
P
timeout 1500 python3 rd.py
