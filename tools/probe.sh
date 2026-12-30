python3 - <<'P'
import ftplib
f=ftplib.FTP("ftp.awi.de",timeout=60); f.login()
def ls(p):
    try: return [x.split("/")[-1] for x in f.nlst(p)]
    except Exception as e: return repr(e)[:80]
for p in ("/sea_ice","/sea_ice/product","/sea_ice/product/amsr2","/sea_ice/product/amsre","/sea_ice/product/amsr2/v110","/sea_ice/product/amsr2/v110/nh"): print(p,ls(p))
P
for u in https://data.seaice.uni-bremen.de/ https://data.seaice.uni-bremen.de/amsre/asi_daygrid_swath/n6250/2007/ https://data.seaice.uni-bremen.de/amsre/asi_daygrid_swath/n6250/2007/sep/Arctic/ https://data.seaice.uni-bremen.de/robots.txt; do echo "== $u"; curl -s -m 30 $u | sed 's/<[^>]*>/ /g' | tr -s ' \n' | head -c 700; echo; done
