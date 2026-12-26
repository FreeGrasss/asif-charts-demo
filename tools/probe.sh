pip install -q pandas matplotlib numpy >/dev/null 2>&1
sed 's/^if __name__.*/if False:/' ../tools/tara.py > tt.py
python3 - <<'P'
import sys; sys.path.insert(0,'.'); import tt
for b in tt.find_buoys():
    try: f=tt.load(b)
    except Exception as e: print(b,e); continue
    for n,d in f.items(): print(b,n,len(d),d['time'].min(),d['time'].max(),list(d.columns)[:14])
P
