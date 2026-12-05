import json,sys,subprocess,numpy as np,wave
WK=sys.argv[1]; J=json.load(open(WK+'/tm.json')); SR=44100; N=int(J['TOTAL']*SR)+1
def rd(f):
    raw=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','s16le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768
vo=np.zeros(N,np.float32)
for f,t0 in J['parts']:
    a=rd(f); s=int(t0*SR); e=min(N,s+len(a)); vo[s:e]+=a[:e-s]
seed=sum(map(ord,WK))%1000; rng=np.random.default_rng(seed)
# emotional pluck + pad, key/chords vary per video
roots=[[57,53,48,55],[50,46,53,48],[52,48,55,50],[55,52,48,50]][seed%4]
bpm=[84,90,96,88][seed%4]; B=60/bpm; mus=np.zeros(N,np.float32); tt=np.arange(N)/SR
def f(m): return 440*2**((m-69)/12)
def pluck(t0,freq,amp,dec=3.0,ln=1.6):
    s=int(t0*SR); n=int(ln*SR); e=min(N,s+n)
    if s>=N: return
    x=np.arange(e-s)/SR; w=amp*np.exp(-x*dec)*(np.sin(2*np.pi*freq*x)+.35*np.sin(4*np.pi*freq*x)+.12*np.sin(6*np.pi*freq*x))
    mus[s:e]+=w
bar=0; t0=0.0
while t0<J['TOTAL']:
    r=roots[bar%4]; minor = (bar%4)==0
    ch=[r, r+(3 if minor else 4), r+7]
    # pad
    s=int(t0*SR); e=min(N,int((t0+4*B)*SR)); x=np.arange(e-s)/SR
    pad=sum(np.sin(2*np.pi*f(m)*x+0.3*np.sin(2*np.pi*.3*x)) for m in ch)*0.035*np.minimum(1,x*2)*np.minimum(1,(4*B-x)*2)
    mus[s:e]+=pad
    pluck(t0,f(r-12),.16,2.0,4*B)  # bass
    arp=[0,1,2,1,2,0,2,1]
    for k in range(8): pluck(t0+k*B/2,f(ch[arp[(k+bar)%8]]+12),.075 if k%2 else .1,4.0,1.2)
    if bar%2==1: pluck(t0+3*B,f(ch[2]+24),.05,3,1.5)
    # soft kick on 1 and 3 after the first 2 bars
    if bar>=2:
        for k in (0,2):
            s=int((t0+k*B)*SR); n=int(.3*SR); e=min(N,s+n); x=np.arange(max(0,e-s))/SR
            mus[s:e]+=.22*np.sin(2*np.pi*(50+70*np.exp(-x*30))*x)*np.exp(-x*10)
    bar+=1; t0+=4*B
env=np.minimum(1,tt/1.2)*np.minimum(1,(J['TOTAL']-tt)/1.8); mus*=env
mus/=max(1e-6,np.abs(mus).max()); mus*=.55
def ww(fn,a):
    a=np.clip(a,-1,1); b=(a*32767).astype(np.int16)
    with wave.open(fn,'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b.tobytes())
ww(WK+'/vo.wav',vo); ww(WK+'/m.wav',mus)
