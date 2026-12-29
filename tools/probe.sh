H=https://freegrasss.github.io
curl -s $H/asif-globe/test/index.html | grep -o "globe.js?v=[0-9]*"; curl -s "$H/asif-globe/test/globe.js?x=$RANDOM" | grep -c "FIT = .6"
curl -s "https://asif-charts.github.io/data/corrections.json?x=$RANDOM" | grep -c "lost their past"; curl -s "https://asif-charts.github.io/data/changes.json?x=$RANDOM" | grep -c "drifts a little slower"
curl -s $H/asif-hycom/hycom.json | grep -m2 '"now"\|"updated"'
