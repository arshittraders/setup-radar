# Re-caption Clipzeno Lucia m-clips: new animated colourful hook (word pop) + karaoke bottom line, unique text per clip.
import subprocess, json, random, sys, os
SRC='ship'; OUT=sys.argv[1] if len(sys.argv)>1 else '/tmp/lu'
ids=[f'm{i:02d}' for i in range(6,33)]
H=["bro thought this was the gta 6 trailer","rockstar might have to hire her fr","nobody believes me when i say she's AI","this is what gta 6 hype does to people","pause... look at her face again","lucia leaked?? nah this is AI","my friend swore this was a real girl","the AI glow up nobody asked for","imagine she shows up in the actual game","she's been viral for weeks and isn't real","tell me this isn't lucia, i'll wait","AI is getting scary good at this","people are building their own lucias now","if rockstar delays again, we got her","she doesn't sleep, eat or exist","real or AI? comment before it ends","this took less time than a gta loading screen","the gta 6 fanbase is wild for this","even her vibe looks rendered","watch till the end, it gets weirder","found lucia's AI twin","she's got more views than my whole channel","this AI girl is outworking all of us","gta 6 isn't out but her career is","zoom in on the details... still AI","made in seconds and fooling everyone","what happens when gamers get AI tools"]
L=["someone made her with one prompt","and she's already making money","no camera, no actress, just AI","creators are cashing in on this","the side hustle nobody talks about","she's not even a week old","you could make one tonight","this is the new influencer meta","comment REAL or AI","rockstar is watching fr","AI influencers are taking over","people pay for content like this","honestly can't tell anymore","this is just the beginning","her face was generated","not a single real frame of her","built for the gta 6 hype","send this to your gta group chat","she'd fit right in vice city","the internet keeps winning","zero editing skills needed","save this before it blows up","the future of content is here","she'll never ask for a raise","this is how people get rich now","your feed is full of them already","follow for more AI lucia"]
PAL=[('00E6FF','FFFFFF'),('FF3EA5','FFFFFF'),('FFE600','FFFFFF'),('7CFF3A','FFFFFF'),('FF8A00','FFFFFF'),('B388FF','FFFFFF')]
FONTS=['Archivo Black','Anton','Poppins']
def bgr(h): return f'&H00{h[4:6]}{h[2:4]}{h[0:2]}&'
def ts(t): h=int(t//3600); m=int(t%3600//60); s=t%60; return f'{h}:{m:02d}:{s:05.2f}'
def wrap(words,n):
    lines=[[]]; c=0
    for w in words:
        if c+len(w)+1>n and lines[-1]: lines.append([]); c=0
        lines[-1].append(w); c+=len(w)+1
    return lines
def dur(f): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
meta=[]; only=sys.argv[2:]
os.makedirs(OUT,exist_ok=True)
for k,cid in enumerate(ids):
    if only and cid not in only: continue
    src=f'{SRC}/clipzeno-lucia-{cid}.mp4'; d=dur(src); e0=max(2.5,d-3.0)
    r=random.Random('recap'+cid); acc,base=PAL[k%len(PAL)]; acc2=PAL[(k+2)%len(PAL)][0]; font=FONTS[k%len(FONTS)]
    big=132 if font=='Anton' else 112; small=92 if font=='Anton' else 80
    h=H[k]; l=L[(k*7+3)%len(L)]
    ass=['[Script Info]','ScriptType: v4.00+','PlayResX: 1080','PlayResY: 1920','WrapStyle: 2','ScaledBorderAndShadow: yes','','[V4+ Styles]',
     'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
     f'Style: H,{font},{{BIG}},{bgr(base)},{bgr(base)},&H00000000&,&H90000000&,-1,0,0,0,100,100,1,0,1,8,5,5,30,30,0,1',
     f'Style: B,{font},{{SMALL}},{bgr(base)},{bgr(base)},&H00000000&,&H90000000&,-1,0,0,0,100,100,1,0,1,7,4,5,30,30,0,1',
     '','[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    cw=0.44 if font=='Anton' else 0.62
    def fit(words,size,maxh):
        while True:
            hlx=wrap(words,max(8,int(1000/(size*cw))))
            if len(hlx)*size*1.22<=maxh or size<=60: return size,hlx
            size-=4
    hw=h.split(); n=len(hw); big,hl=fit(hw,big,372); step=min(0.17,1.4/n)
    flat=[(li,q,w) for li,line in enumerate(hl) for q,w in enumerate(line)]
    def wc(i,li,q): return bgr(acc) if i%3==0 else (bgr(acc2) if i%3==1 and len(flat)>4 and i%2 else bgr(base))
    hy=200
    for j in range(n):
        t0=j*step; t1=(j+1)*step if j<n-1 else d
        lines=[]; i=0
        for li,line in enumerate(hl):
            ws=[]
            for q,w in enumerate(line):
                if i<j: ws.append(f'{{\\alpha&H00&\\c{wc(i,li,q)}}}{w}')
                elif i==j: ws.append(f'{{\\alpha&H00&\\c{bgr(acc)}\\fscx140\\fscy140\\t(0,150,\\fscx100\\fscy100)}}{w}{{\\fscx100\\fscy100}}' if j<n-1 or True else w)
                else: ws.append(f'{{\\alpha&HFF&}}{w}')
                i+=1
            lines.append(' '.join(ws))
        if j==n-1: lines=[' '.join(f'{{\\c{wc(sum(len(x) for x in hl[:li])+q,li,q)}}}{w}' for q,w in enumerate(line)) for li,line in enumerate(hl)]; t0=j*step+0.15; ass.append(f'Dialogue: 0,{ts(j*step)},{ts(t0)},H,,0,0,0,,{{\\an5\\pos(540,{hy})}}'+'\\N'.join(lines[:-1]+[' '.join(f'{{\\c{bgr(acc)}\\fscx140\\fscy140\\t(0,150,\\fscx100\\fscy100)}}{w}' if q==len(hl[-1])-1 else f'{{\\c{wc(sum(len(x) for x in hl[:-1])+q,0,q)}}}{w}' for q,w in enumerate(hl[-1]))]))
        ass.append(f'Dialogue: 0,{ts(t0)},{ts(t1)},H,,0,0,0,,{{\\an5\\pos(540,{hy})}}'+'\\N'.join(lines))
    bw=l.split(); small,bl=fit(bw,small,300); t_start=min(1.4,step*n+0.2); per=(e0-t_start)/max(1,len(bw))
    by=1751
    for j in range(len(bw)):
        t0=t_start+j*per; t1=min(e0,t0+per); i=0; lines=[]
        for line in bl:
            ws=[]
            for w in line:
                ws.append(f'{{\\c{bgr(acc2)}\\fscx120\\fscy120\\t(0,120,\\fscx110\\fscy110)}}{w}{{\\c{bgr(base)}\\fscx100\\fscy100}}' if i==j else w); i+=1
            lines.append(' '.join(ws))
        ass.append(f'Dialogue: 0,{ts(t0)},{ts(t1)},B,,0,0,0,,{{\\an5\\pos(540,{by})}}'+'\\N'.join(lines))
    af=f'{OUT}/{cid}.ass'; open(af,'w').write('\n'.join(ass).replace('{BIG}',str(big)).replace('{SMALL}',str(small))+'\n')
    sat=round(r.uniform(1.04,1.16),2); con=round(r.uniform(1.0,1.06),2); bri=round(r.uniform(-0.01,0.03),3)
    vf=(f"drawbox=x=0:y=0:w=1080:h=398:color=black:t=fill,drawbox=x=0:y=1582:w=1080:h=338:color=black:t=fill:enable='lt(t,{e0})',"
        f"eq=saturation={sat}:contrast={con}:brightness={bri},ass={af}")
    o=f'{OUT}/clipzeno-lucia-n{cid[1:]}.mp4'
    p=subprocess.run(['ffmpeg','-loglevel','error','-y','-i',src,'-vf',vf,'-c:v','libx264','-crf','20','-preset','medium','-c:a','copy','-movflags','+faststart',o],capture_output=True,text=True)
    print(cid,round(d,2),font,'OK' if p.returncode==0 else p.stderr[-600:],flush=True)
    meta.append(dict(id=cid,new=os.path.basename(o),hook=h,line=l,dur=round(d,2)))
json.dump(meta,open(f'{OUT}/meta.json','w'),indent=0,ensure_ascii=False)
