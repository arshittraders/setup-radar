# Kiwtech Studio style reel: 15 styles x 5 s, beat-cut at 96 bpm, music + SFX only, name captions.
import subprocess, math, os, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, SR = 720, 1280, 30, 48000
FD = '/home/claude/setup-radar/toon/fonts/'
FH = lambda n: ImageFont.truetype(FD + 'baloo-2-devanagari-800-normal.woff2', n)
FL = lambda n: ImageFont.truetype(FD + 'baloo-2-latin-800-normal.woff2', n)
P = [l.strip().split('|') for l in open(f'{HERE}/picks.txt', encoding='utf-8') if l.strip()]
P[3][2], P[3][3] = 'गेस द सॉन्ग', 'Guess the Song Simulation'
N = len(P)
BPM = 96; BEAT = 60 / BPM; BAR = 4 * BEAT          # 2.5 s
SEG = 2 * BAR                                       # 5.0 s per style
INTRO, OUTRO = BAR, BAR + BEAT * 2                  # 2.5 s, 3.75 s
CUTS = [INTRO + i * SEG for i in range(N + 1)]       # cut times (last = outro start)
END = CUTS[-1] + OUTRO
NF = int(round(END * FPS))

def load(f, start, dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', f'{HERE}/src/{f}', '-t', str(dur), '-an',
                          '-vf', f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, stdin=subprocess.DEVNULL).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return a

TR = 0.3  # transition length (centred on the cut)
_CACHE = {}
def getclip(i):
    if i not in _CACHE:
        for k in [k for k in _CACHE if k < i - 1]: del _CACHE[k]
        f, o, _, _ = P[i]; _CACHE[i] = load(f, float(o) - TR / 2, SEG + TR + 0.1)
    return _CACHE[i]
THUMBS = [Image.fromarray(load(f, float(o) + 2.0, 0.05)[0]) for f, o, _, _ in P]

def clip_frame(i, t):
    """frame of clip i at absolute time t (clip i covers CUTS[i]-TR/2 .. CUTS[i+1]+TR/2)."""
    c = getclip(i); k = int((t - (CUTS[i] - TR / 2)) * FPS)
    return c[max(0, min(len(c) - 1, k))].astype(np.float32)

# ---------- caption chip ----------
def chip(i, t_in):
    _, _, hi, en = P[i]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    u = min(1, max(0, t_in / 0.28)); e = 1 - (1 - u) ** 3
    x0 = -560 + 600 * e
    y0 = 1078
    fh, fe, fn = FH(64), FL(30), FL(44)
    wh = d.textlength(hi, font=fh); we = d.textlength(en, font=fe)
    bw = max(wh, we) + 150
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + 138], 30, fill=(18, 14, 28, 225))
    d.rounded_rectangle([x0, y0, x0 + 16, y0 + 138], 8, fill=(255, 196, 40, 255))
    d.ellipse([x0 + 30, y0 + 26, x0 + 108, y0 + 104], fill=(255, 196, 40, 255))
    d.text((x0 + 69, y0 + 66), f'{i + 1:02d}', font=fn, fill=(20, 14, 10), anchor='mm')
    d.text((x0 + 128, y0 + 12), hi, font=fh, fill='white')
    d.text((x0 + 130, y0 + 92), en, font=fe, fill=(255, 210, 90))
    # counter top-right
    d.rounded_rectangle([W - 150, 40, W - 30, 92], 26, fill=(18, 14, 28, int(200 * e)))
    d.text((W - 90, 66), f'{i + 1}/{N}', font=FL(32), fill=(255, 255, 255, int(255 * e)), anchor='mm')
    return np.asarray(im, np.float32)

def over(fr, rgba):
    a = rgba[..., 3:4] / 255; return fr * (1 - a) + rgba[..., :3] * a

# ---------- intro / outro ----------
BG = None
def bg():
    global BG
    if BG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        BG = np.dstack([40 + 30 * yy / H, 18 + 10 * yy / H, 60 + 40 * (1 - yy / H)])
    return BG.copy()
