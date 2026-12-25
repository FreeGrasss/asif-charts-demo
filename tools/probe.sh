F=ftp://osisaf.met.no/reprocessed/ice
curl -s https://osisaf-hl.met.no/archive/osisaf/sea-ice-index/v3p0/timeseries/nh/ice_extent_nh_sii-v3p0_daily.txt > i.txt; head -12 i.txt; awk '{print $NF}' i.txt | sort | uniq -c | head -20; grep -nE '^2012 +09 +16|^ *2012.*0?9.*16 ' i.txt | head -2; grep -E '^(1984\.|2012\.|1985\.|2023\.)' i.txt | sed -n '1p;600p'
python3 - <<'P'
import sys,subprocess,os; sys.path.insert(0,os.path.expanduser('~')); 
import importlib.util,glob
p=[x for x in glob.glob('../tools/osisaf_history.py')+glob.glob('tools/osisaf_history.py')][0]
src=open(p).read().replace('Path(__file__).resolve().parent.parent',"Path(__import__('os').environ['REPO'])")
open('oh.py','w').write(src)
P
export REPO=$(cd ..; pwd); python3 -c "
import oh,time
s=oh.Server();t=time.time()
for y,m,n in ((2012,'09','cdr-v3p1_20120916'),(1985,'03','cdr-v3p1_19850310'),(1979,'01','cdr-v3p1_19790102'),(2023,'03','icdr-v3p0_20230310'),(2026,'03','icdr-v3p0-amsr_20260310')):
    b=s.file(f'{oh.base(y)}/{y}/{m}/ice_conc_nh_ease2-250_{n}1200.nc'); v,g=oh.count(b); print(n,len(b),v and v['all'],v and {k:(sum(v[k][::2]),sum(v[k][1::2])) for k in oh.KEYS}, v and v['nsidc2023'][::2], round(time.time()-t,1))
"
for d in '2012.*09.*16' '1985.*03.*10' '1979.*01.*02' '2023.*03.*10' '2026.*03.*10'; do grep -E "$d" i.txt | tail -1; done
