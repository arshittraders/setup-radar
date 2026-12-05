# "Choose your style" promo: Bunty VO, 10 native style clips, intro montage, outro grid + CTA.
import os, sys, math, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
PC = os.path.join(HERE, '..', 'pc'); CL = os.path.join(HERE, '..', 'clay')
W, H, FPS, SR = 720, 1280, 24, 48000
FD = '/home/claude/setup-radar/toon/fonts/'
FH = lambda n: ImageFont.truetype(FD + 'baloo-2-devanagari-800-normal.woff2', n)
FL = lambda n: ImageFont.truetype(FD + 'baloo-2-latin-800-normal.woff2', n)

# style, clip file, story offset into clip (s), Hindi name, English, best-for chips
S = [
    ('paper', f'{PC}/paper-cut.mp4', 0.45, 'पेपर कट', 'PAPER CUT', ['पंचतंत्र', 'मोरल स्टोरी', 'किड्स']),
    ('clay', f'{CL}/clay.mp4', 3.0, 'क्ले एनिमेशन', 'CLAYMATION', ['कॉमेडी', 'फ़ैमिली', 'किड्स']),
    ('watercolor', f'{PC}/clip_watercolor.mp4', 0.0, 'वॉटरकलर', 'WATERCOLOR', ['भक्ति', 'मोटिवेशन', 'इमोशनल']),
    ('puppet', f'{PC}/clip_puppet.mp4', 2.2, 'कठपुतली छाया', 'SHADOW PUPPET', ['इतिहास', 'पौराणिक', 'राजा रानी']),
    ('pixel', f'{PC}/clip_pixel.mp4', 3.6, 'पिक्सल गेम', 'PIXEL GAME', ['गेमिंग', 'टेक', 'रेट्रो']),
    ('lowpoly', f'{PC}/clip_lowpoly.mp4', 0.6, 'लो पॉली थ्रीडी', 'LOW-POLY 3D', ['साइंस', 'स्पेस', 'फ़ैक्ट्स']),
    ('comic', f'{PC}/clip_comic.mp4', 3.4, 'कॉमिक बुक', 'COMIC BOOK', ['एक्शन', 'कॉमेडी', 'व्हाट इफ़']),
    ('whiteboard', f'{PC}/clip_whiteboard.mp4', 0.0, 'व्हाइटबोर्ड स्केच', 'WHITEBOARD', ['पढ़ाई', 'बिज़नेस', 'फ़ाइनेंस']),
    ('madhubani', f'{PC}/clip_madhubani.mp4', 2.6, 'मधुबनी कला', 'MADHUBANI ART', ['त्योहार', 'संस्कृति', 'लोक कथा']),
    ('flat', f'{PC}/clip_flat.mp4', 2.8, 'फ़्लैट एनिमेशन', 'MODERN FLAT', ['टॉप टेन', 'फ़ैक्ट्स', 'न्यूज़']),
]
# VO segments (speech start of each style paragraph) — measured with silencedetect on the Bunty take
SEG = [18.12, 27.44, 35.72, 43.89, 52.12, 58.62, 66.12, 72.46, 79.15, 87.17, 94.79]
CUT = [s - 0.22 for s in SEG]                   # picture cuts land just before each paragraph
VO_END = 109.56
END = VO_END + 2.4
NF = int(END * FPS)

_CL = {}
def clip(i):
    if i not in _CL:
        _CL.clear()
        f = S[i][1]
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'fps={FPS},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                             capture_output=True, stdin=subprocess.DEVNULL).stdout
        _CL[i] = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return _CL[i]
def cframe(i, local_t):
    c = clip(i); k = int((S[i][2] + local_t) * FPS)
    if k >= len(c):  # hold-loop gently on the ride if a paragraph runs long
        k = len(c) - 1 - int((k - len(c)) % (FPS * 3))
    return c[max(0, k)].astype(np.float32)
THUMB = {}
def thumbs(i):
    if i not in THUMB:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', S[i][1], '-vf', f'fps=12,scale=176:313', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                             capture_output=True, stdin=subprocess.DEVNULL).stdout
        THUMB[i] = np.frombuffer(raw, np.uint8).reshape(-1, 313, 176, 3)
    return THUMB[i]
