# Bandar & Magarmach — film assembly: picture timeline + Hindi VO + code music/SFX.
# usage: python3 render.py OUT.mp4 [scale] [fps]   (scale<1 = workprint)
import sys, os, math, subprocess, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw as D
from draw import W, H, S, monkey, croc, water_over, river_shimmer, world, near_bank, draw_tree, ease

OUTF = sys.argv[1] if len(sys.argv) > 1 else 'film.mp4'
FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = ImageFont.truetype('' + os.path.join(os.path.dirname(HERE), '..', 'toon', 'fonts') + '/baloo-2-devanagari-800-normal.woff2', 74)
SR = 48000

# ---------------- voice timeline ----------------
TEMPO = [1.14, 1.0, 1.12, 1.06, 1.0]
STARTS = [0.35, 5.35, 7.35, 12.05, 16.35]
TEXT = ["बंदर भाई आओ मेरी पीठ पर बैठो नदी पार घुमा दूँ",
        "वाह मज़ा आ गया",
        "हे हे मेरी पत्नी को तुम्हारा दिल खाना है",
        "अरे दिल तो मैं पेड़ पर ही भूल आया जल्दी वापस चलो",
        "बुद्धू दिल कोई पेड़ पर रखता है क्या"]
KEY = [{"पीठ", "नदी"}, {"मज़ा"}, {"दिल", "खाना"}, {"दिल", "पेड़", "वापस"}, {"बुद्धू", "पेड़"}]

def load_vo():
    tracks = []
    for i, tp in enumerate(TEMPO):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{HERE}/vo/tn-l{i+1}.mp3', '-af', f'atempo={tp}', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
        tracks.append(np.frombuffer(raw, np.float32).copy())
    return tracks
VO = load_vo()
DUR = [len(v) / SR for v in VO]
END = 20.0
NF = int(END * FPS)

def word_times(i):
    """Spread words over the voiced span of line i, weighted by length; pauses found by RMS dips."""
    v = VO[i]; hop = int(SR * 0.02)
    rms = np.array([np.sqrt(np.mean(v[j:j + hop] ** 2)) for j in range(0, len(v) - hop, hop)])
    voiced = rms > rms.max() * 0.08
    words = TEXT[i].split()
    wts = np.array([len(w) + 2 for w in words], float)
    vt = np.where(voiced)[0]; t0, t1 = vt[0] * 0.02, vt[-1] * 0.02 + 0.02
    # time-warp: only voiced frames advance the word clock
    cum = np.cumsum(voiced.astype(float)); tot = cum[-1]
    bounds = np.concatenate([[0], np.cumsum(wts) / wts.sum()]) * tot
    out = []
    for k, w in enumerate(words):
        a = np.searchsorted(cum, bounds[k] + 0.5) * 0.02; b = np.searchsorted(cum, bounds[k + 1]) * 0.02
        out.append((STARTS[i] + a, STARTS[i] + max(b, a + 0.12), w))
    return out
WORDS = [word_times(i) for i in range(5)]

# ---------------- static plates ----------------
def plate_bank(seed=2):
    bg = world(W, 610, 760, seed=seed)
    bg, edge = near_bank(bg, 0, 330, 900)
    pil = Image.fromarray(bg.astype(np.uint8)); d = ImageDraw.Draw(pil)
    tip = draw_tree(d, 150, 980, s=0.95)
    return np.asarray(pil, np.float32), tip
BANK, TIP = plate_bank()
MID = world(W, 520, 620, seed=4)

def layer():
    im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def down(im): return np.asarray(im.resize((W, H), Image.LANCZOS), np.float32)
def comp(base, lay, water=None, t=0.0):
    a = lay[..., 3:4] / 255.0; rgb = lay[..., :3]
    if water is not None:
        tmp = np.dstack([rgb.copy(), lay[..., 3]]); rgb = water_over(tmp, water, t)[..., :3]
    return base * (1 - a) + rgb * a