def mosaic(t, z):
    im = Image.fromarray(bg().astype(np.uint8)); cols, rows = 3, 5; tw, th = 228, 405
    big = Image.new('RGB', (cols * tw + 24, rows * th + 24), (30, 16, 50))
    for k in range(cols * rows):
        th_ = THUMBS[k % N].resize((tw - 12, th - 12)); big.paste(th_, ((k % cols) * tw + 18, (k // cols) * th + 18))
    bw, bh = big.size; s = z
    big = big.resize((int(bw * s), int(bh * s)))
    im.paste(big, (int(W / 2 - big.size[0] / 2), int(H / 2 - big.size[1] / 2)))
    return np.asarray(im, np.float32)
def title(fr, lines, t, y=560):
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)).convert('RGBA'); ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rectangle([0, y - 150, W, y + 230], fill=(12, 8, 20, 190))
    for j, (txt, f, col) in enumerate(lines):
        u = min(1, max(0, (t - j * 0.18) / 0.25)); s = 0.6 + 0.4 * (1 - (1 - u) ** 3) + 0.08 * math.sin(min(1, u) * math.pi)
        if u <= 0: continue
        ff = f(int(f(10).size * 0 + (f(80).size) * s)) if False else f
        d.text((W / 2, y + j * 110), txt, font=ff, fill=col + (int(255 * u),), anchor='mm', stroke_width=6, stroke_fill=(12, 8, 20, int(255 * u)))
    im.alpha_composite(ov); return np.asarray(im.convert('RGB'), np.float32)

def intro(t):
    fr = mosaic(t, 1.25 - 0.25 * min(1, t / INTRO))
    fr = fr * 0.55
    return title(fr, [('हम क्या क्या', FH(92), (255, 255, 255)), ('बना सकते हैं', FH(92), (255, 200, 40)), (f'{N} STYLES  |  1 MINUTE', FL(44), (220, 220, 240))], t)
def outro(t):
    fr = mosaic(t, 0.82 + 0.06 * t / OUTRO) * 0.6
    return title(fr, [('ये सब बन सकता है', FH(80), (255, 255, 255)), ('Kiwtech Studio', FL(84), (255, 200, 40)), ('आपको कौन सा स्टाइल चाहिए', FH(50), (220, 220, 240))], t, y=540)

def whip(a, b, u, kind):
    """transition from frame a to b, u in 0..1"""
    if kind == 0:   # whip left with motion blur
        off = int(W * u); fr = np.concatenate([a[:, off:], b[:, :off]], axis=1) if off > 0 else a
        k = int(40 * math.sin(math.pi * u)) + 1
        return np.asarray(Image.fromarray(fr.astype(np.uint8)).filter(ImageFilter.BoxBlur(k // 3)), np.float32) if k > 3 else fr
    if kind == 1:   # zoom punch
        src = a if u < 0.5 else b; z = 1 + 0.35 * math.sin(math.pi * u)
        im = Image.fromarray(src.astype(np.uint8)); w, h = W / z, H / z
        return np.asarray(im.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2)), np.float32)
    if kind == 2:   # flash
        src = a if u < 0.5 else b; f = math.sin(math.pi * u); return src * (1 - f) + 255 * f
    # slide up
    off = int(H * u); return np.concatenate([a[off:], b[:off]], axis=0) if off > 0 else a

def frame(n):
    t = n / FPS
    if t < INTRO - TR / 2: return intro(t)
    for i in range(N + 1):
        c = CUTS[i]
        if c - TR / 2 <= t < c + TR / 2:   # transition
            u = (t - (c - TR / 2)) / TR
            a = intro(t) if i == 0 else over(clip_frame(i - 1, t), chip(i - 1, t - CUTS[i - 1]))
            b = outro(t - c) if i == N else over(clip_frame(i, t), chip(i, t - c))
            return whip(a, b, u, i % 4)
    if t >= CUTS[N]: return outro(t - CUTS[N])
    i = int((t - INTRO) // SEG)
    fr = clip_frame(i, t)
    return over(fr, chip(i, t - CUTS[i]))

# ---------- music + SFX ----------
def dec(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.float32).copy()
def sound():
    n = int(END * SR); L = np.zeros(n, np.float32); Rr = np.zeros(n, np.float32); rng = np.random.default_rng(1)
    duck = np.ones(n, np.float32)
    def add(t0, s, g=1.0, pan=0.5):
        i = int(t0 * SR)
        if i >= n: return
        m = min(len(s), n - i); L[i:i + m] += s[:m] * g * (1 - pan) * 1.4; Rr[i:i + m] += s[:m] * g * pan * 1.4
    def env(m, a, d): x = np.arange(m) / SR; return np.minimum(1, x / max(a, 1e-4)) * np.exp(-x / d)
    def kick():
        m = int(0.35 * SR); x = np.arange(m) / SR; f = 45 + 90 * np.exp(-x * 30); ph = 2 * np.pi * np.cumsum(f) / SR
        return np.sin(ph) * np.exp(-x * 9)
    def snare():
        m = int(0.25 * SR); x = np.arange(m) / SR; nz = rng.standard_normal(m); nz = nz - np.convolve(nz, np.ones(6) / 6, 'same')
        return (0.6 * nz * np.exp(-x * 18) + 0.4 * np.sin(2 * np.pi * 190 * x) * np.exp(-x * 25))
    def hat():
        m = int(0.06 * SR); nz = rng.standard_normal(m); nz = nz - np.convolve(nz, np.ones(3) / 3, 'same'); return nz * np.exp(-np.arange(m) / SR * 70)
    def pluck(f, d=0.45):
        m = int(d * SR); x = np.arange(m) / SR; s = sum(np.sin(2 * np.pi * f * h * x) / h for h in (1, 2, 3, 4)); return s * env(m, 0.003, 0.18)
    def bass(f, d):
        m = int(d * SR); x = np.arange(m) / SR; s = np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x); return s * env(m, 0.005, d * 0.8)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]   # Am F C G
    nb = int(END / BEAT) + 1
    for b in range(nb):
        t0 = b * BEAT
        if t0 > END - 1.0: break
        intro_part = t0 < INTRO; outro_part = t0 >= CUTS[N]
        ch = prog[(b // 4) % 4]
        add(t0, kick(), 0.55); i0 = int(t0 * SR); duck[i0:i0 + int(0.18 * SR)] *= np.linspace(0.45, 1, int(0.18 * SR))[:max(0, min(int(0.18 * SR), n - i0))] if i0 < n else 1
        if b % 2 == 1 and not intro_part: add(t0, snare(), 0.28)
        for hh in range(2): add(t0 + hh * BEAT / 2, hat(), 0.08 if hh else 0.05, 0.7)
        if not intro_part:
            add(t0, bass(hz(ch[0] - 24), BEAT * 0.9), 0.22)
            add(t0 + BEAT / 2, bass(hz(ch[0] - 12), BEAT * 0.4), 0.10)
        arp = [ch[0], ch[1], ch[2], ch[1] + 12][b % 4] + 12
        add(t0, pluck(hz(arp)), 0.06, 0.35); add(t0 + BEAT / 2, pluck(hz(ch[2] + 12)), 0.04, 0.65)
        if b % 4 == 0: [add(t0, pluck(hz(m_), 1.2), 0.035, 0.5) for m_ in ch]
    music_L, music_R = L * duck, Rr * duck
    L[:] = music_L; Rr[:] = music_R
    # SFX: a different whoosh on every cut, its peak on the cut
    def place(rel, t_act, g, pan=0.5):
        s = dec('/home/claude/setup-radar/' + rel); e = np.convolve(np.abs(s), np.ones(480) / 480, 'same'); pk = int(np.argmax(e))
        s = s / (np.abs(s).max() + 1e-9); i0 = int(t_act * SR) - pk
        if i0 < 0: s = s[-i0:]; i0 = 0
        add(i0 / SR, s, g, pan)
    wh = ['sfx/whoosh/whoosh_02.mp3', 'sfx/whoosh/whoosh_03.mp3', 'sfx/whoosh/whoosh_06.mp3', 'sfx/whoosh/whoosh_07.mp3', 'sfx/whoosh/whoosh_09.mp3', 'sfx/whoosh/whoosh_10.mp3', 'sfx/whoosh/whoosh_08.mp3']
    for i, c in enumerate(CUTS):
        place(wh[i % len(wh)], c, 0.32, 0.35 + 0.3 * (i % 2))
        if i < N: place('sfx/pop/pop_04.mp3', c + 0.22, 0.18, 0.3)       # caption pop
    place('sfx/riser/riser_04.mp3', CUTS[N] - 0.05, 0.22)
    place('sfx/impact/impact_01.mp3', CUTS[N] + 0.02, 0.35)
    place('sfx/magic/magic_01.mp3', 0.35, 0.18)
    place('sfx/ding/ding_01.mp3', END - 1.4, 0.2)
    out = np.stack([L, Rr], 1)
    fo = int(0.8 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    fi = int(0.05 * SR); out[:fi] *= np.linspace(0, 1, fi)[:, None]
    out *= 0.71 / np.abs(out).max()
    return out

if __name__ == '__main__':
    import sys
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(np.clip(frame(int(float(ts) * FPS)), 0, 255).astype(np.uint8)).save(f'{HERE}/s_{ts}.png')
        print('END', END); sys.exit()
    a = sound()
    with wave.open(f'{HERE}/reelmix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    out = sys.argv[1] if len(sys.argv) > 1 else 'kiwtech-styles-reel.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{HERE}/reelmix.wav',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for k in range(NF):
        ff.stdin.write(np.clip(frame(k), 0, 255).astype(np.uint8).tobytes())
        if k % 300 == 0: print('frame', k, flush=True)
    ff.stdin.close(); ff.wait(); print('done', out, END)
