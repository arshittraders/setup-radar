import json, numpy as np, wave
from scipy.signal import butter, sosfilt
import sys
TAG = sys.argv[1]; J = json.load(open(TAG + '.json')); ev = J['ev']
sr = 44100; T = J['info']['DUR']; n = int(sr * T); rng = np.random.default_rng(3)
def tt(d): return np.arange(int(sr * d)) / sr
def put(buf, sig, t0, g=1.0):
    i = int(t0 * sr)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += sig[:j - i] * g
mf = lambda m: 440 * 2 ** ((m - 69) / 12)
# ---------------- music: chill future-bass groove, 112 bpm ----------------
bpm = 112; b = 60 / bpm; L = np.zeros(n); Rr = np.zeros(n)
prog = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 60], [55, 59, 62, 65]]  # Am9 F C G
k = tt(.4); kick = np.sin(2 * np.pi * (48 + 110 * np.exp(-k * 28)) * k) * np.exp(-k * 7)
c = tt(.25); clap = sosfilt(butter(2, [900, 4000], 'band', fs=sr, output='sos'), rng.standard_normal(len(c))) * np.exp(-c * 18) * 1.6
h = tt(.06); hat = sosfilt(butter(2, 7000, 'high', fs=sr, output='sos'), rng.standard_normal(len(h))) * np.exp(-h * 70) * .5
duck = np.ones(n)
bars = int(T / (4 * b)) + 1
for bar in range(bars):
    ch = prog[bar % 4]; t0 = bar * 4 * b
    # pad (supersaw-ish, slow attack)
    d = tt(4 * b); env = np.minimum(1, d / .25) * np.exp(-d * .25)
    pad = sum(np.sign(np.sin(2 * np.pi * mf(m + 12) * d * (1 + det))) * .5 + np.sin(2 * np.pi * mf(m + 12) * d * (1 - det)) for m in ch for det in (0.003, -0.004)) / 16
    pad = sosfilt(butter(2, 2400, 'low', fs=sr, output='sos'), pad) * env
    put(L, pad, t0, .55); put(Rr, pad, t0 + .008, .55)
    for q in range(4):
        tq = t0 + q * b
        if tq > T - .3: break
        intro = bar == 0 and q < 2
        if not intro:
            put(L, kick, tq, .95); put(Rr, kick, tq, .95)
            i = int(tq * sr); duck[i:i + int(.22 * sr)] = np.minimum(duck[i:i + int(.22 * sr)], .35 + .65 * (np.arange(min(int(.22 * sr), n - i)) / (.22 * sr)))
        if q in (1, 3) and not intro: put(L, clap, tq, .55); put(Rr, clap, tq, .55)
        for e in range(2):
            put(L, hat, tq + e * b / 2 + (b / 4 if e else 0) * 0, .35 if e else .2); put(Rr, hat, tq + e * b / 2, .3 if e else .18)
        # bass
        bd = tt(b * .9); bass = np.sin(2 * np.pi * mf(ch[0] - 24) * bd) * np.minimum(1, bd * 60) * np.exp(-bd * 2.2)
        put(L, bass, tq, .55); put(Rr, bass, tq, .55)
        # pluck melody (pentatonic arp)
        for e, off in enumerate([0, 7, 12, 3] if bar % 2 == 0 else [12, 10, 7, 5]):
            pd = tt(b / 2); pl = (np.sin(2 * np.pi * mf(ch[0] + 24 + off) * pd) + .3 * np.sin(2 * np.pi * 2 * mf(ch[0] + 24 + off) * pd)) * np.exp(-pd * 9)
            if bar > 0 or q >= 2: put(L if e % 2 else Rr, pl, tq + e * b / 4 * 2 if e < 2 else tq + e * b / 4, .16)
mus = np.stack([L, Rr]); mus[:, :] *= duck * .9 + .1 * 1
# ---------------- SFX: ball on rails / chute / pegs ----------------
sfx = np.zeros(n)
vt = [(e[1], e[2]) for e in ev if e[0] == 'v']; secs = [(e[1], e[2]) for e in ev if e[0] == 'sec']
def kind_at(t):
    k = 'wire'
    for t0, kk in secs:
        if t0 <= t: k = kk
    return k