def ripple(d, x, y, t0, t, n=3, big=1.0):
    for k in range(n):
        u = (t - t0) * 1.6 - k * 0.22
        if 0 < u < 1:
            rx = (30 + 160 * u) * big; ry = rx * 0.22
            c = (235, 248, 250, int(220 * (1 - u)))
            d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], outline=c, width=int(4 * S))

def splash(d, x, y, t0, t, big=1.0):
    u = (t - t0) / 0.6
    if not 0 <= u <= 1: return
    r = np.random.default_rng(int(x))
    for k in range(16):
        a = math.pi * (0.1 + 0.8 * r.random()); v = (180 + 260 * r.random()) * big
        px = x + math.cos(a) * v * u * 0.6; py = y - math.sin(a) * v * u + 700 * u * u * big
        rr = (10 - 7 * u) * big
        d.ellipse([(px - rr) * S, (py - rr) * S, (px + rr) * S, (py + rr) * S], fill=(225, 245, 250, int(255 * (1 - u * 0.7))))

def zoom(fr, z, cx, cy):
    if z <= 1.001: return fr
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8))
    w, h = W / z, H / z
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)

def speaking(i, t):
    s = STARTS[i]; return s <= t <= s + DUR[i]

def mouth_open(i, t):
    if not speaking(i, t): return 0.0
    j = int((t - STARTS[i]) * SR); v = VO[i][max(0, j - 800): j + 800]
    return float(min(1, np.sqrt(np.mean(v ** 2)) * 9)) if len(v) else 0.0

# ---------------- shots ----------------
CW_Y = 1030   # croc waterline (bank shots)
def shot_bank_open(t):
    """0 – 6.1: croc arrives, invites, turns; monkey hops onto its back."""
    fr = river_shimmer(BANK, 760, t)
    arrive = ease(t / 1.6)
    turned = t >= 4.75
    cx = 640 - 220 * arrive if not turned else 420
    bob = 4 * math.sin(t * 2.2)
    Lc, dc = layer()
    ripple(dc, cx, CW_Y + 6, 0.0, t, n=2); ripple(dc, 420, CW_Y + 6, 4.75, t, n=2, big=0.8)
    talk = mouth_open(0, t)
    croc(dc, cx, CW_Y + bob, k=0.95, face='grin', t=t, flip=not turned, jaw=0.15 + 0.5 * talk)
    fr = comp(fr, down(Lc), water=CW_Y + 20 + bob, t=t)
    # monkey: on branch eating jamun -> jump (4.95–5.6) -> rides
    Lm, dm = layer()
    j0, j1 = 4.95, 5.6
    bx, by = TIP[0], TIP[1] - 62
    lx, ly = 400, CW_Y + bob - 0.95 * 44 - 56
    if t < j0:
        eat = 0.5 + 0.5 * math.sin(t * 7) if t < 1.8 else 0.0
        face = 'happy'
        monkey(dm, bx, by, k=0.78, face=face, t=t, tail=1, arm=0.9 * eat if t < 1.8 else 0.0)
    elif t < j1:
        u = (t - j0) / (j1 - j0)
        x = bx + (lx - bx) * u; y = by + (ly - by) * u - 230 * math.sin(math.pi * u)
        monkey(dm, x, y, k=0.78, face='happy', t=t, tail=1, arm=1.0, squash=0.85)
    else:
        sq = 1 - 0.18 * math.exp(-(t - j1) * 10)
        monkey(dm, lx, ly + 10 * (1 - sq), k=0.78, face='happy', t=t, tail=1, arm=0.8 * (0.5 + 0.5 * math.sin(t * 8)), squash=sq)
        splash(dm, lx, CW_Y, j1, t, big=0.7)
    fr = comp(fr, down(Lm))
    return fr

