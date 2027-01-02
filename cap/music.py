#!/usr/bin/env python3
"""Kiwtech own background music (code-made, no samples, copyright-safe). Different every seed.
usage: music.py OUT.wav DUR MOOD SEED   moods: lofi upbeat emotional corporate suspense devotional"""
import sys, wave, numpy as np

SR = 44100
def env(n, a=0.005, r=0.2):
    e = np.ones(n); ai = max(1, int(a * SR)); e[:ai] = np.linspace(0, 1, ai)
    ri = min(n, int(r * SR)); e[-ri:] *= np.linspace(1, 0, ri); return e
def tone(f, d, kind="sine", rng=None):
    n = int(d * SR); t = np.arange(n) / SR
    if kind == "sine": s = np.sin(2 * np.pi * f * t)
    elif kind == "keys":   # soft e-piano: few harmonics, fast decay
        s = (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) + .12 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 2.2)
    elif kind == "pluck": s = sum(np.sin(2 * np.pi * f * h * t) / h ** 1.4 for h in range(1, 7)) * np.exp(-t * 5)
    elif kind == "pad":
        s = sum(np.sin(2 * np.pi * f * (1 + dt) * t) for dt in (-.004, 0, .005)) / 3; s *= env(n, .4, .6)
    elif kind == "saw": s = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 9)) * np.exp(-t * 1.5)
    return s
def kick(): n = int(.35 * SR); t = np.arange(n) / SR; f = 110 * np.exp(-t * 18) + 45; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
def snare(rng): n = int(.2 * SR); t = np.arange(n) / SR; return (rng.standard_normal(n) * .6 + np.sin(2 * np.pi * 190 * t) * .4) * np.exp(-t * 22)
def hat(rng): n = int(.05 * SR); t = np.arange(n) / SR; x = rng.standard_normal(n); x = np.diff(np.concatenate([[0], x])); return x * np.exp(-t * 80) * .5

N2F = lambda m: 440 * 2 ** ((m - 69) / 12)
PROGS = {"major": [[0, 4, 7], [7, 11, 14], [9, 12, 16], [5, 9, 12]], "minor": [[0, 3, 7], [8, 12, 15], [3, 7, 10], [10, 14, 17]],
         "pop": [[0, 4, 7], [9, 12, 16], [5, 9, 12], [7, 11, 14]], "dark": [[0, 3, 7], [1, 5, 8], [0, 3, 7], [11, 14, 18]]}
MOODS = {  # bpm, prog, lead kind, drums(0/1/2), swing, root range
    "lofi": (78, "major", "keys", 1, .12, (55, 60)), "upbeat": (118, "pop", "pluck", 2, 0, (57, 62)),
    "emotional": (68, "minor", "keys", 0, 0, (52, 57)), "corporate": (104, "major", "pluck", 1, 0, (55, 60)),
    "suspense": (84, "dark", "pad", 0, 0, (45, 50)), "devotional": (72, "major", "sine", 0, 0, (57, 62)),
}
def main():
    out, dur, mood, seed = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4])
    bpm, pg, lead, dr, sw, rr = MOODS.get(mood, MOODS["lofi"]); rng = np.random.default_rng(seed)
    bpm *= rng.uniform(.95, 1.05); beat = 60 / bpm; root = int(rng.integers(rr[0], rr[1] + 1)); prog = [list(c) for c in PROGS[pg]]
    if rng.random() < .5: prog = prog[2:] + prog[:2]
    N = int((dur + 2) * SR); L = np.zeros(N); R = np.zeros(N)
    def add(sig, at, g=1.0, pan=.5):
        i = int(at * SR); j = min(N, i + len(sig));
        if i >= N: return
        L[i:j] += sig[:j - i] * g * (1 - pan); R[i:j] += sig[:j - i] * g * pan
    bar = 4 * beat; nb = int(dur / bar) + 2; K, HH = kick(), None
    for b in range(nb):
        ch = prog[b % len(prog)]; t0 = b * bar
        for k, nt in enumerate(ch):   # chord pad / keys
            f = N2F(root + nt); add(tone(f, bar * 1.05, "pad"), t0, .09 if mood != "suspense" else .12, .3 + .2 * k)
        add(tone(N2F(root + ch[0] - 12), bar * .95, "sine") * env(int(bar * .95 * SR), .01, .3), t0, .18 if mood != "devotional" else .1)   # bass
        steps = 8 if mood in ("upbeat", "corporate") else 4
        for s in range(steps):   # lead arpeggio (different every seed)
            if rng.random() < (.35 if mood in ("emotional", "suspense") else .6):
                nt = ch[int(rng.integers(0, 3))] + 12 * int(rng.integers(0, 2)); d = bar / steps
                off = (sw * d if s % 2 else 0); add(tone(N2F(root + nt + 12), d * 1.6, lead), t0 + s * d + off, .11, float(rng.uniform(.25, .75)))
        if dr:
            for q in range(4):
                tq = t0 + q * beat
                if q in (0, 2) or (dr == 2): add(K, tq, .5 if dr == 2 else .38)
                if q in (1, 3): add(snare(rng), tq, .16 if dr == 2 else .1, .55)
                for h in range(2 if dr == 1 else 4): add(hat(rng), tq + h * beat / (2 if dr == 1 else 4) + (sw * beat / 2 if h % 2 else 0), .12, .65)
        if mood == "suspense" and b % 2 == 0: add(tone(N2F(root + 24), bar * 2, "pad") * .6, t0, .05, .8)
    m = np.stack([L, R], 1)[: int(dur * SR)]
    fo = min(len(m), int(2.0 * SR)); m[-fo:] *= np.linspace(1, 0, fo)[:, None]; fi = int(.6 * SR); m[:fi] *= np.linspace(0, 1, fi)[:, None]
    m = m / (np.abs(m).max() + 1e-9) * .85
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 32767).astype(np.int16).tobytes())
if __name__ == "__main__": main()
