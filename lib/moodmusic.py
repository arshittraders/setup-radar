"""Mood-by-section royalty-free background music (all synthesized, no known tune).
usage: python3 lib/moodmusic.py sections.json out.wav [seed]
sections.json = [{"t":0,"d":5.2,"mood":"tension"}, ...]   moods: tension thoughtful playful proud upbeat warm
Each section gets its own tempo/instrument/chords; key + patterns change with seed so videos never repeat the same bed.
"""
import json, sys, wave
import numpy as np

SR = 44100
rng = None

def env(n, a=0.005, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a) * np.exp(-t / r)
    return e

def tone(f, dur, kind="sine", r=0.4, a=0.005):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "piano":
        w = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.6 for k in range(1, 6))
    elif kind == "pluck":
        w = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    elif kind == "pizz":
        w = np.sign(np.sin(2 * np.pi * f * t)) * 0.25 + np.sin(2 * np.pi * f * t)
    elif kind == "brass":
        w = sum(np.sin(2 * np.pi * f * k * t) * (0.7 ** k) for k in range(1, 8))
    elif kind == "bell":
        w = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t)
    else:
        w = np.sin(2 * np.pi * f * t)
    return w * env(n, a, r)

def pad(freqs, dur, vol=0.12, bright=0.3):
    n = int(dur * SR); t = np.arange(n) / SR; w = np.zeros(n)
    for f in freqs:
        for d in (-0.004, 0, 0.005):
            ff = f * (1 + d)
            w += np.sin(2 * np.pi * ff * t) + bright * np.sin(4 * np.pi * ff * t)
    fade = np.minimum(1, np.minimum(t / 0.6, (dur - t) / 0.6))
    return w / (3 * len(freqs)) * vol * np.clip(fade, 0, 1)

def kick(): n = int(0.25 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 14)
def noise(d, decay): n = int(d * SR); return rng.uniform(-1, 1, n) * np.exp(-np.arange(n) / SR * decay)
def tick(): return noise(0.04, 120) * 0.5

def add(buf, x, at, vol=1.0):
    i = int(at * SR)
    if i >= len(buf): return
    x = x[: len(buf) - i]; buf[i:i + len(x)] += x * vol

def hz(midi): return 440 * 2 ** ((midi - 69) / 12)

def section(mood, dur, key):
    out = np.zeros(int(dur * SR) + SR)
    minor = [[0, 3, 7], [-4, 0, 3], [-9, -5, 0], [-2, 2, 5]]   # i VI III VII
    major = [[0, 4, 7], [-5, -1, 2], [-3, 0, 4], [-7, -3, 0]]   # I V vi IV
    if mood == "tension":
        bpm = 96; b = 60 / bpm; root = key - 12
        out[:int(dur * SR)] += pad([hz(root), hz(root + 7)], dur, 0.16, 0.15)
        t = 0; i = 0
        while t < dur:
            add(out, kick() * 0.5 if i % 2 == 0 else tick(), t, 0.5); t += b / 2; i += 1
        rise = np.linspace(0, 1, int(min(2.0, dur) * SR)) ** 2
        tt = np.arange(len(rise)) / SR
        add(out, np.sin(2 * np.pi * (hz(key + 12) + 600 * rise) * tt) * rise * 0.05 + rng.uniform(-1, 1, len(rise)) * rise * 0.03, max(0, dur - len(rise) / SR))
    elif mood == "thoughtful":
        bpm = 78; b = 60 / bpm; prog = minor if rng.random() < .6 else major; pat = rng.choice([[0, 1, 2, 1], [0, 2, 1, 2], [0, 1, 2, 0]])
        t = 0; c = 0
        while t < dur:
            ch = prog[c % 4]
            out[int(t * SR):int(t * SR) + int(4 * b * SR)][:len(out) - int(t * SR)] += pad([hz(key + n - 12) for n in ch], 4 * b, 0.07, 0.1)[:len(out) - int(t * SR)]
            for k in range(4): add(out, tone(hz(key + 12 + ch[pat[k]]), 1.4, "piano", 0.6), t + k * b, 0.09)
            t += 4 * b; c += 1
    elif mood == "playful":
        bpm = 112; b = 60 / bpm; t = 0; i = 0; sc = [0, 2, 4, 7, 9, 12]
        mel = [int(x) for x in rng.choice(sc, 8)]
        while t < dur:
            add(out, tone(hz(key + 12 + mel[i % 8]), 0.25, "pizz", 0.08), t, 0.08)
            if i % 2 == 0: add(out, tone(hz(key - 12 + (0 if (i // 8) % 2 == 0 else 5)), 0.3, "pluck", 0.12), t, 0.12)
            if i % 4 == 2: add(out, noise(0.05, 80), t, 0.15)
            t += b / 2; i += 1
    elif mood == "proud":
        bpm = 90; b = 60 / bpm; t = 0; i = 0
        while t < dur:
            ch = major[i % 4]
            add(out, sum(tone(hz(key + n), 2 * b, "brass", 0.8, 0.03) for n in ch) / 3, t, 0.08)
            add(out, kick(), t, 0.35); add(out, kick(), t + b, 0.25)
            t += 2 * b; i += 1
    elif mood == "upbeat":
        bpm = 122; b = 60 / bpm; t = 0; i = 0; prog = major; arp = rng.choice([[0, 1, 2, 1, 2, 1, 0, 2], [0, 2, 1, 2, 0, 2, 1, 2]])
        while t < dur:
            ch = prog[(i // 8) % 4]
            if i % 2 == 0: add(out, kick(), t, 0.55)
            if i % 4 == 2: add(out, noise(0.12, 25), t, 0.18)
            add(out, noise(0.03, 200), t + b / 4, 0.06)
            add(out, tone(hz(key + 12 + ch[arp[i % 8]]), 0.3, "pluck", 0.15), t, 0.08)
            if i % 2 == 0: add(out, tone(hz(key - 12 + ch[0]), 0.45, "pluck", 0.25), t, 0.14)
            t += b / 2; i += 1
    else:  # warm
        bpm = 70; b = 60 / bpm; t = 0; c = 0
        while t < dur:
            ch = major[c % 4]
            seg = pad([hz(key + n - 12) for n in ch], 4 * b, 0.1, 0.2)
            add(out, seg, t, 1.0)
            for k in (0, 2): add(out, tone(hz(key + 24 + ch[(k + c) % 3]), 2.0, "bell", 0.9), t + k * b, 0.035)
            t += 4 * b; c += 1
    return out[:int(dur * SR)]

def main():
    global rng
    S = json.load(open(sys.argv[1])); seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    rng = np.random.default_rng(seed)
    key = 57 + int(rng.integers(-3, 4))   # around A3, changes per video
    total = max(s["t"] + s["d"] for s in S) + 1.0
    buf = np.zeros(int(total * SR) + SR)
    X = 0.45   # crossfade
    for s in S:
        seg = section(s["mood"], s["d"] + X, key + (0 if s["mood"] != "upbeat" else 3))
        n = len(seg); f = np.ones(n); k = int(X * SR)
        f[:k] = np.linspace(0, 1, k); f[-k:] = np.linspace(1, 0, k)
        add(buf, seg * f, max(0, s["t"] - X / 2))
    buf = buf[:int(total * SR)]
    buf /= max(1e-6, np.abs(buf).max()); buf *= 0.8
    with wave.open(sys.argv[2], "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((buf * 32767).astype(np.int16).tobytes())

main()
