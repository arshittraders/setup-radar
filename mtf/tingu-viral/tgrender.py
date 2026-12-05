# Tingu — "Madam viral" film: timeline, captions, sound. usage: python3 tgrender.py out.mp4 | ONLY=1,2,3 python3 tgrender.py
import sys, os, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from draw import W, H, S, OUT, ease, _e, _l, _p, _a
LAT = '/home/claude/setup-radar/toon/fonts/baloo-2-latin-800-normal.woff2'
from tg import room, desk, phone, tingu, madam, F, SR, FPS

OUTF = sys.argv[1] if len(sys.argv) > 1 else 'tingu-mtf.mp4'
TEMPO = [1.0, 1.0, 1.05, 1.05, 1.0]
STARTS = [0.6, 3.6, 6.1, 11.2, 15.8]
WHO = ['M', 'T', 'M', 'M', 'T']
TEXT = ["टिंगू क्लास में मोबाइल लाओ इधर", "मैडम बस एक रील", "ये क्या मेरी डाँट पर दस लाख व्यूज़",
        "टिंगू बेटा एक और बनाओ इस बार मेरा अच्छा वाला एंगल", "देखा आज होमवर्क की छुट्टी"]
KEY = [{"मोबाइल"}, {"रील"}, {"डाँट", "दस", "लाख"}, {"एक", "और", "अच्छा", "एंगल"}, {"होमवर्क", "छुट्टी"}]
VO = []
for i, tp in enumerate(TEMPO):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{HERE}/tgvo/tn-l{i+1}.mp3', '-af', f'atempo={tp}', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout
    VO.append(np.frombuffer(raw, np.float32).copy())
DUR = [len(v) / SR for v in VO]
END = round(STARTS[4] + DUR[4] + 1.3, 2)
NF = int(END * FPS)

def word_times(i):
    v = VO[i]; hop = int(SR * 0.02)
    rms = np.array([np.sqrt(np.mean(v[j:j + hop] ** 2)) for j in range(0, len(v) - hop, hop)])
    voiced = rms > rms.max() * 0.08
    words = TEXT[i].split(); wts = np.array([len(w) + 2 for w in words], float)
    cum = np.cumsum(voiced.astype(float)); tot = cum[-1]
    b = np.concatenate([[0], np.cumsum(wts) / wts.sum()]) * tot
    return [(STARTS[i] + np.searchsorted(cum, b[k] + 0.5) * 0.02, STARTS[i] + max(np.searchsorted(cum, b[k + 1]) * 0.02, np.searchsorted(cum, b[k] + 0.5) * 0.02 + 0.12), w) for k, w in enumerate(words)]
WORDS = [word_times(i) for i in range(5)]
def talk(i, t):
    if not (STARTS[i] <= t <= STARTS[i] + DUR[i]): return 0.0
    j = int((t - STARTS[i]) * SR); v = VO[i][max(0, j - 800): j + 800]
    return float(min(1, np.sqrt(np.mean(v ** 2)) * 9)) if len(v) else 0.0
def word_at(i, w):
    for a, b, x in WORDS[i]:
        if x == w: return a
    return STARTS[i]

ROOM = room()
ROOM_BLUR = np.asarray(Image.fromarray(ROOM.astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), np.float32) * 0.8
def layer(): im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def comp(b, im):
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32); al = a[..., 3:4] / 255; return b * (1 - al) + a[..., :3] * al
def zoom(fr, z, cx, cy):
    if z <= 1.001: return fr
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); w, h = W / z, H / z
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)

def sparkle(d, x, y, r, a=255):
    _p(d, [(x, y - r), (x + r * 0.25, y - r * 0.25), (x + r, y), (x + r * 0.25, y + r * 0.25), (x, y + r), (x - r * 0.25, y + r * 0.25), (x - r, y), (x - r * 0.25, y - r * 0.25)], fill=(255, 230, 90, a))
def heart(d, x, y, r, col=(240, 60, 90, 255)):
    _e(d, x - r * 0.5, y - r * 0.2, r * 0.55, r * 0.55, fill=col); _e(d, x + r * 0.5, y - r * 0.2, r * 0.55, r * 0.55, fill=col)
    _p(d, [(x - r * 1.02, y), (x + r * 1.02, y), (x, y + r * 1.1)], fill=col)

