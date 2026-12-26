"""The voice of the film of El Niño: tools/film/elnino_voice.txt read aloud (workflow "Voice of El Niño (by hand)").
  python voice.py <part> <parts> <folder>    makes <folder>/<key>.wav for its share of the lines
Kore, a voice of Kokoro-82M (Apache 2.0; kore.wav is a computer voice, nobody's own), read with feeling by Chatterbox (Resemble AI, MIT; it puts an inaudible mark of its own in the sound).
Such a voice sometimes swallows a word or adds a sound, so every piece is written down again by Whisper and compared; the best of a few tries stays. Every piece is cut off where the last word ends, and the silences are ours"""
import difflib
import json
import os
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio.functional as TF
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel

HERE = Path(__file__).resolve().parent; part, parts, out = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
FEEL, CALM, HEAT, SHORT, LONG = .72, .35, .75, .62, 1.05      # how much feeling, how close to the reference (lower is slower), and the silences in seconds
lines = [q.split(None, 1) for q in (HERE / "elnino_voice.txt").read_text().splitlines() if q.strip() and q[0] != "#"]
m = ChatterboxTTS.from_pretrained(device="cpu"); m.prepare_conditionals(str(HERE / "kore.wav"), exaggeration=FEEL); ear = WhisperModel("small.en", device="cpu", compute_type="int8"); SR = m.sr
NUM = {"1997": "nineteen ninety seven", "1998": "nineteen ninety eight", "2025": "twenty twenty five", "2026": "twenty twenty six", "1750": "one thousand seven hundred and fifty", "180": "a hundred and eighty", "110": "a hundred and ten", "100": "a hundred", "300": "three hundred", "17000": "seventeen thousand", "400": "four hundred", "40": "forty", "30": "thirty", "20": "twenty", "10": "ten", "8": "eight", "4": "four", "2": "two"}


def bare(t):
    t = re.sub(r"(\d),(\d)", r"\1\2", t.lower()); t = re.sub(r"\d+", lambda q: NUM.get(q[0], q[0]), t); t = t.replace("ñ", "n").replace("-", " ").replace("meter ", "metre ").replace("meters", "metres").replace("centimeter", "centimetre").replace("kilometers", "kilometres").replace("millimeters", "millimetres")
    return re.sub(r"[^a-z ]", "", t.replace("'", "")).split()


def piece(text, seed0):
    best = None
    for n in range(5):
        torch.manual_seed(seed0 + n); w = m.generate(text, exaggeration=FEEL, cfg_weight=CALM, temperature=HEAT).squeeze(0); low = TF.resample(w, SR, 16000).numpy(); got = [q for s in ear.transcribe(low, language="en", word_timestamps=True, beam_size=3, initial_prompt="El Niño, La Niña, Tumbes, Fern, Fergus, Peru.")[0] for q in s.words]
        a, b = bare(text), bare("".join(q.word for q in got)); same = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio(); say = (got[-1].end - got[0].start) if got else 99; pace = say / max(1, len(a))
        score = same - max(0, pace - .55) * .5 - max(0, .2 - pace) * 2
        if got and (best is None or score > best[0]): best = (score, same, w.numpy(), got[0].start, got[-1].end, " ".join(b))
        if same > .97 and .2 < pace < .55: break
    score, same, w, a, b, heard = best; i, j = max(0, int((a - .12) * SR)), min(len(w), int((b + .22) * SR)); w = w[i:j].copy(); f = int(.03 * SR); w[:f] *= np.linspace(0, 1, f); f = int(.12 * SR); w[-f:] *= np.linspace(1, 0, f)
    loud = np.sqrt(np.mean(w[np.abs(w) > .01] ** 2)); w *= .085 / max(loud, 1e-4); return np.clip(w, -.97, .97), same, n + 1, heard


# what was read before stays as it is, wherever it stands in the story now; REDO="2.4 6.1" reads those again, another way
old, redo, note = {}, os.environ.get("REDO", "").split(), {}
for f in Path("old").glob("note-*.json"):
    for k, v in json.loads(f.read_text()).items(): old[" ".join(q[2] for q in v)] = (k, v)
for k, (key, text) in enumerate(lines):
    if k % parts != part: continue
    sound = []; note[key] = []; was = old.get(" ".join(q.strip() for q in re.split(r"\|\|?", text)))
    if was and key not in redo: shutil.copy(f"old/{was[0]}.wav", out / f"{key}.wav"); note[key] = was[1]; print(key, "as before"); continue
    for q in re.split(r"(\|\|?)", text):
        q = q.strip()
        if q in ("|", "||"): sound.append(np.zeros(int((SHORT if q == "|" else LONG) * SR), np.float32)); continue
        w, same, tries, heard = piece(q, 100 * k + 7 + 50 * (key in redo) * (1 + int(os.environ.get("TRY", "0")))); sound.append(w); note[key].append([round(same, 3), tries, q, heard]); print(key, round(same, 3), tries, round(len(w) / SR, 1), "s", "" if same > .97 else f"<<< {heard}", flush=True)
    sf.write(out / f"{key}.wav", np.concatenate(sound), SR)
(out / f"note-{part}.json").write_text(json.dumps(note, ensure_ascii=False, indent=1))
