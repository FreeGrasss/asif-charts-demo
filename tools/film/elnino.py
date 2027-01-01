"""The story of El Niño (enso.html, elnino.js) as a video, for teachers to download (Freegrass, 26 December 2026: "we need a download button for that awesome animation").
The page is not filmed while it plays: its clock is moved one picture at a time, so the film is smooth however slow the machine is. Workflow "Film of El Niño (by hand)": one machine a chapter.
  python tools/film/elnino.py chapter <0-7> <out.mp4>    one chapter, from the website that is served on localhost:8140
  python tools/film/elnino.py join <folder> <out.mp4>    title, the chapters and the credits, one flowing into the other
With a folder "voice" (voice.py; key.wav for every sentence) the film has a voice: every sentence then lasts as long as the voice needs, and the sound is laid under it"""
import glob
import json
import os
import subprocess
import sys
import wave

from playwright.sync_api import sync_playwright

W, H, FPS = 1920, 1080, 30
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--force-color-profile=srgb"]
CLOCK = """localStorage.setItem('asif-units', 'metric'); window.filmClock = () => { let now = performance.now(), wait = []; const own = new WeakMap(); window.requestAnimationFrame = f => wait.push(f);
  window.filmStep = ms => { now += ms; const q = wait; wait = []; q.forEach(f => f(now)); for (const a of document.getAnimations()) { a.pause(); const t = (own.has(a) ? own.get(a) : 0) + ms; own.set(a, t); a.currentTime = Math.min(t, a.effect.getComputedTiming().endTime); } }; };"""
CARD = """<style>body{margin:0;width:1920px;height:1080px;display:flex;flex-direction:column;justify-content:center;align-items:center;background:radial-gradient(120%% 90%% at 50%% 20%%,#17415f,#0a1b2b 70%%);color:#eef5f9;font-family:Inter,system-ui,sans-serif;text-align:center}
 h1{font-size:118px;letter-spacing:-.03em;margin:0 0 26px;font-weight:700}p{font-size:42px;margin:0 0 14px;color:#bcd3e0;max-width:1500px;line-height:1.45}small{font-size:30px;color:#8fb0c4;line-height:1.6;margin-top:54px;max-width:1500px}</style>%s"""
TITLE = "<h1>The story of El Niño</h1><p>How the largest ocean on Earth tipped over, in 1997 and today</p><p style='margin-top:46px;color:#fff'>A film by FreeGrass</p><small style='margin-top:20px'>asif-charts.github.io</small>"
END = "<h1>Thank you for watching</h1><p>See it move, and look at the newest numbers:<br>asif-charts.github.io/enso.html</p><small>Nothing is made up: the sea is from NOAA GODAS, the rain from NOAA CMAP, the land and the sea floor from NOAA ETOPO.<br>The cyclones are from NOAA IBTrACS, the numbers of Niño 3.4 from NOAA CPC. Teachers can show this film as often as they like.<br>Made with the help of AI, for the Arctic Sea Ice Forum.</small>"


HEAD, TAIL = .7, 1.25      # the voice begins this long after the sentence, and after the voice the picture gets this long for itself


def spoken():
    out = {}
    for f in glob.glob("voice/*.wav"):
        with wave.open(f) as w: out[os.path.basename(f)[:-4]] = w.getnframes() / w.getframerate()
    return out


def writer(out):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE)


