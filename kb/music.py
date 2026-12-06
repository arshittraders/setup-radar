"""Own ambient devotional bed (no known tune): tanpura-like drone + soft bansuri-like synth phrases.
python3 kb/music.py OUT.wav DUR SEED TONIC_HZ SCALE(bhupali|yaman|durga)"""
import sys, numpy as np, wave
OUT, DUR, SEED, F0, SC = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
SR = 44100; N = int(DUR * SR); rng = np.random.default_rng(SEED); t = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)

def pluck(f, n, amp):   # tanpura string: many harmonics, slow decay, slight jawari shimmer
    tt = np.arange(n) / SR; s = np.zeros(n)
    for h in range(1, 14):
        a = (1 / h ** 1.1) * (1 + 0.6 * np.sin(2 * np.pi * (0.35 + 0.07 * h) * tt + h))   # moving harmonics = jawari buzz
        s += a * np.sin(2 * np.pi * f * h * tt + rng.random() * 6.28) * np.exp(-tt * (0.35 + 0.08 * h))
    return amp * s * np.minimum(1, tt / 0.02)

# drone: Pa Sa' Sa' Sa (low) cycle, every ~1.1 s, 2 voices panned
pat = [F0 * 1.5 / 2, F0, F0, F0 / 2]; step = 1.15; k = 0; x = 0.0
while x < DUR:
    f = pat[k % 4]; i = int(x * SR); n = min(N - i, int(4.6 * SR)); s = pluck(f, n, 0.09)
    p = 0.35 + 0.3 * ((k % 2) == 0); L[i:i + n] += s * (1 - p); R[i:i + n] += s * p
    k += 1; x += step + rng.uniform(-0.03, 0.03)

# soft pad (Sa + Pa) for warmth
pad = 0.025 * (np.sin(2 * np.pi * F0 / 2 * t) + 0.6 * np.sin(2 * np.pi * F0 * 0.75 * t) + 0.3 * np.sin(2 * np.pi * F0 * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t))
L += pad; R += pad

SCALES = {'bhupali': [0, 2, 4, 7, 9], 'yaman': [0, 2, 4, 6, 7, 9, 11], 'durga': [0, 2, 5, 7, 9]}
sc = SCALES[SC]; deg = [s + 12 * o for o in (0, 1) for s in sc] + [24]

def flute(f, n, amp):   # breathy sine flute: vibrato after onset, soft attack/release, a little noise
    tt = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * tt) * np.minimum(1, tt / 0.6)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    s = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
    s += 0.05 * rng.standard_normal(n) * (0.5 + 0.5 * np.sin(ph))
    env = np.minimum(1, tt / 0.18) * np.minimum(1, (n / SR - tt) / 0.35)
    return amp * s * np.clip(env, 0, 1)

# melody: slow random walk phrases on the scale, rests between phrases
x = 2.0; cur = 2 + rng.integers(0, 3)
while x < DUR - 3:
    for _ in range(rng.integers(3, 6)):
        cur = int(np.clip(cur + rng.choice([-2, -1, -1, 1, 1, 2, 0]), 0, len(deg) - 1))
        d = rng.choice([0.9, 1.3, 1.8, 2.4]); f = F0 * 2 * 2 ** (deg[cur] / 12)
        i = int(x * SR); n = min(N - i, int((d + 0.4) * SR))
        if n <= 0: break
        s = flute(f, n, 0.05); L[i:i + n] += s * 0.55; R[i:i + n] += s * 0.45; x += d
    cur = int(np.clip(round(cur / 3) * 3, 0, len(deg) - 1)); x += rng.uniform(1.5, 3.0)

# simple reverb: a few feedback delays
def verb(s):
    o = s.copy()
    for dly, g in ((0.031, 0.35), (0.047, 0.3), (0.071, 0.25), (0.113, 0.2), (0.167, 0.15)):
        d = int(dly * SR); y = np.zeros_like(s)
        for r in range(4): y[d * (r + 1):] += s[:len(s) - d * (r + 1)] * g ** (r + 1)
        o += y
    return o
L, R = verb(L), verb(R)
fade = np.minimum(1, np.minimum(t / 2.0, (DUR - t) / 2.5)); L *= fade; R *= fade
m = max(np.abs(L).max(), np.abs(R).max()); L, R = L / m * 0.7, R / m * 0.7
pcm = (np.stack([L, R], 1) * 32767).astype('<i2')
w = wave.open(OUT, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
