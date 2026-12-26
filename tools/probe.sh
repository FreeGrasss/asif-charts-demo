sudo apt-get install -y -qq espeak-ng >/dev/null 2>&1; pip install -q uv
uv venv -q -p 3.11 k && uv pip install -q -p k/bin/python "torch==2.6.0" kokoro soundfile pip --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match 2>&1 | tail -3
k/bin/python ../tools/kore_ref.py 2>&1 | tail -2; python3 -c "
import base64,json;json.dump({'kore':base64.b64encode(open('kore_ref.wav','rb').read()).decode()},open('kore.json','w'))"
rm -rf k kore_ref.wav
