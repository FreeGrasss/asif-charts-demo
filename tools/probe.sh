U=https://asif-charts.github.io
{ for f in sitemap.xml robots.txt google25fe13ef695f870b.html BingSiteAuth.xml; do echo "== $f"; curl -s -o /tmp/x -w "%{http_code} %{content_type} %{size_download} %{time_total}s\n" -A "Mozilla/5.0 (compatible; asif-charts check)" $U/$f; done
curl -s $U/sitemap.xml | python3 -c "import sys,xml.etree.ElementTree as E; r=E.fromstring(sys.stdin.buffer.read()); print('valid xml,',len(r),'pages,',r.tag)"; curl -s $U/BingSiteAuth.xml; curl -s $U/google25fe13ef695f870b.html; } > probe.csv 2>&1