def chapter(n, out, most=0):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_page(viewport={"width": W, "height": H}); bad = []; g.on("pageerror", lambda e: bad.append(str(e))); g.add_init_script(CLOCK); said, starts = spoken(), {}
        g.goto("http://localhost:8140/enso.html"); g.evaluate("document.querySelector('.en-stage').scrollIntoView({block:'center'})"); g.wait_for_function("!!window.asifNino", timeout=120000)
        g.add_style_tag(content=".en-stage, .en-stage *{font-family:Inter,system-ui,sans-serif!important} .en-stage .en-play{visibility:hidden} .to-top,.back-top,#top,.us-ask{display:none!important}"); g.evaluate("v => { window.asifVoice = {}; asifNino.says.forEach((c, i) => c.forEach((t, j) => { if (v[`${i}.${j}`]) asifVoice[t] = v[`${i}.${j}`] * 1000; })); }", {k: v + HEAD + TAIL for k, v in said.items()}); g.wait_for_timeout(20000)      # the newest El Niño is loaded a little later
        g.evaluate("filmClock(); document.querySelector('.en-stage').classList.add('en-big'); document.documentElement.classList.add('at-still')"); g.wait_for_timeout(1500)
        if n:                                                                                        # the camera and the air come from the end of the chapter before
            g.evaluate(f"asifNino.tell({n - 1}, 0); asifNino.run(true)"); [g.evaluate("filmStep(80)") for _ in range(30)]
            last = g.evaluate(f"(() => {{ let l = 0; for (let q = 1; q < 20; q++) {{ try {{ asifNino.tell({n - 1}, q); l = q; }} catch (e) {{ break; }} }} return l; }})()"); g.evaluate(f"asifNino.tell({n - 1}, {last})"); [g.evaluate("filmStep(80)") for _ in range(70)]
        g.evaluate(f"asifNino.tell({n}, 0); asifNino.run(true)"); f, k, was = writer(out), 0, -1
        while True:
            g.evaluate(f"filmStep({1000 / FPS})")
            at = g.evaluate("asifNino.state().slice(0, 2).concat(asifNino.leap())")
            if at[0] != n or (most and k >= most): break
            if at[1] != was: was = at[1]; starts[f"{n}.{was}"] = k / FPS + at[2] / 1000 + HEAD
            f.stdin.write(g.screenshot(type="jpeg", quality=95)); k += 1
            if k % 300 == 0: print(k, g.evaluate("asifNino.state()")[:3], flush=True)
        f.stdin.close(); f.wait(); json.dump(starts, open(out[:-4] + ".json", "w")); print(f"chapter {n}: {k} pictures, {k / FPS:.0f} seconds, errors {bad}"); assert not bad and k > 30
        b.close()


def join(folder, out):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=ARGS); g = b.new_page(viewport={"width": W, "height": H})
        for name, text, s in (("00title", TITLE, max(5, spoken().get("title", 0) + 2.2)), ("99end", END, 9)):
            g.set_content(CARD % text); g.wait_for_timeout(500); g.screenshot(path=f"{folder}/{name}.png"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", str(s), "-r", str(FPS), "-i", f"{folder}/{name}.png", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", f"{folder}/{name}.mp4"], check=True)
        b.close()
    parts = sorted(glob.glob(f"{folder}/*.mp4")); length = [float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", x], capture_output=True, text=True).stdout) for x in parts]; print(parts, length)
    steps, at, was, begin = [], 0, "[0:v]", [0]
    for i in range(1, len(parts)): at += length[i - 1] - .5; begin.append(at); steps.append(f"{was}[{i}:v]xfade=transition=fade:duration=0.5:offset={at:.3f}[v{i}]"); was = f"[v{i}]"
    said, sound = spoken(), []
    if said:                                                                                         # every sentence at its own moment
        import numpy as np
        place = {"title": .8, "end": begin[-1] + 1.1}
        for b, x in zip(begin, parts):
            if os.path.exists(x[:-4] + ".json"): place.update({k: b + v for k, v in json.load(open(x[:-4] + ".json")).items()})
        rate = 24000; track = np.zeros(int((begin[-1] + length[-1]) * rate), np.float32); last = 0
        for k, t in sorted(place.items(), key=lambda q: q[1]):
            if k not in said: print("NO VOICE for", k); continue
            with wave.open(f"voice/{k}.wav") as w: assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (rate, 2, 1), k; v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
            assert t >= last, (k, t, last); a = int(t * rate); track[a:a + len(v)] += v[:len(track) - a]; last = t + len(v) / rate
        with wave.open(f"{folder}/voice.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(np.clip(track, -32000, 32000).astype(np.int16).tobytes())
        sound = ["-map", f"{len(parts)}:a", "-af", "loudnorm=I=-16:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "160k"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-i", x] for x in parts), []), *(["-i", f"{folder}/voice.wav"] if said else []), "-filter_complex", ";".join(steps), "-map", was, *sound, "-c:v", "libx264", "-preset", "slow", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-metadata", "title=The story of El Niño", "-metadata", "comment=asif-charts.github.io", out], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "chapter": chapter(int(sys.argv[2]), sys.argv[3], int((sys.argv + [0])[4]) if len(sys.argv) > 4 else 0)
    else: join(*sys.argv[2:4])