def shot_river(t):
    """6.1 – 15.4: mid river ride; reveal; clever trick; croc turns back."""
    fr = river_shimmer(MID, 620, t, speed=160)
    reveal = STARTS[2] + 1.3   # 'दिल खाना' stretch
    turn = 14.6
    flip = t >= turn
    cx = 330; cy = 980 + 6 * math.sin(t * 2.4)
    L, d = layer()
    # passing lily pads + wake to sell motion
    for k in range(5):
        px = (900 + k * 260 - (t - 6.1) * 160 * (0.9 + 0.1 * k)) % 1300 - 200
        py = 700 + k * 120
        d.ellipse([(px - 34) * S, (py - 10) * S, (px + 34) * S, (py + 10) * S], fill=(70, 150, 70, 255), outline=(30, 60, 30, 255), width=int(3 * S))
        if k % 2 == 0: d.ellipse([(px - 6) * S, (py - 16) * S, (px + 10) * S, (py - 2) * S], fill=(246, 150, 190, 255))
    for k in range(4):
        u = ((t * 1.4 + k * 0.25) % 1.0)
        wx = cx - 120 - 200 * u; wy = cy + 24
        d.arc([(wx - 60 * u - 20) * S, (wy - 10) * S, (wx + 60 * u + 20) * S, (wy + 26 * u + 10) * S], 160, 200, fill=(235, 248, 250, int(200 * (1 - u))), width=int(4 * S))
    fr = comp(fr, down(L))
    Lc, dc = layer()
    talk = mouth_open(2, t)
    face = 'evil' if t >= STARTS[2] else 'grin'
    if t >= STARTS[3] + 1.3: face = 'grin'
    if flip: face = 'dumb' if t < turn + 0.4 else 'grin'
    croc(dc, cx if not flip else 390, cy, k=1.0, face=face, t=t, flip=flip, jaw=0.12 + 0.6 * talk)
    if abs(t - turn) < 0.6: ripple(dc, 360, cy + 20, turn, t, n=3)
    fr = comp(fr, down(Lc), water=cy + 26, t=t)
    Lm, dm = layer()
    mx = (cx - 40) if not flip else (cx + 100)
    my = cy - 44 - 56
    if t < STARTS[2]: mface = 'happy'
    elif t < STARTS[3]: mface = 'shock'
    elif t < STARTS[3] + 1.0: mface = 'think'
    else: mface = 'clever'
    arm = 0.9 * (0.5 + 0.5 * math.sin(t * 8)) if t < STARTS[2] else (0.0 if mface != 'clever' else 0.6)
    shake = 3 * math.sin(t * 60) if mface == 'shock' else 0
    monkey(dm, mx + shake, my, k=0.78, face=mface, t=t, tail=1, arm=arm, flip=flip)
    fr = comp(fr, down(Lm))
    # camera: push in on the reveal, back out for the trick
    if STARTS[2] <= t < STARTS[3]:
        z = 1 + 0.32 * ease((t - STARTS[2]) / 1.4)
        fr = zoom(fr, z, 470, 900)
    elif STARTS[3] <= t < STARTS[3] + 0.5:
        z = 1.32 - 0.32 * ease((t - STARTS[3]) / 0.5)
        fr = zoom(fr, z, 470, 900)
    return fr

def shot_bank_end(t):
    """15.4 – 20: back at the bank; monkey leaps to the branch and laughs; croc fooled, slaps water."""
    fr = river_shimmer(BANK, 760, t)
    arrive = ease((t - 15.4) / 0.6)
    cx = 600 - 180 * arrive
    bob = 4 * math.sin(t * 2.2)
    slap = 19.0
    Lc, dc = layer()
    face = 'grin' if t < 16.2 else 'dumb'
    jaw = 0.0 if t < 16.2 else 0.7
    croc(dc, cx, CW_Y + bob, k=0.95, face=face, t=t * (3 if t > slap - 0.3 else 1), flip=True, jaw=jaw)
    ripple(dc, cx, CW_Y + 6, 15.4, t, n=2)
    splash(dc, cx + 260, CW_Y, slap, t, big=1.2)
    fr = comp(fr, down(Lc), water=CW_Y + 20 + bob, t=t)
    Lm, dm = layer()
    j0, j1 = 15.65, 16.25
    sx_, sy_ = cx - 20, CW_Y + bob - 0.95 * 44 - 56
    bx, by = TIP[0], TIP[1] - 62
    if t < j0:
        monkey(dm, sx_, sy_, k=0.78, face='clever', t=t, tail=1, flip=True)
    elif t < j1:
        u = (t - j0) / (j1 - j0)
        x = sx_ + (bx - sx_) * u; y = sy_ + (by - sy_) * u - 200 * math.sin(math.pi * u)
        monkey(dm, x, y, k=0.78, face='happy', t=t, tail=1, arm=1.0, squash=0.85)
    else:
        bounce = abs(math.sin((t - j1) * 9)) * 8 * (1 if t > STARTS[4] else 0)
        monkey(dm, bx, by - bounce, k=0.78, face='laugh' if t >= STARTS[4] - 0.05 else 'happy', t=t, tail=1,
               arm=0.5 + 0.5 * math.sin(t * 10) if t > STARTS[4] else 0.2, flip=True)
    fr = comp(fr, down(Lm))
    return fr

