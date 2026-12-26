pip install -q pandas pillow requests >/dev/null 2>&1
mkdir -p w/scripts w/data w/charts; cp ../tools/reading.py w/scripts/; cp ../data/picks.json w/data/ 2>/dev/null; cd w/charts; timeout 600 python3 ../scripts/reading.py > log.txt 2>&1; tail -3 log.txt
python3 - <<'P'
import json
d=json.load(open('../data/reading.json'))
for k in ('top','news','climate','nature','energy'):
    print('==',k,len(d[k])); [print('  ',q.get('outlets'),'|',q['title'][:100],'|',q.get('source')) for q in d[k]]
P
