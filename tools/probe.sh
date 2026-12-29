export OUTD=$PWD
OUT=$PWD; DAY=2026-01-03
cd /tmp && git clone -q --depth 1 https://github.com/asif-charts/asif-charts.github.io.git w && cd w && bash tools/site.sh get >/dev/null 2>&1; R=$PWD
(sudo apt-get update -qq; sudo apt-get install -y -qq fonts-inter ffmpeg) >/dev/null 2>&1; pip install -q imagecodecs matplotlib pandas numpy openpyxl xarray netCDF4 pillow tifffile freezegun scipy lxml beautifulsoup4 requests feedparser eccodes h5py pyproj cftime rasterio playwright 2>&1 | tail -1
export JANUARY=$DAY; mkdir -p /tmp/bin; (echo "#!$(which python)"; tail -n +2 $R/tools/tests/january.py) > /tmp/bin/curl; chmod +x /tmp/bin/curl; export PATH=/tmp/bin:$PATH
cd charts; J="python $R/tools/tests/january.py $DAY"; $J --files; S=$R/scripts; touch /tmp/start; sleep 1
go() { t=$SECONDS; o=$(mktemp); timeout ${LIM:-600} $J "$@" > $o 2>&1; c=$?; n=$(basename ${@: -1}); { echo "=== $n code $c, $((SECONDS-t)) s"; grep -i "error\|traceback\|failed\|exception\|nan\b\|not found\|no data\|404" $o | cut -c1-220 | sort -u | head -7; [ $c = 0 ] || tail -8 $o | cut -c1-240; } >> /tmp/log.txt; cp $o /tmp/out_$n.txt; }
stable() { for f in *_20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].csv *_20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].txt; do [ -e "$f" ] && mv -f "$f" "${f%_*}.${f##*.}"; done; true; }
( for s in ice_maps own_maps buoys stations temp_maps; do go $S/look.py $S/$s.py; done ) &
( for s in climate gases history snow_ocean greenland glaciers piomas thickness icesat2 ice_age; do go $S/look.py $S/$s.py; done; go $S/spirals.py; go $S/reading.py ) &
( for s in elnino elnino_film elnino_deep; do LIM=1200 go $S/$s.py; done ) &
go $S/sharp.py $S/freezing_nsidc_osisaf.py; go $S/sharp.py $S/freezing_jaxa.py; stable; go $S/sharp.py $S/yearly.py
for s in more_ice antarctic global_ice records temperature regional; do go $S/look.py $S/$s.py; done; go $S/barents_march.py; go $S/look.py $S/sunlight.py; LIM=1500 go $S/masks.py; LIM=1500 go $S/masks_more.py; for s in ocean_enso temperature_more; do go $S/look.py $S/$s.py; done
( mkdir -p melt && cd melt && go $S/sharp.py $S/melting_nsidc_osisaf.py; go $S/sharp.py $S/melting_jaxa.py; stable )
wait; go $S/arrivals.py; go $S/look.py $S/report_cards.py; go $S/today.py; go $S/source_watch.py; for s in milestones differences; do go $S/look.py $S/$s.py; done; go $S/downloads.py; go $S/check.py; go $S/highlights.py; stable
cat /tmp/log.txt; echo; echo "##### texts"; for f in *Report.txt Daily_Summary.txt; do echo "--- $f"; cut -c1-260 "$f" | head -40; done
echo "##### small json"; for f in today.json regional/*status*.json check/check.json ../data/highlights.json ../data/sources.json; do echo "--- $f"; head -c 1500 $f; echo; done
python3 - <<'P'
from pathlib import Path; from PIL import Image, ImageDraw; import os
t=os.path.getmtime('/tmp/start'); F=sorted([f for f in Path('.').rglob('*') if f.suffix in('.png','.webp','.jpg') and f.stat().st_mtime>t and 'small' not in f.name and 'film' not in str(f) and f.stat().st_size>9000]); print('pictures',len(F))
W,H=640,440
for k in range(0,min(len(F),180),12):
    S=Image.new('RGB',(4*W,3*(H+18)),'white'); d=ImageDraw.Draw(S)
    for i,f in enumerate(F[k:k+12]):
        try: q=Image.open(f).convert('RGB'); q.thumbnail((W-6,H-4)); S.paste(q,(i%4*W,i//4*(H+18)+16)); d.text((i%4*W+4,i//4*(H+18)+3),str(f),fill='red')
        except Exception as e: print(f,repr(e)[:80])
    S.save(os.environ['OUTD']+f'/sheet_{k//12:02d}.jpg',quality=80)
P
cd $R; python3 -m http.server 8140 >/dev/null 2>&1 & python3 -m playwright install --with-deps chromium >/dev/null 2>&1; cd $OUT
cat > /tmp/p.py <<'P'
import os,re,sys,datetime as dt
from playwright.sync_api import sync_playwright as S
bad=re.compile(r'undefined|\bNaN\b|Invalid Date|\bnull\b|\[object|Infinity')
with S() as p:
    b=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    for u in 'index.html charts.html volume.html regional.html records.html antarctica.html temperature.html climate.html world.html history.html enso.html glaciers.html maps.html buoys.html highlights.html check.html data.html differences.html weather.html'.split():
        c=b.new_context(viewport={'width':1366,'height':900}); g=c.new_page(); E=[]; g.clock.install(time=dt.datetime.fromisoformat('2026-01-03T09:30:00+00:00'))
        g.on('pageerror',lambda e:E.append('ERR '+str(e)[:220])); g.on('response',lambda r:E.append(f'{r.status} '+r.url[-110:]) if r.status>=400 and 'localhost' in r.url else None)
        g.add_init_script("localStorage.setItem('asif-units','metric');localStorage.setItem('asif-full-hint','x')"); g.route('**/gc.zgo.at/**',lambda r:r.abort())
        try:
            g.goto('http://localhost:8140/'+u,wait_until='domcontentloaded',timeout=60000); h=g.evaluate("document.documentElement.scrollHeight"); y=0
            while y<h and y<16000: g.evaluate(f"window.scrollTo(0,{y})"); g.wait_for_timeout(300); y+=800
            g.wait_for_timeout(3000); t=g.evaluate("document.body.innerText"); hits=sorted({t[max(0,m.start()-50):m.end()+30].replace('\n',' ') for m in bad.finditer(t)})[:8]
            g.evaluate("window.scrollTo(0,0)"); g.wait_for_timeout(400); g.screenshot(path=os.environ['OUTD']+f'/page_{u[:-5]}.jpg',full_page=True,type='jpeg',quality=55)
        except Exception as e: E.append('FAIL '+str(e)[:200]); hits=[]; t=''
        print('##',u,sorted(set(E))[:8],hits); 
        if u in('index.html','charts.html','records.html','volume.html','regional.html','world.html'): print('\n'.join('   | '+x[:200] for x in t.split('\n') if x.strip())[:5200])
        sys.stdout.flush(); c.close()
P
timeout 1500 python3 /tmp/p.py