# ---- shot A: caught (0 – 5.9) ----
def shot_caught(t):
    fr = ROOM.copy()
    Ld, dd = layer(); desk(dd, 470, 1010); fr = comp(fr, Ld)
    L, d = layer()
    enter = ease(t / 0.6); mx = -120 + 330 * enter
    snatch = 3.0
    if t < snatch: mpose = 'point' if t > 0.6 else 'stand'
    elif t < snatch + 0.35: mpose = 'grab'
    else: mpose = 'hold'
    madam(d, mx, 1240, mood='angry' if t < 3.6 else 'read', pose=mpose, k=0.95, talk=talk(0, t))
    tmood = 'giggle' if t < 0.9 else ('shock' if t < snatch + 0.5 else 'sad')
    tpose = 'phone' if t < snatch else ('reach' if t < 3.7 else 'sad')
    shake = 3 * math.sin(t * 50) if 0.9 < t < 1.6 else 0
    tingu(d, 470 + shake, 1225, mood=tmood, pose=tpose, k=1.0, talk=talk(1, t))
    if snatch <= t < snatch + 0.35:  # phone flying from Tingu to madam
        u = (t - snatch) / 0.35
        phone(d, 470 + (mx + 190 - 470) * u, 900 - 120 * math.sin(math.pi * u), k=0.75, ang=u * 6, glow=True)
    fr = comp(fr, L)
    z = 1.28 + 0.04 * t / 5.9
    return zoom(fr, z, 330, 920)

# ---- shot B: the phone (5.9 – 11.0) ----
def views(t):
    a = word_at(2, 'दस') - 0.4
    u = ease((t - 6.4) / max(0.5, a - 6.4))
    return int(120000 + (1000000 - 120000) * u), a
def fmt_in(n):
    s = str(n); last3 = s[-3:]; rest = s[:-3]; parts = []
    while len(rest) > 2: parts.insert(0, rest[-2:]); rest = rest[:-2]
    if rest: parts.insert(0, rest)
    return ','.join(parts + [last3])
def shot_phone(t):
    fr = ROOM_BLUR.copy()
    L, d = layer()
    madam(d, 360, 1265, mood='read' if t < word_at(2, 'डाँट') else 'shock', pose='stand', k=2.3, talk=talk(2, t))
    fr = comp(fr, L)
    L, d = layer()
    px, py, pw, ph = 360, 870, 230, 400
    push = 1 + 0.05 * ease((t - 5.9) / 5)
    pw *= push; ph *= push
    _p(d, [(px - pw, py - ph), (px + pw, py - ph), (px + pw, py + ph), (px - pw, py + ph)], fill=(24, 24, 30), outline=OUT, width=int(8 * S))
    _p(d, [(px - pw + 16, py - ph + 30), (px + pw - 16, py - ph + 30), (px + pw - 16, py + ph - 30), (px - pw + 16, py + ph - 30)], fill=(250, 236, 206))
    # reel inside: mini madam scolding (loop)
    bob = math.sin(t * 9) * 0.5 + 0.5
    madam(d, px - 40, py + ph - 40, mood='angry', pose='point', k=0.62 * push, talk=bob)
    # reel UI
    for k_, yy in enumerate([py - 40, py + 70, py + 180]):
        _e(d, px + pw - 60, yy, 30, 30, fill=(0, 0, 0, 90))
    heart(d, px + pw - 60, py - 46, 18)
    n, hit = views(t)
    d.text(((px - pw + 40) * S, (py - ph + 70) * S), 'मैडम की डाँट', font=F(int(40 * S)), fill=(30, 30, 30), stroke_width=int(3 * S), stroke_fill='white')
    # views pill
    big = t >= hit
    pill_w = 300 if big else 250
    _p(d, [(px - pill_w / 2 - 60, py - ph + 120), (px + pill_w / 2 - 60, py - ph + 120), (px + pill_w / 2 - 60, py - ph + 186), (px - pill_w / 2 - 60, py - ph + 186)], fill=(220, 40, 60) if big else (30, 30, 30, 200))
    num, word = ('10', ' लाख व्यूज़') if big else (fmt_in(n), ' व्यूज़')
    pop = 1 + 0.25 * max(0, 1 - (t - hit) / 0.25) if big else 1
    fn = ImageFont.truetype(LAT, int(40 * pop * S)); fw = F(int(38 * pop * S))
    w1 = d.textlength(num, font=fn); w2 = d.textlength(word, font=fw); x0 = (px - 60) * S - (w1 + w2) / 2; yc = (py - ph + 153) * S
    d.text((x0, yc), num, font=fn, fill='white', anchor='lm'); d.text((x0 + w1, yc), word, font=fw, fill='white', anchor='lm')
    # floating hearts after the hit
    if big:
        r = np.random.default_rng(5)
        for k_ in range(14):
            u = ((t - hit) * 0.7 + k_ / 14) % 1
            hx = px + pw - 60 + r.uniform(-60, 30) + 20 * math.sin(u * 8 + k_)
            heart(d, hx, py - 60 - u * 520, 12 + 8 * r.random(), col=(240, 60, 90, int(255 * (1 - u))))
        for k_ in range(8):
            a = k_ / 8 * 6.28 + t; rr = 260 + 30 * math.sin(t * 5 + k_)
            sparkle(d, px + math.cos(a) * rr, py - 200 + math.sin(a) * rr * 0.6, 22 + 10 * math.sin(t * 7 + k_))
    # madam's hands at the phone edges
    for sx in (-1, 1):
        _e(d, px + sx * (pw + 6), py + 120, 34, 44, fill=(204, 142, 102), outline=OUT, width=int(5 * S))
    fr = comp(fr, L)
    if big and t - hit < 0.18: fr = fr * 0.6 + 255 * 0.4   # flash
    shake = 6 * math.sin(t * 70) * max(0, 1 - (t - hit) / 0.4) if big else 0
    return zoom(fr, 1.0 + 0.0001, 360, 640) if shake == 0 else np.roll(fr, int(shake), axis=1)

