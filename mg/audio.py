# mg audio: voice + own upbeat music + synthesized pop/boom/whoosh/stamp SFX at page events → mux with OUT.v.mp4
import sys, json, subprocess, os, numpy as np
OUT = sys.argv[1]; E = json.load(open(OUT + '.ev.json')); SR = 44100; TOT = E['total']; N = int(TOT * SR)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', E['voice'], '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
v = np.frombuffer(raw, np.float32); voice = np.zeros(N, np.float32); k = int(E['lead'] * SR); voice[k:k + len(v)] = v[:N - k]
rng = np.random.RandomState(E.get('seed', 3)); mus = np.zeros(N, np.float32); sfx = np.zeros(N, np.float32)
def add(buf, s0, sig):
    if 0 <= s0 < N: L = min(len(sig), N - s0); buf[s0:s0 + L] += sig[:L]
def note(m): return 440 * 2 ** ((m - 69) / 12)
bpm = 112; beat = 60 / bpm; prog = [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]]
for k in range(int(TOT / (beat / 2)) + 2):
    ch = prog[(k // 8) % 4]; s0 = int(k * beat / 2 * SR); t = np.arange(int(0.3 * SR)) / SR
    if k % 2 == 0 or rng.rand() < 0.5:   # bright pluck
        m = ch[rng.randint(4)] + 12; add(mus, s0, (0.10 * (np.sin(2 * np.pi * note(m) * t) + 0.3 * np.sin(4 * np.pi * note(m) * t)) * np.exp(-t * 16)).astype(np.float32))
    kt = np.arange(int(0.22 * SR)) / SR
    if k % 4 == 0: add(mus, s0, (0.32 * np.sin(2 * np.pi * (50 + 90 * np.exp(-kt * 35)) * kt) * np.exp(-kt * 12)).astype(np.float32))
    if k % 4 == 2: add(mus, s0, (0.06 * rng.randn(len(kt)) * np.exp(-kt * 25)).astype(np.float32))      # snare-ish
    if k % 2 == 1: ht = kt[:int(0.05 * SR)]; add(mus, s0, (0.025 * rng.randn(len(ht)) * np.exp(-ht * 80)).astype(np.float32))  # hat
for k in range(int(TOT / (beat * 4)) + 1):
    ch = prog[k % 4]; s0 = int(k * beat * 4 * SR); L = int(beat * 4 * SR); t = np.arange(L) / SR; env = np.minimum(1, t * 3) * np.minimum(1, (beat * 4 - t) * 3)
    add(mus, s0, (0.025 * env * sum(np.sin(2 * np.pi * note(m - 12) * t) for m in ch)).astype(np.float32))
    add(mus, s0, (0.09 * env * np.sin(2 * np.pi * note(ch[0] - 24) * t)).astype(np.float32))   # bass
def sfx_sig(kind):
    if kind == 'pop': t = np.arange(int(0.09 * SR)) / SR; return 0.35 * np.sin(2 * np.pi * (500 + 900 * t / 0.09) * t) * np.exp(-t * 45)
    if kind == 'boom': t = np.arange(int(0.5 * SR)) / SR; return 0.6 * np.sin(2 * np.pi * (45 + 120 * np.exp(-t * 18)) * t) * np.exp(-t * 7) + 0.12 * rng.randn(len(t)) * np.exp(-t * 20)
    if kind == 'stamp': t = np.arange(int(0.15 * SR)) / SR; return 0.5 * np.sin(2 * np.pi * (90 + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 30) + 0.2 * rng.randn(len(t)) * np.exp(-t * 60)
    t = np.arange(int(0.35 * SR)) / SR; n = rng.randn(len(t)); n = np.convolve(n, np.ones(30) / 30, 'same'); return 0.5 * n * np.sin(np.pi * t / 0.35) ** 2   # whoosh
last = {}
for e in E['ev']:
    s0 = int(e['t'] * SR)
    if e['k'] == 'pop' and s0 - last.get('pop', -SR) < 0.06 * SR: continue
    last[e['k']] = s0; add(sfx, s0, sfx_sig(e['k']).astype(np.float32))
duck = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(6000) / 6000, 'same')
mus = mus / (np.abs(mus).max() + 1e-6) * 0.33
mix = voice / (np.abs(voice).max() + 1e-6) * 0.95 + mus * (1 - 0.45 * np.clip(duck * 3, 0, 1)) + sfx * 0.45
mix = (mix / (np.abs(mix).max() + 1e-6) * 0.9).astype(np.float32); A = OUT + '.f32'; open(A, 'wb').write(mix.tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT + '.v.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', A, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-shortest', '-movflags', '+faststart', OUT], check=True)
for f in (A, OUT + '.v.mp4', OUT + '.ev.json'): os.remove(f)
