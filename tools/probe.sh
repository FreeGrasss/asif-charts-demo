sudo apt-get install -y -qq espeak-ng ffmpeg >/dev/null 2>&1
pip install -q "torch==2.6.0" kokoro soundfile --extra-index-url https://download.pytorch.org/whl/cpu 2>&1 | tail -2
python3 ../tools/voices.py 2>&1 | grep -v Warn | tail -20
python3 - <<'P'
import base64,json,glob
json.dump({f:base64.b64encode(open(f,'rb').read()).decode() for f in glob.glob('*.mp3')},open('voices.json','w'))
P
ls -la voices.json