tick = tt(.05)
for e in ev:
    if e[0] == 'tick':
        f = 3200 + rng.uniform(-500, 600); v = e[2]
        s = (np.sin(2 * np.pi * f * tick) + .5 * np.sin(2 * np.pi * f * 1.51 * tick)) * np.exp(-tick * 120)
        put(sfx, s, e[1], .10 + .05 * min(v, 3.6))
# rolling noise
noise = rng.standard_normal(n)
roll_w = sosfilt(butter(2, [1800, 6000], 'band', fs=sr, output='sos'), noise)
roll_c = sosfilt(butter(2, [120, 700], 'band', fs=sr, output='sos'), noise)
envw = np.zeros(n); envc = np.zeros(n)
for i, (t0, v) in enumerate(vt):
    t1 = vt[i + 1][0] if i + 1 < len(vt) else T; a, bb = int(t0 * sr), min(n, int(t1 * sr)); k = kind_at(t0)
    if k == 'chute': envc[a:bb] = .55 * min(v, 3.6) / 3.6
    elif k in ('wire', 'turn'): envw[a:bb] = .10 * min(v, 3.6) / 3.6
sm = lambda x: np.convolve(x, np.ones(2000) / 2000, 'same')
sfx += roll_w * sm(envw) + roll_c * sm(envc)
for t0, k in secs:   # impact / whoosh at transitions
    im = tt(.3)
    if k == 'chute': put(sfx, np.sin(2 * np.pi * 140 * im) * np.exp(-im * 18) * .9, t0)
    elif k == 'drop':
        for j in range(6): put(sfx, np.sin(2 * np.pi * rng.uniform(380, 620) * im) * np.exp(-im * 30) * .45, t0 + .18 + j * .17)
    else: put(sfx, np.sin(2 * np.pi * 900 * im) * np.exp(-im * 40) * .25, t0)
# --- grow-ball extras: orb pops, hook whoosh, ending stings ---
for e in ev:
    if e[0] == 'orb' and e[1] < T:
        d = tt(.28); f = 520 * 2 ** (sum(1 for x in ev if x[0] == 'orb' and x[1] <= e[1]) / 6)
        put(sfx, np.sin(2 * np.pi * (f + 900 * d) * d) * np.exp(-d * 14) * .55, e[1])
    if e[0] == 'go':
        d = tt(.5); put(sfx, sosfilt(butter(2, [600, 5000], 'band', fs=sr, output='sos'), rng.standard_normal(len(d))) * np.sin(np.pi * d / .5) * .5, e[1] - .3)
    if e[0] == 'end':
        t0 = e[1]
        if e[2] == 'fit':
            for j, m in enumerate([72, 76, 79, 84]):
                d = tt(.45); put(sfx, (np.sin(2 * np.pi * mf(m) * d) + .4 * np.sin(4 * np.pi * mf(m) * d)) * np.exp(-d * 5) * .45, t0 + .55 + j * .11)
            d = tt(.8); put(sfx, sosfilt(butter(2, 3000, 'high', fs=sr, output='sos'), rng.standard_normal(len(d))) * np.exp(-d * 4) * .25, t0 + .7)
        else:
            d = tt(.35); put(sfx, np.sin(2 * np.pi * (180 - 120 * d) * d) * np.exp(-d * 9) * 1.0, t0 + .25)
            for j, m in enumerate([62, 61, 60, 55]):
                d = tt(.5 if j < 3 else 1.0); vib = np.sin(2 * np.pi * 5 * d) * (3 if j == 3 else 0)
                put(sfx, np.sign(np.sin(2 * np.pi * (mf(m) + vib) * d)) * np.exp(-d * 2.5) * .18, t0 + .55 + j * .42)
        # music down at the ending
        i = int(t0 * sr); mus[:, i:] *= np.linspace(1, .35, n - i)
mix = mus * .62 + np.stack([sfx, sfx]) * 1.0
fade = np.ones(n); fade[-int(.8 * sr):] = np.linspace(1, 0, int(.8 * sr)); fade[:int(.05 * sr)] = np.linspace(0, 1, int(.05 * sr)); mix *= fade
mix = mix / np.abs(mix).max() * .92
with wave.open(TAG + '-a.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((mix.T * 32767).astype(np.int16).tobytes())
print('ok', len([e for e in ev if e[0] == 'tick']), 'ticks', secs[:10])
