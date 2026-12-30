for p in base-topography base-topography-bathymetry base-map base; do curl -sL -m 60 -A "Mozilla/5.0" "https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/$p/" | grep -oE 'https?://[^" ]*200408[^" ]*' | sort -u | head -40; done
curl -sL -m 60 "https://visibleearth.nasa.gov/images/74117/august-blue-marble-next-generation" | grep -oE '[^" ]*200408[^" ]*' | sort -u | head -30
for e in png jpg; do curl -sIL -m 25 "https://eoimages.gsfc.nasa.gov/images/imagerecords/74000/74117/world.200408.3x21600x21600.A1.$e" | grep -iE "^HTTP|length"; done
