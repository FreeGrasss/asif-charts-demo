sudo apt-get install -y -qq espeak-ng ffmpeg >/dev/null 2>&1
pip install -q uv
uv venv -q -p 3.11 k && uv pip install -q -p k/bin/python "torch==2.6.0" kokoro soundfile pip --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match 2>&1 | tail -3
k/bin/python ../tools/kore_ref.py 2>&1 | tail -2
uv venv -q -p 3.11 c && uv pip install -q -p c/bin/python chatterbox-tts "setuptools<80" soundfile 2>&1 | tail -4
timeout 1500 c/bin/python ../tools/feel.py 2>&1 | grep -v "it/s\|Warn\|warn" | tail -12
python3 - <<'P'
import base64,json,glob
json.dump({f:base64.b64encode(open(f,'rb').read()).decode() for f in glob.glob('*.mp3')},open('voices.json','w'))
P
rm -rf k c; ls -la voices.json