# ---- shot C: madam melts (11.0 – 15.4) ----
def shot_melt(t):
    fr = ROOM.copy()
    L, d = layer()
    give = word_at(3, 'इस') - 0.2
    if t < word_at(3, 'बनाओ') - 0.3: mp = 'hair'
    elif t < give: mp = 'hold'
    elif t < give + 0.3: mp = 'give'
    else: mp = 'stand'
    madam(d, 250, 1240, mood='blush', pose=mp, k=0.95, talk=talk(3, t), flip=False)
    tp = 'take' if t >= give + 0.3 else 'stand'
    tingu(d, 520, 1225, mood='smug' if t < give else 'smug', pose=tp if tp == 'take' else 'sad', k=1.0)
    for k_ in range(6):
        a = k_ / 6 * 6.28 + t * 1.5
        sparkle(d, 250 + math.cos(a) * 130, 760 + math.sin(a) * 60, 14 + 6 * math.sin(t * 6 + k_))
    fr = comp(fr, L)
    return zoom(fr, 1.42, 360, 930)

# ---- shot D: the shoot (15.4 – end) ----
def shot_shoot(t):
    fr = ROOM.copy()
    L, d = layer()
    wink = t >= STARTS[4] - 0.1
    madam(d, 230, 1240, mood='wink', pose='model', k=0.95, t=t)
    tingu(d, 520, 1225, mood='wink' if wink else 'smug', pose='film' if t < STARTS[4] + 0.2 else 'film', k=1.0, talk=talk(4, t))
    for k_ in range(10):
        a = k_ / 10 * 6.28 + t * 2
        sparkle(d, 230 + math.cos(a) * 170, 700 + math.sin(a) * 90, 12 + 8 * math.sin(t * 8 + k_))
    fr = comp(fr, L)
    fr = zoom(fr, 1.3, 360, 930)
    # REC frame (Tingu's camera) for the first beat
    if t < STARTS[4]:
        im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); dd = ImageDraw.Draw(im)
        for cx, cy, sx, sy in [(40, 140, 1, 1), (680, 140, -1, 1), (40, 1000, 1, -1), (680, 1000, -1, -1)]:
            dd.line([(cx, cy), (cx + 60 * sx, cy)], fill='white', width=8); dd.line([(cx, cy), (cx, cy + 60 * sy)], fill='white', width=8)
        if int(t * 2) % 2 == 0: dd.ellipse([70, 170, 100, 200], fill=(230, 40, 50))
        dd.text((112, 185), 'REC', font=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf', 38), fill='white', anchor='lm')
        fr = np.asarray(im, np.float32)
    return fr

def caption(fr, t):
    cur = None
    for i, ws in enumerate(WORDS):
        if ws[0][0] - 0.05 <= t <= ws[-1][1] + 0.35:
            idx = max([k for k, w in enumerate(ws) if w[0] <= t] or [0]); cur = (i, ws, idx)
    if not cur: return fr
    i, ws, idx = cur; start = (idx // 3) * 3; chunk = ws[start:start + 3]
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    f0 = F(76); widths = [d.textlength(w[2] + ' ', font=f0) for w in chunk]
    x = (W - sum(widths)) / 2; y = 1110
    for (a, b, w), wd in zip(chunk, widths):
        if a > t: x += wd; continue
        pop = 1 + 0.18 * max(0, 1 - (t - a) / 0.12); f = f0 if pop < 1.02 else F(int(76 * pop))
        d.text((x, y - (f.size - 76) / 2), w, font=f, fill=(255, 214, 40) if w in KEY[i] else (255, 255, 255), stroke_width=9, stroke_fill=(20, 14, 10))
        x += wd
    return np.asarray(im, np.float32)

VIG = None
def frame(n):
    t = n / FPS
    if t < 5.9: fr = shot_caught(t)
    elif t < 11.0: fr = shot_phone(t)
    elif t < 15.4: fr = shot_melt(t)
    else: fr = shot_shoot(t)
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W]
        VIG = (1 - 0.22 * (((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2))[..., None]
    fr = caption(fr * VIG, t)
    if t > END - 0.3: fr = fr * max(0, (END - t) / 0.3)
    return np.clip(fr, 0, 255).astype(np.uint8)

def sound():
    n = int(END * SR); out = np.zeros((n, 2), np.float32); rng = np.random.default_rng(2)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def tone(t0, d, f, g, dc=6, ch=(1, 1)):
        i = int(t0 * SR); m = min(int(d * SR), n - i); x = np.arange(m) / SR
        fx = f(x) if callable(f) else f
        s = np.sin(2 * np.pi * fx * x) * g * np.exp(-x * dc)
        out[i:i + m, 0] += s * ch[0]; out[i:i + m, 1] += s * ch[1]
    # bouncy ukulele bed (channel signature), minor & sparse during the phone reveal
    bt = 60 / 120 / 2; prog = [[60, 64, 67], [65, 69, 72], [67, 71, 74], [60, 64, 67]]
    k = 0
    while k * bt < END - 0.5:
        t0 = k * bt
        dark = 6.0 <= t0 < word_at(2, 'दस') - 0.4
        ch = prog[(k // 8) % 4] if not dark else [57, 60, 64]
        if not dark or k % 2 == 0:
            f = hz(ch[[0, 1, 2, 1][k % 4]] + 12); pan = 0.5 + 0.3 * math.sin(k)
            tone(t0, 0.35, f, 0.07, 10, (1 - pan, pan)); tone(t0, 0.35, 2 * f, 0.025, 14, (1 - pan, pan))
        if k % 4 == 0: tone(t0, 0.4, hz(ch[0] - 24), 0.13, 6)
        k += 1
    # counter ticks while views roll, then the 'viral' chime + crowd-ish swell
    hit = views(7)[1]
    for tt in np.arange(6.5, hit, 0.12): tone(tt, 0.05, 2400, 0.05, 60)
    for j, m in enumerate([72, 76, 79, 84]): tone(hit + j * 0.07, 0.8, hz(m), 0.12, 4)
    i = int(hit * SR); m = int(1.2 * SR); nz = np.convolve(rng.standard_normal(m), np.ones(40) / 40, 'same') * np.sin(np.pi * np.arange(m) / m) * 0.35
    out[i:i + m] += nz[:, None]
    # snatch whoosh
    def whoosh(t0, d, g=0.5):
        i = int(t0 * SR); m = int(d * SR); nz = np.convolve(rng.standard_normal(m), np.ones(30) / 30, 'same') * np.sin(np.pi * np.arange(m) / m) ** 2 * g
        out[i:i + m] += nz[:, None]
    whoosh(3.0, 0.4); whoosh(5.75, 0.3, 0.3); whoosh(10.85, 0.3, 0.3); whoosh(15.25, 0.3, 0.3)
    tone(0.95, 0.3, lambda x: 900 - 1500 * x, 0.12, 6)            # 'uh-oh' slide when Tingu is caught
    tone(STARTS[4] - 0.4, 0.08, 1800, 0.12, 30); tone(STARTS[4] - 0.25, 0.08, 1800, 0.12, 30)   # rec beeps
    # wink 'ting' + rimshot ending
    tone(word_at(4, 'छुट्टी'), 0.6, hz(88), 0.12, 5)
    te = STARTS[4] + DUR[4] + 0.2
    tone(te, .12, 180, .3, 30); tone(te + .12, .12, 200, .26, 30)
    i = int((te + .26) * SR); m = min(int(.5 * SR), n - i); out[i:i + m] += (rng.standard_normal(m) * .14 * np.exp(-np.arange(m) / SR * 6))[:, None]
    vo = np.zeros(n, np.float32)
    for i, v in enumerate(VO):
        a = int(STARTS[i] * SR); m = min(len(v), n - a); vo[a:a + m] += v[:m]
    env = np.convolve((np.abs(vo) > 0.02).astype(np.float32), np.ones(4800) / 4800, 'same')
    out *= (1 - 0.5 * np.clip(env * 3, 0, 1))[:, None]
    out += vo[:, None]
    fo = int(0.3 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out *= min(1.0, 0.71 / np.abs(out).max())
    return out

if __name__ == '__main__':
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(frame(int(float(ts) * FPS))).save(f'{HERE}/g_{ts}.png')
        print('END', END); sys.exit()
    a = sound()
    with wave.open(f'{HERE}/tgmix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{HERE}/tgmix.wav',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUTF], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(2) as p:
        for k, fr in enumerate(p.imap(frame, range(NF), chunksize=4)): ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait(); print('done', OUTF, END)
