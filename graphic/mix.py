"""mix.py <voice.mp3> <sfx.json> <out.wav> <amp.json> — voice + code-made music bed (ducked) + CC0 sfx → one track; also the voice
amplitude (30 fps, 0..1) for the waveform. Music: soft pad + pluck arpeggio + light kick, A minor (Am–F–C–G), 100 bpm. No samples, so no rights issues."""
import json, subprocess, sys, os
import numpy as np
SR = 44100
vf, sf, out, af = sys.argv[1:5]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def dec(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
v = dec(vf)
# amplitude for the waveform (voice time)
hop = SR // 30; rms = np.array([np.sqrt(np.mean(v[i:i + hop] ** 2)) for i in range(0, len(v), hop)])
ref = np.percentile(rms[rms > 0.005], 95) if (rms > 0.005).any() else 1
json.dump({'fps': 30, 'v': [round(float(min(1, x / ref)), 3) for x in rms]}, open(af, 'w'))
if not os.path.exists(sf): print('amp only'); sys.exit(0)
S = json.load(open(sf)); D = S['D']; lead = S['lead']; N = int(D * SR)
mix = np.zeros(N, np.float32); st = int(lead * SR); n = min(len(v), N - st); mix[st:st + n] += v[:n] * 1.0
# music
t = np.arange(N) / SR; bpm = 100; beat = 60 / bpm; bar = beat * 4
CH = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]      # Am F C G (midi)
f2 = lambda m: 440 * 2 ** ((m - 69) / 12)
mus = np.zeros(N, np.float32)
for ci in range(int(D / (bar * 2)) + 2):
    ch = CH[ci % 4]; a = int(ci * bar * 2 * SR); b = min(N, int((ci + 1) * bar * 2 * SR))
    if a >= N: break
    tt = t[a:b] - t[a]; env = np.minimum(1, tt / 0.8) * np.minimum(1, (bar * 2 - tt) / 0.6)
    for m in ch:
        fr = f2(m - 12); mus[a:b] += (0.5 * np.sin(2 * np.pi * fr * tt) + 0.18 * np.sin(4 * np.pi * fr * tt + 0.3)) * env * 0.06
    for k in range(16):                                          # eighth-note pluck arpeggio
        s0 = a + int(k * beat / 2 * SR); s1 = min(b, s0 + int(0.35 * SR))
        if s0 >= b: break
        m = ch[[0, 1, 2, 1][k % 4]] + 12; tk = t[s0:s1] - t[s0]
        mus[s0:s1] += np.sin(2 * np.pi * f2(m) * tk) * np.exp(-tk * 9) * 0.07
for k in range(int(D / beat)):                                   # soft kick on 1 and 3
    if k % 2: continue
    s0 = int(k * beat * SR); s1 = min(N, s0 + int(0.25 * SR)); tk = t[s0:s1] - t[s0]
    mus[s0:s1] += np.sin(2 * np.pi * (50 + 90 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 14) * 0.22
# duck under voice
env = np.zeros(N, np.float32); vv = np.abs(mix); w = int(0.15 * SR)
envv = np.convolve(vv, np.ones(w) / w, mode='same'); duck = 1 - 0.6 * np.clip(envv / 0.05, 0, 1)
fade = np.minimum(1, t / 0.6) * np.minimum(1, (D - t) / 1.2)
mix += mus * duck * fade * 0.9
# sfx
lib = json.load(open(os.path.join(ROOT, 'sfx', 'library.json')))
for x in S['sfx']:
    L = [e['file'] for e in lib if e['cat'] == x['cat']]
    if not L: continue
    s = dec(os.path.join(ROOT, L[x.get('n', 0) % len(L)])); p = int((x['t'] - x.get('lead', 0)) * SR)
    a = max(0, p); b = min(N, p + len(s))
    if b > a: mix[a:b] += s[a - p:b - p] * x.get('g', 0.4)
pk = np.max(np.abs(mix)) or 1; mix = mix / pk * 0.93
pcm = (mix * 32767).astype(np.int16)
import wave
with wave.open(out, 'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
print('mix', round(D, 2), 's; sfx', len(S['sfx']))
