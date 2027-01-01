# For YouTube and for the forum: python film.py storms|jet|river|vortex 1920 1080 480 24 mp4   (or 800 500 120 8 gif)
# film.py <name> <width> <height> <pictures> <pictures a second> <gif|mp4|test>: a film drawn by the weather map of the site itself, on a page that nobody sees
import os,sys,base64,time,subprocess,urllib.request
from playwright.sync_api import sync_playwright as P
name=sys.argv[1]; W,H,N,FPS=map(int,sys.argv[2:6]); how=sys.argv[6]; SITE='https://asif-charts.github.io/'
SHOT={'storms':('temp','S',[-45,90,1.12],[-45,90,1.12],'w2',None,'air-hl-ice'),
 'jet':('jet','O',[-150,38,.86],[190,38,.86],'all',(0,96),'air'),
 'river':('river','S',[-70,46,1.0],[-15,56,1.0],'all',(-24,96),'air-hl-ice'),
 'vortex':('w10','O',[-45,78,.86],[-45,78,.86],'m',None,'air')}[name]
kind,proj,A,B,span,hrs,on=SHOT; src=urllib.request.urlopen('https://freegrasss.github.io/asif-globe/test/globe.js?f='+str(time.time())).read().decode()      # the weather page shows the globe since 29 December 2026
for a,b in (('SHARP = 1.8','SHARP = .1'),('window.asifMap = { here,','window.asifMap = { whole, aim: b => { zoom = b[2]; face(b); if (PR.box) pan = [0, 0]; }, hour: h => { t = h; }, stop: () => { busy = true; }, load, ends: () => [from, to], here,')):
    assert src.count(a)==1; src=src.replace(a,b)
D=f'/tmp/film/{name}'; os.makedirs(D,exist_ok=True); [os.remove(f'{D}/{f}') for f in os.listdir(D)]; t0=time.time()
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    g=b.new_page(viewport={'width':1400,'height':900}); g.on('pageerror',lambda e:print('ERR',e)); g.route('**/asif-globe/test/globe.js*',lambda r:r.fulfill(body=src,content_type='text/javascript',headers={'Access-Control-Allow-Origin':'*'}))
    g.goto(f'{SITE}weather.html#{kind}/{A[0]},{A[1]},{A[2]},0,{proj}/{span}/{on}'); g.wait_for_function('window.asifMap',timeout=90000); g.evaluate("document.querySelector('#moving').scrollIntoView()"); g.wait_for_timeout(2500)
    g.set_default_timeout(400000); g.evaluate("asifMap.load()"); e=g.evaluate('asifMap.ends()'); now=g.evaluate('asifMap.now()'); a,z=(now+hrs[0],now+hrs[1]) if hrs else e; print(name,'hours',a,z,round(time.time()-t0),flush=True)
    g.evaluate(f"asifMap.stop(); window.S=asifMap.whole([{W},{H}],{W/1000}); window.P=(h,v,m)=>{{asifMap.aim(v);asifMap.hour(h);return S(m)[0].toDataURL('image/jpeg',.94)}}; 0"); v=lambda q:[A[i]+(B[i]-A[i])*q for i in range(3)]
    for k in range(30): g.evaluate(f"P({a},{v(0)},2),0")
    m=max(1,round(34/FPS*.8))
    for k in (range(N) if how!='test' else [0,N//3,2*N//3,N-1]):
        q=k/(N-1); d=g.evaluate(f"P({a+(z-a)*q},{v(q)},{m})"); open(f'{D}/{k:04d}.jpg','wb').write(base64.b64decode(d.split(',')[1]))
    b.close()
o={'storms':'1 Storms of the last two weeks','jet':'2 The jet stream around the globe','river':'3 Atmospheric rivers','vortex':'4 The polar vortex this month'}[name]
if how=='gif': subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',f'{D}/%04d.jpg','-filter_complex','split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle','-loop','0','-final_delay','150',o+'.gif'],check=True)
elif how=='mp4': subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',f'{D}/%04d.jpg','-vf','tpad=stop_mode=clone:stop_duration=1.5','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',o+'.mp4'],check=True)
f=o+'.'+how; print(name,'done',round(time.time()-t0),'s',round(os.path.getsize(f)/1e6,1) if os.path.exists(f) else '','MB',flush=True)
