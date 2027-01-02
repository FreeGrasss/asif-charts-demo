pip install -q numpy pandas pillow netCDF4 h5py scipy matplotlib opencv-python-headless imagecodecs tifffile eccodes requests 2>&1 | tail -1; O=$PWD; mkdir -p /tmp/n && tar xzf ../tools/ncei.tgz -C /tmp/n; cd /tmp/n; python - <<'Q'
import datetime as D, hashlib, sys; sys.path.insert(0,"."); import oisst, newice as N
t = D.datetime(2026,12,10)
for e in (False, True):
    for b in (oisst.OPEN, oisst.SERVE):
        try: x = N.get(f"{b}/{t:%Y%m}/oisst-avhrr-v02r01.{t:%Y%m%d}{'_preliminary'*e}.nc", tries=1); print(e, b[:40], len(x), hashlib.md5(x).hexdigest())
        except Exception as q: print(e, b[:40], repr(q)[:80])
t = D.datetime(2026,11,10)
for b in (oisst.OPEN, oisst.SERVE): x = N.get(f"{b}/{t:%Y%m}/oisst-avhrr-v02r01.{t:%Y%m%d}.nc"); print(len(x), hashlib.md5(x).hexdigest())
w = N.warmth("20270101"); print("warmth", w[0].shape, w[1], float(__import__("numpy").nanmean(w[0])))
import elnino_new as E; 
for d in (D.date(2026,12,30), D.date(2026,11,10), D.date(1997,11,1)): x = E.day(d); print(d, len(x) if x else None)
Q
mkdir -p live new; for f in normals annual monthly ghcn_recent; do curl -sf https://asif-charts.github.io/charts/stations/$f.csv -o live/$f.csv; done; curl -sf https://asif-charts.github.io/charts/stations/normals.json -o live/normals.json; ls -la live
python - <<'Q'
import sys; sys.path.insert(0,"."); import stations_new as S, inspect, time; S.OUT="new"; t=time.time(); S.build_normals(); print("normals in", round(time.time()-t), "s")
Q
python cmp.py live new; ls new | head; cp new/*.csv $O/ 2>/dev/null; true
