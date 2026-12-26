pip install -q netCDF4 numpy requests eccodes >/dev/null 2>&1
B=https://ftp.cpc.ncep.noaa.gov/godas
L(){ curl -s -m 90 "$1" | sed 's/<[^>]*>/ /g' | tr -s ' ' | grep -v "^ *$" | grep "[0-9][0-9]:[0-9][0-9]"; }
echo "== 1997"; L $B/pentad/1997/ | head -8; L $B/pentad/1997/ | wc -l; echo "== list"; L $B/pentad/ | tail -14; echo "== 2026"; L $B/pentad/2026/ | tail -5; echo "== PacEQ"; L $B/pentad_PacEQ/ | head -20; echo "== weekly"; L $B/weekly/ | tail -8
F=$(curl -s $B/pentad/1997/ | grep -o 'href="[^"/?][^"]*"' | cut -d'"' -f2 | head -1); echo "FILE $F"; curl -s -o g.bin "$B/pentad/1997/$F"; ls -la g.bin; file g.bin
python3 - <<'P'
import gzip
d=open('g.bin','rb').read()
if d[:2]==b'\x1f\x8b': d=gzip.decompress(d)
print(d[:4],len(d))
open('g2.bin','wb').write(d)
if d[:4]==b'GRIB':
    import eccodes as e,collections
    c=collections.OrderedDict()
    with open('g2.bin','rb') as f:
        while (g:=e.codes_grib_new_from_file(f)) is not None:
            K=lambda k:e.codes_get(g,k); k=(K('indicatorOfParameter') if K('edition')==1 else K('parameterNumber'),K('typeOfLevel')); c.setdefault(k,[]).append(K('level')); last=(K('Ni'),K('Nj'),K('latitudeOfFirstGridPointInDegrees'),K('longitudeOfFirstGridPointInDegrees'),K('dataDate')); e.codes_release(g)
    for k,v in c.items(): print(k,len(v),v[:45])
    print(last)
P
for u in interp_OLR uninterp_OLR ncep.reanalysis2/Dailies/gaussian_grid ncep.reanalysis2/gaussian_grid cpc_blended_olr-2.5deg.day olrcdr; do echo "== $u"; curl -s -m 60 "https://downloads.psl.noaa.gov/Datasets/$u/" | grep -o 'href="[^"]*\.nc"[^<]*</a>[^<]*<[^<]*<[^<]*<[^<]*' | sed 's/<[^>]*>/ /g' | cut -c1-130 | head -60 | grep -i "olr\|uwnd.10m.gauss.199[678]\|vwnd.10m.gauss.1997\|2026\|mean" | head -12; done
