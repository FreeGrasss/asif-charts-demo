from kokoro import KPipeline
import numpy as np, soundfile as sf, subprocess, time
T=["This is the Pacific, the largest ocean on Earth. All the land in the world would fit into it.",
"Four hundred years ago, the fishermen of Peru saw something strange. In some years the water turned warm, and the fish were gone. It often happened around Christmas.",
"So they called it El Niño: the little boy, the child of Christmas.",
"And then, just before Christmas, the wind near Indonesia turned around."]
for lang,vs in (('a',['af_bella','af_nicole','af_sarah','af_aoede','af_kore','af_heart,af_bella']),):
    p=KPipeline(lang_code=lang,repo_id='hexgrad/Kokoro-82M')
    for v in vs:
        t=time.time(); out=[]
        for s in T:
            for r in p(s,voice=v,speed=.88): out.append(np.asarray(r.audio)); ph=r.phonemes
            if 'Niño' in s: print(v,ph)
            out.append(np.zeros(int(24000*.65)))
        a=np.concatenate(out); sf.write(v+'.wav',a,24000); print(v,round(len(a)/24000,1),'s sound in',round(time.time()-t,1))
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',v+'.wav','-af','loudnorm=I=-16','-ar','44100','-b:a','160k',v+'.mp3'],check=True)
