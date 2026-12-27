import sys, time, numpy as np, soundfile as sf, torch
which, n = sys.argv[1].split("-"); torch.set_num_threads(4); torch.manual_seed({"a": 7, "b": 21, "c": 5}[n])
WHO = {"a": "An American woman in her late thirties, warm and natural voice, documentary narrator, calm and close, medium pitch, speaks the way you tell a story to a friend, unhurried, with small natural breaths",
       "b": "An American woman of about fifty, slightly low and a little husky voice, experienced nature documentary storyteller, sincere and quietly serious, slow, with real pauses and natural intonation",
       "c": "An American woman of about thirty, bright, clear and friendly voice, a science teacher who loves her subject, lively natural intonation, relaxed pace, conversational"}[n]
TEXT = ["This is the Earth in eighteen eighty. Blue is colder. Red is warmer. Every year since then, people all over the world read their thermometers, and wrote it down.",
        "Now... watch what happens.",
        "The Arctic is warming more than twice as fast as the rest of the planet. This ice reflects sunlight. It keeps the Earth cool. And we are losing it."]
out = []; t = time.time()
if which == "vox":
    from voxcpm import VoxCPM
    try: m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False)
    except TypeError: m = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False)
    sr = m.tts_model.sample_rate; first = m.generate(text=f"({WHO}){TEXT[0]}", cfg_value=2.0, inference_timesteps=12); sf.write("ref.wav", first, sr); out.append(first); print("one", time.time() - t, flush=True)
    for s in TEXT[1:]: out.append(m.generate(text=s, prompt_wav_path="ref.wav", prompt_text=TEXT[0], reference_wav_path="ref.wav", cfg_value=2.0, inference_timesteps=12)); print("next", time.time() - t, flush=True)
else:
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.float32)
    w, sr = m.generate_voice_design(text=" ".join(TEXT), language="English", instruct=WHO); out = [w[0]]; print("done", time.time() - t, flush=True)
gap = np.zeros(int(sr * .55), np.float32); y = np.concatenate([q for o in out for q in (np.asarray(o, np.float32).squeeze(), gap)]); y = y / np.abs(y).max() * .89; sf.write(f"{which}-{n}.wav", y, sr); print(which, n, sr, round(len(y) / sr, 1), "s of speech in", round(time.time() - t), "s")