def thumb(i, t):
    c = thumbs(i); k = int(((S[i][2] + 2.0 + t) * 12)) % len(c); return cv2.resize(c[k], (352, 626))

def rgba_over(fr, im):
    a = np.asarray(im, np.float32); al = a[..., 3:4] / 255; return fr * (1 - al) + a[..., :3] * al

def chips(i, lt):
    _, _, _, hi, en, best = S[i]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    e = 1 - (1 - min(1, lt / 0.35)) ** 3
    # top: number + name
    x0 = -520 + 560 * e
    fh = FH(70); wh = d.textlength(hi, font=fh)
    d.rounded_rectangle([x0, 70, x0 + wh + 170, 200], 34, fill=(16, 12, 26, 230))
    d.ellipse([x0 + 22, 92, x0 + 108, 178], fill=(255, 200, 40))
    d.text((x0 + 65, 135), f'{i + 1:02d}', font=FL(46), fill=(20, 14, 10), anchor='mm')
    d.text((x0 + 128, 100), hi, font=fh, fill='white')
    d.text((x0 + 132, 172), en, font=FL(26), fill=(255, 205, 90))
    # trending tag
    if lt > 0.3:
        u = min(1, (lt - 0.3) / 0.2); s = 0.6 + 0.4 * u + 0.08 * math.sin(min(1, u) * math.pi)
        tw = 200 * s; tx = W - 40 - tw; ty = 216
        d.rounded_rectangle([tx, ty, tx + tw, ty + 52 * s], 26 * s, fill=(232, 40, 60, int(255 * u)))
        d.text((tx + tw / 2, ty + 26 * s), 'TRENDING', font=FL(int(28 * s)), fill=(255, 255, 255, int(255 * u)), anchor='mm')
    # bottom: best for
    if lt > 0.6:
        u = min(1, (lt - 0.6) / 0.3)
        y = 1100 + 40 * (1 - u)
        d.rounded_rectangle([40, y - 64, 300, y - 16], 24, fill=(255, 200, 40, int(240 * u)))
        d.text((170, y - 40), 'किसके लिए बेस्ट', font=FH(30), fill=(20, 14, 10, int(255 * u)), anchor='mm')
        x = 40
        for c_ in best:
            f = FH(40); w_ = d.textlength(c_, font=f) + 44
            d.rounded_rectangle([x, y, x + w_, y + 66], 33, fill=(16, 12, 26, int(225 * u)))
            d.text((x + w_ / 2, y + 33), c_, font=f, fill=(255, 255, 255, int(255 * u)), anchor='mm')
            x += w_ + 14
    return im

def kinetic(lines, t, y=560, bg=0.55):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, y - 170, W, y + 60 + 110 * (len(lines) - 1)], fill=(10, 8, 18, int(255 * bg)))
    for j, (txt, f, c) in enumerate(lines):
        u = min(1, max(0, (t - j * 0.25) / 0.25))
        if u <= 0: continue
        dy = 30 * (1 - u)
        d.text((W / 2, y - 60 + j * 110 + dy), txt, font=f, fill=c + (int(255 * u),), anchor='mm', stroke_width=6, stroke_fill=(10, 8, 18, int(255 * u)))
    return im

