cp ../tools/x_reading.py ../scripts/reading.py; cp ../tools/x_news_previews.json ../data/news_previews.json
timeout 700 python3 ../scripts/reading.py 2>&1 | grep -v "items$" | tail -30
python3 -c "
import json;d=json.load(open('../data/reading.json'))
for x in d['top']: print(x['date'],x.get('published'),x['source'],'|',x['title'][:90])
print({k:(len(d[k]),sum('published' in x for x in d[k])) for k in ('news','climate','nature','energy')})"
