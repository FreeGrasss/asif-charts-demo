U=https://asif-charts.github.io
{ for f in index.html earth.html changes.html; do echo "$f $(curl -s $U/$f | grep -c 'Not a member of the forum') $(curl -s $U/$f | grep -o 'style.css?v=[0-9]*' | head -1)"; done; curl -s "$U/style.css?v=20261341" | grep -c 'mailto'; curl -s $U/data/changes.json | head -c 120; } > probe.csv 2>&1
