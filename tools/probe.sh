mkdir -p ../out 2>/dev/null
for u in "https://images-assets.nasa.gov/image/as08-14-2383/as08-14-2383~orig.jpg" "https://images-assets.nasa.gov/image/as08-14-2383/as08-14-2383~large.jpg"; do curl -sL -m 90 -o e.jpg -w "%{http_code} %{size_download}\n" "$u"; file e.jpg; if file e.jpg | grep -q JPEG; then python3 -c "
from PIL import Image; import base64,json,io
Image.MAX_IMAGE_PIXELS=None
i=Image.open('e.jpg').convert('RGB'); print(i.size); i.thumbnail((2400,2400)); b=io.BytesIO(); i.save(b,'JPEG',quality=92); open('earthrise.tar.json','w').write(json.dumps(base64.b64encode(b.getvalue()).decode()))"; break; fi; done
rm -f e.jpg; ls -la earthrise.tar.json