def grid(t, cols=2, rows=5, active=None):
    fr = np.zeros((H, W, 3), np.float32) + np.array([16, 12, 28])
    tw, th = W // cols, H // rows
    for k in range(cols * rows):
        i = k % 10
        tb = cv2.resize(thumb(i, t), (tw - 8, int((tw - 8) * 16 / 9)))
        y0 = (th - tb.shape[0]) // 2 if tb.shape[0] < th else 0
        crop = tb[(tb.shape[0] - (th - 8)) // 2:(tb.shape[0] - (th - 8)) // 2 + th - 8] if tb.shape[0] > th - 8 else tb
        x, y = (k % cols) * tw + 4, (k // cols) * th + 4
        fr[y:y + crop.shape[0], x:x + crop.shape[1]] = crop
    im = Image.fromarray(fr.astype(np.uint8)).convert('RGBA'); d = ImageDraw.Draw(im)
    for k in range(cols * rows):
        i = k % 10; x, y = (k % cols) * tw + 4, (k // cols) * th + 4
        d.rounded_rectangle([x + 8, y + th - 60, x + 8 + d.textlength(S[i][3], font=FH(30)) + 70, y + th - 18], 20, fill=(16, 12, 26, 220))
        d.text((x + 22, y + th - 39), f'{i + 1}', font=FL(26), fill=(255, 200, 40), anchor='lm')
        d.text((x + 60, y + th - 39), S[i][3], font=FH(30), fill='white', anchor='lm')
    return np.asarray(im.convert('RGB'), np.float32)

def frame(n):
    t = n / FPS
    if t < CUT[0]:   # ---------------- intro ----------------
        if t < 7.4:
            i = int(t / 0.74) % 10
            fr = cv2.resize(thumb(i, t), (W, H)).astype(np.float32) * 0.45
            fr = cv2.GaussianBlur(fr, (0, 0), 6)
            L = [('अपना चैनल', FH(96), (255, 255, 255)), ('शुरू करना है', FH(96), (255, 200, 40))] if t < 3.6 else \
                [('चेहरा नहीं दिखाना', FH(80), (255, 255, 255)), ('टाइम भी नहीं', FH(80), (255, 200, 40))]
            fr = rgba_over(fr, kinetic(L, t if t < 3.6 else t - 3.6))
        elif t < 13.6:
            fr = grid(t) * 0.55
            fr = rgba_over(fr, kinetic([('KIWTECH STUDIO', FL(84), (255, 200, 40)), ('रोज़ नई एनिमेटेड वीडियो', FH(58), (255, 255, 255)), ('स्टाइल आप चुनो', FH(70), (255, 255, 255))], t - 7.4, y=600, bg=0.7))
        else:
            k = int((t - 13.6) / 0.42); i = k % 10
            fr = cframe(i, 4.0 + (t - 13.6) % 0.42)
            fr = rgba_over(fr * 0.6, kinetic([('एक ही कहानी', FH(92), (255, 255, 255)), ('दस अलग अंदाज़', FH(92), (255, 200, 40))], t - 13.6, y=600, bg=0.5))
        return fr
    if t < CUT[10]:  # ---------------- styles ----------------
        i = max(k for k in range(10) if CUT[k] <= t); lt = t - CUT[i]
        fr = cframe(i, lt)
        if lt < 0.12: fr = fr * (lt / 0.12) * 0.6 + 255 * (1 - lt / 0.12) * 0.4 + fr * 0.4 * (1 - lt / 0.12)  # flash-in
        return rgba_over(fr, chips(i, lt))
    # ---------------- outro ----------------
    lt = t - CUT[10]
    fr = grid(t) * (0.9 if lt < 6 else 0.5)
    if lt >= 6:
        L = [('सौ प्रतिशत कॉपीराइट फ़्री', FH(58), (120, 240, 140)), ('अपना स्टाइल चुनो', FH(84), (255, 255, 255)), ('KIWTECH STUDIO', FL(80), (255, 200, 40)), ('studio.kiwtech.in', FL(44), (220, 220, 240))]
        fr = rgba_over(fr, kinetic(L, lt - 6, y=520, bg=0.75))
    else:
        fr = rgba_over(fr, kinetic([('कॉमेडी   हिस्ट्री   फ़ैक्ट्स', FH(56), (255, 255, 255))], lt, y=1180, bg=0.0))
    if t > END - 0.5: fr = fr * max(0, (END - t) / 0.5)
    return fr

# ---------------- audio: VO + ducked music + whooshes on cuts ----------------
def dec(p):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.float32).copy()
def sound():
    n = int(END * SR); L = np.zeros(n, np.float32); R = np.zeros(n, np.float32); rng = np.random.default_rng(3)
    def add(t0, s, g, pan=0.5):
        i = int(t0 * SR)
        if i < 0: s = s[-i:]; i = 0
        m = min(len(s), n - i); L[i:i + m] += s[:m] * g * (1 - pan) * 1.4; R[i:i + m] += s[:m] * g * pan * 1.4
    def sfx(rel, ta, g, pan=0.5):
        s = dec('/home/claude/setup-radar/' + rel); e = np.convolve(np.abs(s), np.ones(480) / 480, 'same'); pk = int(np.argmax(e))
        add(ta - pk / SR, s / (np.abs(s).max() + 1e-9), g, pan)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    bpm = 112; beat = 60 / bpm
    def kick():
        m = int(0.3 * SR); x = np.arange(m) / SR; f = 45 + 80 * np.exp(-x * 30); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 10)
    def hat():
        m = int(0.05 * SR); z = rng.standard_normal(m); z = z - np.convolve(z, np.ones(3) / 3, 'same'); return z * np.exp(-np.arange(m) / SR * 80)
    def pl(f, d=0.4):
        m = int(d * SR); x = np.arange(m) / SR; return sum(np.sin(2 * np.pi * f * h * x) / h for h in (1, 2, 3)) * np.exp(-x * 7) * np.minimum(1, x / 0.003)
    prog = [[62, 66, 69], [59, 62, 66], [55, 59, 62], [57, 61, 64]]
    b = 0
    while b * beat < END - 1:
        t0 = b * beat; ch = prog[(b // 4) % 4]
        add(t0, kick(), 0.30); add(t0 + beat / 2, hat(), 0.05, 0.7)
        if b % 2 == 1: add(t0, hat(), 0.04, 0.3)
        add(t0, pl(hz([ch[0], ch[1], ch[2], ch[1] + 12][b % 4] + 12)), 0.05, 0.4)
        if b % 4 == 0: add(t0, pl(hz(ch[0] - 12), 1.6), 0.08)
        b += 1
    music = np.stack([L, R], 1).copy(); L[:] = 0; R[:] = 0
    wh = ['whoosh_02', 'whoosh_03', 'whoosh_06', 'whoosh_07', 'whoosh_09', 'whoosh_10', 'whoosh_08']
    for k, c in enumerate(CUT): sfx(f'sfx/whoosh/{wh[k % len(wh)]}.mp3', c, 0.22, 0.35 + 0.3 * (k % 2))
    for k in range(10): sfx('sfx/pop/pop_04.mp3', CUT[k] + 0.35, 0.12)
    sfx('sfx/riser/riser_04.mp3', 13.5, 0.15); sfx('sfx/impact/impact_01.mp3', CUT[0], 0.22); sfx('sfx/impact/impact_01.mp3', CUT[10] + 6.0, 0.2)
    sfx('sfx/magic/magic_01.mp3', 7.5, 0.12)
    fx = np.stack([L, R], 1)
    vo = dec(f'{HERE}/vo.mp3')[:n]; vv = np.zeros(n, np.float32); vv[:len(vo)] = vo
    env = np.convolve((np.abs(vv) > 0.02).astype(np.float32), np.ones(9600) / 9600, 'same')
    music *= (1 - 0.6 * np.clip(env * 2.5, 0, 1))[:, None]
    out = music + fx + vv[:, None] * 1.0
    fo = int(0.8 * SR); out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    out *= 0.71 / np.abs(out).max()
    return out

if __name__ == '__main__':
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(np.clip(frame(int(float(ts) * FPS)), 0, 255).astype(np.uint8)).save(f'{HERE}/q_{ts}.png')
        sys.exit()
    a = sound()
    with wave.open(f'{HERE}/promomix.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
    outf = sys.argv[1] if len(sys.argv) > 1 else 'kiwtech-choose-your-style.mp4'
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{HERE}/promomix.wav',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5', '-ar', '48000',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', outf], stdin=subprocess.PIPE)
    for k in range(NF):
        ff.stdin.write(np.clip(frame(k), 0, 255).astype(np.uint8).tobytes())
        if k % 240 == 0: print('frame', k, flush=True)
    ff.stdin.close(); ff.wait(); print('done', outf, END)
