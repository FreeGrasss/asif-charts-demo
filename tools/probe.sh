curl -s "https://asif-charts.github.io/weather.html?x=$RANDOM" | grep -o "stations.js?v=[0-9]*"; curl -s "https://asif-charts.github.io/stations.js?x=$RANDOM" | grep -c "of \${past}"
