import sys, time, os, json, numpy as np, soundfile as sf
arg = sys.argv[1]; which, n = arg.split("-")
TEXT = ["This was the weather of the Arctic in the past day.", "It was coldest in Anadyr, in the far east of Siberia: minus thirty-six degrees.",
        "The storm over the Bering Sea is past its best. It still brings wind between ninety and one hundred and ten kilometres an hour.",
        "And what does all this do to the ice?", "Look at Hudson Bay. It is minus eleven degrees there, and the water is as cold as sea water can get. So the sea freezes over.",
        "Along the Laptev coast, the wind pushes the ice away from the land: twenty to forty kilometres by Sunday."]
WHO = {"a": "A woman in her late thirties with a warm, natural voice, a television weather presenter, friendly and calm, clear American English, medium pitch, relaxed pace, natural intonation as if she tells it to a friend",
       "b": "A man of about forty-five with a warm, deep, natural voice, a nature documentary narrator, calm and curious, clear British English, relaxed pace, natural intonation"}.get(n, "")
t = time.time(); gap = lambda sr, s=.5: np.zeros(int(sr * s), np.float32); join = lambda L, sr: np.concatenate([q for o in L for q in (np.asarray(o, np.float32).squeeze(), gap(sr))])
def save(name, y, sr): y = y / np.abs(y).max() * .89; sf.write(name, y, sr); print(name, sr, round(len(y) / sr, 1), "s of speech in", round(time.time() - t), "s", flush=True)
if which == "vox":
    import torch; torch.set_num_threads(4); torch.manual_seed(7)
    from voxcpm import VoxCPM
    try: m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)
    except TypeError: m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
    sr = m.tts_model.sample_rate; k = " ".join(TEXT[:2]); first = m.generate(text=f"({WHO}){k}", cfg_value=2.0, inference_timesteps=12); sf.write("ref.wav", first, sr); out = [first]
    for s in TEXT[2:]: out.append(m.generate(text=s, prompt_wav_path="ref.wav", prompt_text=k, reference_wav_path="ref.wav", cfg_value=2.0, inference_timesteps=12)); print("next", round(time.time() - t), flush=True)
    os.remove("ref.wav"); save(f"{arg}.wav", join(out, sr), sr)
elif which == "qwen":
    import torch; torch.set_num_threads(4); torch.manual_seed(7)
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
    w, sr = m.generate_voice_design(text=" ".join(TEXT), language="English", instruct=WHO); save(f"{arg}.wav", np.asarray(w[0]), sr)
else:                                                   # Phonon: its ready voices, ordered by a program that guesses how people would judge them
    import ptts, inspect; from huggingface_hub import HfApi
    print([x for x in dir(ptts) if x[0] != "_"]); print(inspect.signature(ptts.TTS.__init__)); print(inspect.signature(ptts.TTS.save))
    F = HfApi().list_repo_files("gradium/phonon-voices"); print(len(F), F[:200])
    V = sorted({os.path.splitext(os.path.basename(f))[0] for f in F if not f.startswith(".") and f.rsplit(".", 1)[-1] not in ("md", "json", "txt", "jsonl")}); print(len(V), V, flush=True)
    m = ptts.TTS("hf://gradium/phonon-31m-en", lang="en", quant="q8")
    import torch, librosa; mos = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True); R = []
    for v in V:
        try:
            m.save("x.wav", " ".join(TEXT), voice=v); y, sr = sf.read("x.wav", dtype="float32"); y = y if y.ndim == 1 else y.mean(1); q = float(mos(torch.from_numpy(y)[None], sr)[0]); f0 = librosa.yin(librosa.resample(y, orig_sr=sr, target_sr=16000), fmin=60, fmax=400, sr=16000); R.append((q, v, round(len(y) / sr, 1), round(float(np.median(f0))))); os.rename("x.wav", f"all_{v}.wav"); print(R[-1], flush=True)
        except Exception as e: print("not", v, repr(e)[:200], flush=True)
    R.sort(reverse=True); print("BEST", R[:20]); keep = [r[1] for r in [r for r in R if r[3] < 155][:2]] + [r[1] for r in [r for r in R if r[3] >= 155][:2]]
    for f in os.listdir("."):
        if f.startswith("all_"): os.rename(f, "phonon-" + f[4:]) if f[4:-4] in keep else os.remove(f)
