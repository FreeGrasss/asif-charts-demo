date -u; pip install -q playwright pillow 2>&1 | tail -1
sudo apt-get update -qq; sudo apt-get install -y -qq fonts-inter ffmpeg gifsicle >/dev/null 2>&1; mkdir -p /tmp/w; tar xzf ../tools/pack_g.tgz -C /tmp/w; OUT=$PWD; cd /tmp/w; which google-chrome
( timeout 1500 python make.py "#ice/-85,60,3.4,0,O/m3/air" gif hb3.gif 2>&1 | tail -6 ) & ( timeout 1500 python make.py "#ice/-85,60,3.4,0,O/w/air" video hb3.mp4 "document.querySelector('[data-do=speed]').click();document.querySelector('[data-do=speed]').click();1" 2>&1 | tail -6 ) & wait
( timeout 1500 python make.py "#ice/-20,78,4,0,O/72/air" gif wind72.gif 2>&1 | tail -6 ) & ( timeout 900 python shots.py jobs.json 2>&1 | tail ) & wait
ls -la *.gif *.mp4; ffprobe -v error -show_streams hb3.mp4 | egrep "codec_name|width|height|nb_frames|duration=|color|profile|r_frame"; ffmpeg -v error -i hb3.mp4 -f null - && echo decodes
ffmpeg -v error -y -i hb3.mp4 -vf "fps=1/2,scale=480:-1,tile=5x8" -frames:v 1 $OUT/v.jpg; ffmpeg -v error -y -ss 20 -i hb3.mp4 -frames:v 1 -q:v 2 $OUT/v1.jpg
for f in hb3 wind72; do ffmpeg -v error -y -i $f.gif -vf "select='not(mod(n,10))',scale=560:-1,tile=4x3" -vsync 0 -frames:v 1 $OUT/$f.jpg; ffmpeg -v error -y -i $f.gif -vf "select=eq(n\,60)" -frames:v 1 $OUT/${f}_1.png; done
cp hb3.gif wind72.gif taken.png $OUT/; [ $(stat -c %s hb3.mp4) -lt 90000000 ] && cp hb3.mp4 $OUT/
python - <<'Q'
import glob
from PIL import Image
F=sorted(glob.glob("fc_*.jpg"),key=lambda f:int(f[3:-4])); im=[Image.open(f).convert("RGB") for f in F]
if im:
    h=360; im=[x.resize((int(x.width*h/x.height),h)) for x in im]; w=im[0].width; c=3; r=-(-len(im)//c); o=Image.new("RGB",(c*w,r*h))
    for i,x in enumerate(im): o.paste(x,(i%c*w,i//c*h))
    o.save("fc.jpg",quality=85)
Q
cp fc.jpg $OUT/; ls -la $OUT
