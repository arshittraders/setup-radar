# OrthoZing soundtrack: numpy music (warm plucks + pad + soft beat), voice placed on the timeline, music ducked under voice.
# usage: python3 oz/audio.py timeline.json out.wav   timeline: {dur, mood: emo|calm, lift: sec (brighter after), lines: [{file, at}]}
import json, sys, subprocess, numpy as np
SR = 44100
T = json.load(open(sys.argv[1])); N = int(T['dur'] * SR); rng = np.random.default_rng(T.get('seed', 7))
def load(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
voice = np.zeros(N, np.float32)
for l in T['lines']:
    v = load(l['file']); i = int(l['at'] * SR); v = v[:max(0, N - i)]; voice[i:i + len(v)] += v
voice /= max(1e-6, np.sqrt(np.mean(voice[np.abs(voice) > 1e-3] ** 2))) / 0.2   # voice RMS ≈ -14 dBFS while speaking
def pluck(f, d, br=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    s = sum((0.6 / k) * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2.2 + k * 1.4) / br) for k in range(1, 6))
    return (s * np.minimum(1, t / 0.004)).astype(np.float32)
def pad(fs, d):
    n = int(d * SR); t = np.arange(n) / SR; s = np.zeros(n, np.float32)
    for f in fs:
        for dt in (-0.3, 0.3): s += np.sin(2 * np.pi * (f + dt) * t + rng.random() * 6)
    env = np.minimum(1, t / 0.6) * np.minimum(1, (d - t) / 0.6)
    return (s * env / len(fs) / 2).astype(np.float32)
m2f = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = {'Am': [57, 60, 64], 'F': [53, 57, 60], 'C': [48, 52, 55], 'G': [55, 59, 62], 'Em': [52, 55, 59], 'Dm': [50, 53, 57]}
mood = T.get('mood', 'emo'); bpm = 84 if mood == 'emo' else 80; beat = 60 / bpm; bar = 4 * beat
prog1 = ['Am', 'F', 'C', 'G'] if mood == 'emo' else ['C', 'Am', 'F', 'G']
prog2 = ['C', 'G', 'Am', 'F'] if mood == 'emo' else ['F', 'G', 'Em', 'Am']
lift = T.get('lift', T['dur'] * 0.55)
mus = np.zeros(N + SR * 4, np.float32)
def add(x, at, g=1.0):
    i = int(at * SR); mus[i:i + len(x)] += g * x[:len(mus) - i]
b = 0
while b * bar < T['dur']:
    t0 = b * bar; up = t0 >= lift; ch = CH[(prog2 if up else prog1)[b % 4]]
    add(pad([m2f(n) for n in ch] + [m2f(ch[0] - 12)], bar + 0.6), t0, 0.22)
    arp = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[2]]
    for k, n in enumerate(arp):
        if not up and k % 2: continue
        add(pluck(m2f(n + 12), 1.2), t0 + k * beat / 2, 0.30 if up else 0.34)
    add(pluck(m2f(ch[0] - 12), 2.0, 2), t0, 0.5)
    if up:   # soft heartbeat kick + shaker once it turns hopeful
        for k in range(4):
            t = np.arange(int(0.25 * SR)) / SR; add((np.sin(2 * np.pi * (55 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14)).astype(np.float32), t0 + k * beat, 0.55)
            sh = rng.standard_normal(int(0.06 * SR)).astype(np.float32) * np.exp(-np.arange(int(0.06 * SR)) / SR * 60)
            add(np.diff(sh, prepend=0), t0 + k * beat + beat / 2, 0.10)
    b += 1
mus = mus[:N]
mus /= np.sqrt(np.mean(mus ** 2)) / 0.13   # music alone ≈ -18 dBFS (a bit loud in gaps)
# ducking: smoothed voice envelope (fast attack, slow release)
hop = 441; e = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same'))[::hop]
g = np.zeros_like(e); a = 0
for i, x in enumerate(e):
    tgt = 1.0 if x > 0.02 else 0.0; a = a + (tgt - a) * (0.5 if tgt > a else 0.06); g[i] = a
gain = 1 - 0.6 * np.interp(np.arange(N) / hop, np.arange(len(g)), g)
fade = np.minimum(1, np.arange(N) / (0.4 * SR)) * np.minimum(1, (N - np.arange(N)) / (1.5 * SR))
out = voice + mus * gain * fade
out = np.tanh(out * 1.1) / np.tanh(1.1)
st = np.stack([out, out], 1)
import wave
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(st, -1, 1) * 32000).astype(np.int16).tobytes()); w.close()
print('audio ok', T['dur'])
