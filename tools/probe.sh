pip install -q numpy pillow >/dev/null 2>&1
python3 - <<'P'
import re,subprocess,gzip,numpy as np
from PIL import Image
def g(u): r=subprocess.run(['curl','-sS','-L','--max-time','300',u],capture_output=True); return r.stdout
R='https://noaadata.apps.nsidc.org/NOAA/G02156/4km/'
l=sorted(set(re.findall(r'ims\d{7}_00UTC_4km_v[\d.]+\.asc\.gz',g(R+'2026/').decode('utf8','ignore')))); print(l[-3:])
t=gzip.decompress(g(R+'2026/'+l[-1])).decode('latin1').split('\n'); 
for x in t[:32]: print(x[:120])
rows=[x.strip() for x in t if len(x.strip())==6144 and set(x.strip())<=set('01234')]; print(len(rows),len(t))
a=np.array([list(map(int,r)) for r in rows],np.uint8); print(np.bincount(a.ravel())); Image.fromarray(a).save('ims4.png')
P
