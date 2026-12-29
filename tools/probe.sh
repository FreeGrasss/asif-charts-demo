H=https://freegrasss.github.io
curl -s $H/asif-hycom/euro/euro.json; echo; curl -s $H/asif-hycom/euro/bergs.json | head -c 300; echo
D=$(date -u +%F); curl -sI $H/asif-hycom/euro/S_$D.webp | head -1; curl -s $H/asif-globe/test/index.html | grep -o "globe.js?v=[0-9]*"; curl -s $H/asif-globe/test/globe.js | grep -c "Icebergs, last week"
