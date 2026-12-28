cat > lb.py <<'P'
import urllib.request, io, pathlib, time
from PIL import Image
O=pathlib.Path("lb"); O.mkdir(exist_ok=True)
U="https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&TIME={d}&BBOX=-67.2,-65.5,-64.2,-57.5&CRS=EPSG:4326&LAYERS=MODIS_{s}_CorrectedReflectance_TrueColor&FORMAT=image/jpeg&WIDTH=1440&HEIGHT=1296"
for d,s in (("2002-01-30","Terra"),("2002-01-31","Terra"),("2002-02-17","Terra"),("2002-02-23","Terra"),("2002-03-05","Terra"),("2002-03-07","Terra"),("2002-03-17","Terra"),("2005-02-21","Terra"),("2022-01-16","Terra"),("2022-01-16","Aqua"),("2022-01-18","Aqua"),("2022-01-26","Terra"),("2024-03-04","Terra")):
    for _ in range(3):
        try: (O/f"{d}{s[0]}.jpg").write_bytes(urllib.request.urlopen(U.format(d=d,s=s),timeout=120).read()); break
        except Exception as e: print(d,e); time.sleep(5)
P
python lb.py; tar czf lb.tar.json lb; ls -la lb
