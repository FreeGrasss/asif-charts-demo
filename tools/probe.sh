curl -s "https://asif-charts.github.io/map.html?x=$RANDOM" | grep -o "atlas.js?v=[0-9]*"; curl -s "https://asif-charts.github.io/data/atlas.json?v=10" | grep -c "Slættaratindur"
