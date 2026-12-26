from kokoro import KPipeline
import numpy as np, soundfile as sf
p=KPipeline(lang_code='a',repo_id='hexgrad/Kokoro-82M'); out=[]
for s in ["Come and sit down, because I want to tell you a story. It is a true story, about the largest ocean on Earth!","And do you know what happened then? The wind turned around, and the whole ocean began to move."]:
    for r in p(s,voice='af_kore',speed=.95): out.append(np.asarray(r.audio))
    out.append(np.zeros(7000))
sf.write('kore_ref.wav',np.concatenate(out),24000)
