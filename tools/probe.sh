curl -s -o c.zip https://download.geonames.org/export/dump/cities15000.zip; curl -s -o co.txt https://download.geonames.org/export/dump/countryInfo.txt; ls -la c.zip co.txt; unzip -q c.zip; wc -l cities15000.txt
python3 - <<'P'
import json
C={l.split('\t')[0]:l.split('\t')[4] for l in open('co.txt',encoding='utf8') if l[0]!='#'}
o=[]
for l in open('cities15000.txt',encoding='utf8'):
    f=l.rstrip('\n').split('\t'); o.append([f[1],f[2] if f[2]!=f[1] else '',f[8],round(float(f[5]),2),round(float(f[4]),2),int(f[14] or 0),f[7],f[3]])
json.dump({'countries':C,'cities':o},open('cities.json','w'),ensure_ascii=False,separators=(',',':')); print(len(o))
P