def caption(fr, t):
    cur = None
    for i, ws in enumerate(WORDS):
        if ws[0][0] - 0.05 <= t <= ws[-1][1] + 0.35:
            idx = max([k for k, w in enumerate(ws) if w[0] <= t] or [0])
            cur = (i, ws, idx)
    if not cur: return fr
    i, ws, idx = cur
    start = (idx // 3) * 3
    chunk = ws[start:start + 3]
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    widths = [d.textlength(w[2] + ' ', font=FONT) for w in chunk]
    total = sum(widths); x = (W - total) / 2; y = 1110
    for (a, b, w), wd in zip(chunk, widths):
        on = a <= t
        if not on: x += wd; continue
        pop = 1 + 0.18 * max(0, 1 - (t - a) / 0.12)
        col = (255, 214, 40) if (w in KEY[i] or (a <= t < b and False)) else (255, 255, 255)
        f = FONT if pop < 1.02 else ImageFont.truetype(FONT.path, int(74 * pop))
        dy = -(f.size - 74) / 2
        d.text((x, y + dy), w, font=f, fill=col, stroke_width=9, stroke_fill=(20, 14, 10))
        x += wd
    return np.asarray(im, np.float32)

def grade(fr):
    yy, xx = np.mgrid[0:H, 0:W]
    v = 1 - 0.28 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    return fr * v[..., None] * np.array([1.03, 1.0, 0.96])
VIG = None

def frame(n):
    t = n / FPS
    if t < 6.1: fr = zoom(shot_bank_open(t), 1.16 + 0.03 * t / 6.1, 340, 800)
    elif t < 15.4: fr = shot_river(t)
    else: fr = zoom(shot_bank_end(t), 1.16, 340, 800)
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W]
        VIG = (1 - 0.26 * (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2))[..., None] * np.array([1.03, 1.0, 0.96])
    fr = fr * VIG
    fr = caption(fr, t)
    if t > END - 0.35: fr = fr * max(0, (END - t) / 0.35)
    return np.clip(fr, 0, 255).astype(np.uint8)

