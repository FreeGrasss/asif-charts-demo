R=repos/asif-charts/asif-charts.github.io; rm -rf /tmp/vz; mkdir -p /tmp/vz; cd /tmp/vz; id=$(gh api $R/releases/tags/films --jq '.assets[]|select(.name=="voice-elnino.zip")|.id'); gh api -H "Accept: application/octet-stream" $R/releases/assets/$id > v.zip && unzip -qo v.zip; python3 - <<'E'
import json,glob,wave
n={}
for f in glob.glob('note-*.json'): n.update(json.load(open(f)))
t=0
for k in sorted(n):
    w=wave.open(k+'.wav'); d=w.getnframes()/w.getframerate(); t+=d; words=sum(len(q[2].split()) for q in n[k]); pace=d/words
    if pace>.62 or pace<.28: print('PACE',k,round(pace,2),round(d,1))
    for s,tr,a,h in n[k]:
        if s<.97: print(k,s,tr,'|',a,'|',h)
print(len(n),'lines',round(t),'seconds')
E
