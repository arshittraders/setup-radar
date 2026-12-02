import subprocess, json, random, sys, os
C='/tmp/lucia/c'; EC='/tmp/lucia/a/f2/creatorinseconds_end_card_BLACK (use Screen blend).mp4'; F='/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf'
picks=['l01','l06','l12','l14','l15','l17','l19','l22','l23','l26','l28','l36','l37','l39','l43','l45','l46','l54','l56','l57','l58','l59','l60','l53']
H=["no way people are making their own AI lucia now","this isn't lucia from gta 6... she's AI","gta 6 lucia but she's not real","wait... this lucia is fully AI","people are making AI girls like lucia in seconds","gta 6 lucia vs AI lucia, which one wins?","rockstar didn't make this lucia... AI did","this lucia was made with AI in seconds"]
L=["people be making money off anything nowadays","and they're making money off her","the internet is undefeated bro","you can make your own AI lucia in seconds","people are making money with AI girls like her","AI characters are the new side hustle fr","bro she doesn't even exist","gta 6 hype got people building AI girls now"]
idx={o['id']:o for o in json.load(open(C+'/index.json'))}
def wrap(t,n=26):
    w=t.split(); out=[]; cur=''
    for x in w:
        if len(cur)+len(x)+1>n and cur: out.append(cur); cur=x
        else: cur=(cur+' '+x).strip()
    out.append(cur); return out
def esc(s): return s.replace('\\','\\\\').replace("'","’").replace(':','\\:').replace('%','\\%').replace(',','\\,')
meta=[]
only=sys.argv[1:] 
for k,cid in enumerate(picks):
    if only and cid not in only: continue
    r=random.Random(cid+'v1'); h=H[k%len(H)]; l=L[(k*3+1)%len(L)]
    d=min(idx[cid]['dur'],14.0); d=round(d-0.05,2); e0=round(d-3,2)
    vf=[]
    # strip: scale clip to 1080 wide (1920 tall), crop 1080x1180 around upper-middle
    z0=round(d-4,2); Z=f"(1+0.22*clip((t-{z0})/3.2\\,0\\,1))"
    f=f"[0:v]scale=w='1080*{Z}':h='1920*{Z}':eval=frame,crop=1080:1180:x='(iw-1080)/2':y='max(0\\,min(ih-1180\\,ih*0.40-590))',setsar=1[clip];color=black:s=1080x1920:d={d}[bg];[bg][clip]overlay=0:400[b0]"
    y=170; hl=wrap(h,24); top=400-40-len(hl)*78
    for i,t in enumerate(hl): f+=f";[b{len(vf)}]drawtext=fontfile={F}:text='{esc(t)}':fontsize=64:fontcolor=white:x=(w-tw)/2:y={top+i*78}[b{len(vf)+1}]"; vf.append(1)
    ll=wrap(l,30)
    for i,t in enumerate(ll): f+=f";[b{len(vf)}]drawtext=fontfile={F}:text='{esc(t)}':fontsize=52:fontcolor=white:x=(w-tw)/2:y={1620+i*66}:enable='lt(t,{e0})'[b{len(vf)+1}]"; vf.append(1)
    f+=f";[1:v]trim=0:3,setpts=PTS-STARTPTS+{e0}/TB,format=gbrp,pad=1080:2420:0:500,crop=1080:1920:0:0[ec];[b{len(vf)}]format=gbrp[base];[base][ec]blend=all_mode=screen:eof_action=pass:shortest=0,format=yuv420p[v]"
    o=f'/tmp/lucia/out/clipzeno-lucia-{cid}.mp4'
    cmd=['ffmpeg','-loglevel','error','-y','-i',f'{C}/{cid}.mp4','-i',EC,'-filter_complex',f,'-map','[v]','-map','0:a?','-t',str(d),'-r','30','-c:v','libx264','-crf','21','-preset','medium','-c:a','aac','-b:a','160k','-movflags','+faststart',o]
    p=subprocess.run(cmd,capture_output=True,text=True)
    print(cid, d, 'OK' if p.returncode==0 else p.stderr[-800:], flush=True)
    meta.append(dict(id=cid,hook=h,line=l,dur=d))
json.dump(meta,open('/tmp/lucia/out/meta.json','w'),indent=0)
