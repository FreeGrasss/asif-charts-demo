pip install -q huggingface_hub 2>&1 | tail -1
python - <<'P'
from huggingface_hub import HfApi, hf_hub_download
a=HfApi()
for r in ("gradium/phonon-31m-en","gradium/phonon-voices","openbmb/VoxCPM2","Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"):
    try:
        i=a.model_info(r,files_metadata=True); print("##",r,i.cardData.get("license") if i.cardData else "",[(s.rfilename,round((s.size or 0)/1e6,1)) for s in i.siblings][:80])
    except Exception as e: print(r,repr(e)[:200])
for r in ("gradium/phonon-31m-en","gradium/phonon-voices"):
    try: print(open(hf_hub_download(r,"README.md")).read()[:7000])
    except Exception as e: print(repr(e)[:200])
P
pip download phonon-tts --no-deps 2>&1 | tail -2; pip index versions transformers 2>/dev/null | head -1; pip index versions phonon-tts 2>/dev/null | head -1