# ---------------- sound ----------------
def sound():
    n = int(END * SR); out = np.zeros((n, 2), np.float32)
    tt = np.arange(n) / SR
    # music bed: playful pentatonic plucks (marimba-ish) + soft bass, 112 bpm; darker during the reveal
    beat = 60 / 112
    scale = [0, 2, 4, 7, 9, 12, 14]
    rng = np.random.default_rng(3)
    def pluck(f, dur, amp):
        m = int(dur * SR); x = np.arange(m) / SR
        return amp * (np.sin(2 * np.pi * f * x) + 0.35 * np.sin(2 * np.pi * 4 * f * x) * np.exp(-x * 30)) * np.exp(-x * 7)
    k = 0; t = 0.0
    while t < END - 0.6:
        dark = STARTS[2] <= t < STARTS[3]
        root = 196.0 if not dark else 146.8
        sc = scale if not dark else [0, 3, 5, 7, 10, 12]
        f = root * 2 ** (sc[rng.integers(len(sc))] / 12)
        p = pluck(f, 0.5, 0.10 if not dark else 0.06)
        i = int(t * SR); m = min(len(p), n - i)
        pan = 0.5 + 0.3 * math.sin(k)
        out[i:i + m, 0] += p[:m] * (1 - pan); out[i:i + m, 1] += p[:m] * pan
        if k % 4 == 0:
            b = pluck(root / 2, 0.9, 0.16); m = min(len(b), n - i); out[i:i + m] += b[:m, None]
        t += beat / 2; k += 1
    # reveal sting: low drone swell + hit
    i0 = int((STARTS[2] + 1.2) * SR); m = int(1.6 * SR); x = np.arange(m) / SR
    st = 0.22 * np.sin(2 * np.pi * 55 * x) * np.exp(-x * 1.5) + 0.08 * np.sin(2 * np.pi * 82.4 * x) * np.exp(-x * 2)
    out[i0:i0 + m] += st[:, None]
    def noise_burst(t0, dur, amp, lo=True):
        i = int(t0 * SR); m = int(dur * SR); x = np.arange(m) / SR
        nz = rng.standard_normal(m).astype(np.float32)
        nz = np.convolve(nz, np.ones(12) / 12, 'same') if lo else nz
        e = np.exp(-x * (8 / dur))
        m2 = min(m, n - i); out[i:i + m2] += (amp * nz * e)[:m2, None]
    def whoosh(t0, dur):
        i = int(t0 * SR); m = int(dur * SR); x = np.arange(m) / SR
        nz = rng.standard_normal(m).astype(np.float32); nz = np.convolve(nz, np.ones(30) / 30, 'same')
        e = np.sin(np.pi * x / dur) ** 2
        m2 = min(m, n - i); out[i:i + m2] += (0.5 * nz * e)[:m2, None]
    whoosh(4.95, 0.6); noise_burst(5.6, 0.35, 0.5)          # jump + landing splash
    noise_burst(4.75, 0.3, 0.25)                             # croc turn
    noise_burst(14.6, 0.3, 0.25)                             # croc turns back
    whoosh(15.65, 0.6)                                       # leap to branch
    noise_burst(19.0, 0.6, 0.7)                              # tail slap splash
    # 'boing' when the monkey lands on the branch
    i = int(16.25 * SR); m = int(0.35 * SR); x = np.arange(m) / SR
    out[i:i + m] += (0.18 * np.sin(2 * np.pi * (300 + 500 * x) * x) * np.exp(-x * 8))[:, None]
    # duck music under voice, then add voice
    vo = np.zeros(n, np.float32)
    for i, v in enumerate(VO):
        a = int(STARTS[i] * SR); m = min(len(v), n - a); vo[a:a + m] += v[:m]
    env = np.convolve((np.abs(vo) > 0.02).astype(np.float32), np.ones(4800) / 4800, 'same')
    out *= (1 - 0.45 * np.clip(env * 3, 0, 1))[:, None]
    out += vo[:, None] * 0.95
    # fade out & peak safety
    fo = int(0.4 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    pk = np.abs(out).max(); out *= min(1.0, 0.71 / pk)   # ~-3 dBFS sample peak before AAC
    return out

if __name__ == '__main__':
    only = os.environ.get('ONLY')
    if only:  # stills at given times
        for ts in only.split(','):
            Image.fromarray(frame(int(float(ts) * FPS))).save(f'{HERE}/f_{ts}.png')
        sys.exit()
    wav = sound()
    import wave
    with wave.open(f'{HERE}/mix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((wav * 32767).astype('<i2').tobytes())
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', f'{HERE}/mix.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUTF], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(2) as p:
        for k, fr in enumerate(p.imap(frame, range(NF), chunksize=4)):
            ff.stdin.write(fr.tobytes())
            if k % 60 == 0: print('frame', k, flush=True)
    ff.stdin.close(); ff.wait()
    print('done', OUTF)
