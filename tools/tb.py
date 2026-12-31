import urllib.request; from pathlib import Path
for n in ("ice/m/new.json","ice/m/new.webp"): p=Path("site")/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(urllib.request.urlopen("https://freegrasss.github.io/asif-globe/"+n,timeout=60).read())
