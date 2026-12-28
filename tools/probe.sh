mkdir -p ph; for n in e001711 e001710 e001844; do k=GSFC_20171208_Archive_$n; curl -sf "https://images-api.nasa.gov/search?nasa_id=$k" | python3 -c "import sys,json;print(json.load(sys.stdin)['collection']['items'][0]['data'][0].get('description','')[:900])"; curl -sfL "https://images-assets.nasa.gov/image/$k/$k~orig.jpg" -o /tmp/o.jpg; python3 -c "
from PIL import Image
m=Image.open('/tmp/o.jpg').convert('RGB');print(m.size);m.thumbnail((2600,2600));m.save('ph/$k.jpg',quality=93)"; done
