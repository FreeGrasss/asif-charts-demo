import torch, time, numpy as np, soundfile as sf, subprocess
from chatterbox.tts import ChatterboxTTS
torch.set_num_threads(4); m=ChatterboxTTS.from_pretrained(device='cpu')
T=["This is the Pacific, the largest ocean on Earth. All the land in the world would fit into it!",
"Four hundred years ago, the fishermen of Peru saw something strange. In some years the water turned warm... and the fish were gone. It often happened around Christmas.",
"So they called it El Niño: the little boy, the child of Christmas.",
"And then, just before Christmas, the wind near Indonesia turned around."]
for n,ex,cfg,tp in (('a',.5,.45,.75),('b',.75,.35,.8),('c',1.0,.3,.8)):
    t=time.time(); out=[]; torch.manual_seed(7)
    for s in T:
        w=m.generate(s,audio_prompt_path='kore_ref.wav',exaggeration=ex,cfg_weight=cfg,temperature=tp).squeeze(0).numpy(); out+= [w,np.zeros(int(m.sr*.6))]
    a=np.concatenate(out); sf.write(f'feel_{n}.wav',a,m.sr); print(n,ex,round(len(a)/m.sr,1),'s in',round(time.time()-t),flush=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'feel_{n}.wav','-af','loudnorm=I=-16','-ar','44100','-b:a','160k',f'feel_{n}.mp3'],check=True)
