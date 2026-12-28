S=https://asif-charts.github.io; G=https://freegrasss.github.io/asif-globe
for u in $S/ $S/stories.html $S/story/tides.html $S/story/robots.html $S/assets/stories/tides.webp $S/data/stories.json $S/earth.html $S/changes.html $G/test/story.js $G/stories/flood/low.webp $G/stories/flood/bengal.webp $G/stories/flood/florida.webp $G/stories/flood/yangtze.webp $G/stories/robots/robots.json; do echo "$(curl -sL -o /tmp/x -w '%{http_code} %{size_download}' "$u") $u"; done
curl -s $S/data/stories.json | grep -c '"tides"'; curl -s $S/earth.html | grep -o 'story.js[^"]*'
for u in "https://doi.pangaea.de/10.1594/PANGAEA.888600" "https://doi.pangaea.de/robots.txt" "https://store.pangaea.de/robots.txt" "https://download.pangaea.de/robots.txt"; do echo "== $u"; curl -sL -m 60 "$u" | head -c 700; done
curl -sL -m 60 "https://doi.pangaea.de/10.1594/PANGAEA.888600" | grep -o 'href="[^"]*\(zip\|tif\|nc\)"' | head
curl -sL -m 60 "https://doi.pangaea.de/10.1594/PANGAEA.888600?format=metadata_jsonld" | head -c 3000
echo; for u in "https://www.ncei.noaa.gov/robots.txt" "https://arctic.noaa.gov/report-card/report-card-2025/" "https://permafrost.gi.alaska.edu/robots.txt" "https://permafrost.gi.alaska.edu/sites_map"; do echo "== $u"; curl -sL -m 60 -w '%{http_code}\n' "$u" | tail -c 500; done
