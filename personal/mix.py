import json,subprocess,sys,random
mode=sys.argv[1]; ev=json.load(open(f'sfx-{mode}.json')); R='/home/claude/setup-radar/sfx/'
pick={'whoosh':['whoosh/whoosh_01.mp3','whoosh/whoosh_03.mp3','whoosh/whoosh_02.mp3'],'ding':['ding/ding_02.mp3','ding/ding_04.mp3'],'pop':['pop/pop_01.mp3','pop/pop_03.mp3','pop/pop_05.mp3'],'coin':['coin/coin_01.mp3','coin/coin_03.mp3'],'impact':['impact/impact_02.mp3']}
vol={'whoosh':0.35,'ding':0.3,'pop':0.35,'coin':0.4,'impact':0.45}
ins=['-i','vo.wav','-i','music.wav'];fl=[];n=2;labs=[]
cnt={}
for k,t in ev:
  if t<0: continue
  c=cnt.get(k,0);cnt[k]=c+1;f=R+pick[k][c%len(pick[k])]
  ins+=['-i',f];ms=int(t*1000);fl.append(f'[{n}:a]aformat=channel_layouts=mono,volume={vol[k]},adelay={ms}|{ms}[s{n}]');labs.append(f'[s{n}]');n+=1
fl.append(''.join(labs)+f'amix=inputs={len(labs)}:normalize=0[sfx]')
fl.append('[0:a]volume=1.35,asplit[v1][v2];[1:a]volume=0.32[m];[m][v1]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md]')
fl.append('[v2][md][sfx]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]')
cmd=['ffmpeg','-v','error','-y','-framerate','30','-i',f'f{mode}/%05d.jpg']+ins
# shift input indexes by 1 because video is input 0
fs=';'.join(fl)
import re
fs=re.sub(r'\[(\d+):a\]',lambda m:f'[{int(m.group(1))+1}:a]',fs)
cmd+=['-filter_complex',fs,'-map','0:v','-map','[a]','-c:v','libx264','-pix_fmt','yuv420p','-crf','21','-c:a','aac','-b:a','160k','-shortest',f'money-rules-{mode}.mp4']
subprocess.run(cmd,check=True)
