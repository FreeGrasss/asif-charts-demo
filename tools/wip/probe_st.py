"""Try-lane probe: where can station temperatures still be had, day by day?"""
import subprocess, re

def get(url, out="/dev/null", t=120):
    r = subprocess.run(["curl", "-s", "-L", "-m", str(t), "-A", "ASIF Charts (forum.arctic-sea-ice.net)", "-w", "%{http_code} %{size_download}", "-o", out, url], capture_output=True, text=True)
    return r.stdout.strip()

print("=== METAR, latest report per station (NOAA NWS)")
for icao in ("ENSB ENAS ENJA ENBJ ENTC CYLT CWEU CYEU CYRB CYCB CYFB PABR PASC PAOT PAOM BGTL BGGH BGKK BGSF BGCO BGDH BGNO BGQQ BGUK BGJN "
             "UHMP UESO UEST UOOO ULMM USDD UHMA ULAA UERR BIAR BIKF "
             "NZSP NZCM NZFX NZWD NZIR SAWB SCRM EGAR YWKS SAYE NZTB SCGZ EGYP SAWH SCCI").split():
    res = get(f"https://tgftp.nws.noaa.gov/data/observations/metar/stations/{icao}.TXT", "m.txt")
    try:
        txt = open("m.txt", errors="replace").read().strip().replace("\n", " | ")
    except Exception:
        txt = ""
    print(icao, res.split()[0], txt[:110] if res.startswith("200") else "")
print("cycles 12Z:", get("https://tgftp.nws.noaa.gov/data/observations/metar/cycles/12Z.TXT", "c.txt"))
try:
    c = open("c.txt", errors="replace").read()
    print("  reports in the file:", c.count("\n\n"), " ENSB:", len(re.findall(r"\nENSB ", c)), " NZSP:", len(re.findall(r"\nNZSP ", c)))
    for m in re.findall(r"\n(\d{4}/\d\d/\d\d \d\d:\d\d)\n(ENSB [^\n]*)", c)[:3]:
        print("  ", m)
except Exception as e:
    print("  ", e)

print("=== GHCN-Daily: how fresh per station")
st = open("st.txt", errors="replace").read().splitlines() if get("https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt", "st.txt", 300).startswith("200") else []
want = {"01008": "Svalbard Airport", "01007": "Ny-Alesund", "71082": "Alert", "71917": "Eureka", "70026": "Utqiagvik", "04320": "Danmarkshavn", "04312": "Nord",
        "04202": "Pituffik", "21824": "Tiksi", "20674": "Dikson", "20069": "Vize", "21432": "Kotelny", "21982": "Wrangel", "22113": "Murmansk",
        "89009": "South Pole", "89606": "Vostok", "89664": "McMurdo", "89611": "Casey", "89022": "Halley", "89002": "Neumayer", "89062": "Rothera", "88963": "Esperanza"}
for line in st:
    wmo = line[80:85].strip()
    if wmo in want:
        gid = line[:11]
        res = get(f"https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/{gid}.csv", "g.csv", 200)
        try:
            rows = open("g.csv", errors="replace").read().splitlines()
            head = rows[0].replace('"', "").split(",")
            last = rows[-1].replace('"', "").split(",")
            print(f"{want[wmo]:18s} {gid} {res} rows {len(rows)} first {rows[1].split(',')[1]} last {last[1]} cols {[h for h in head if h in ('TMAX','TMIN','TAVG')]}")
        except Exception as e:
            print(want[wmo], gid, res, e)
