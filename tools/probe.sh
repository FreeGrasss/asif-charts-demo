curl -s -o c.zip https://download.geonames.org/export/dump/cities15000.zip; unzip -q c.zip; python3 - <<'P'
import json,csv
for l in open('cities15000.txt',encoding='utf8'): pass
P
cut -f2,3,4,5,6,8,9,15 cities15000.txt > cities15000.csv
