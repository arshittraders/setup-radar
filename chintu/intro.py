"""Chintu Ki Duniya - 15 s character intro (no lip-sync, free voices, code-made funny music).
python3 chintu/intro.py IMGDIR VOICEDIR OUT.mp4   (IMGDIR: sheet.png s5.png s3.png ; VOICEDIR: t0.mp3 c1..c6.mp3)"""
import sys, os, subprocess, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
IMG, VD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, FPS, SR = 1920, 1080, 30, 44100
FONT = os.path.join(ROOT, 'snake', 'fonts', 'Poppins-Bold.ttf')
def font(s): return ImageFont.truetype(FONT, s)
def dec(f):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()

sheet = Image.open(f'{IMG}/sheet.png').convert('RGB'); s5 = Image.open(f'{IMG}/s5.png').convert('RGB'); s3 = Image.open(f'{IMG}/s3.png').convert('RGB')
BG = (242, 243, 237)
# hide the sheet's own name labels and pad the sheet so every character can be centred
_d = ImageDraw.Draw(sheet); _d.rectangle([0, 668, sheet.width, sheet.height], fill=BG)
PAD = 500; _p = Image.new('RGB', (sheet.width + 2 * PAD, sheet.height + 2 * PAD), BG); _p.paste(sheet, (PAD, PAD)); sheet = _p
CH0 = None
# characters on the sheet: (name, tagline, x0, x1, top, colour)
CH = [('CHINTU', '8 saal - khurafati dimaag', 75, 232, 244, (60, 170, 70)),
      ('CHUTKI', '6 saal - sabki pol kholti hai', 250, 380, 317, (240, 190, 20)),
      ('PAPA', 'Ramesh - office se thake hue', 458, 653, 91, (70, 140, 220)),
      ('MUMMY', 'Sunita - ghar ki boss', 688, 876, 120, (230, 70, 140)),
      ('DADA JI', 'hamare zamane mein...', 902, 1108, 131, (150, 110, 80)),
      ('TOMMY', 'bolta nahi, sab samajhta hai', 1109, 1286, 436, (200, 120, 50))]
FEET = 662 + PAD
CH = [(n, tg, x0 + PAD, x1 + PAD, top + PAD, col) for (n, tg, x0, x1, top, col) in CH]
voices = [dec(f'{VD}/t0.mp3')] + [dec(f'{VD}/c{i}.mp3') for i in range(1, 7)]
# timeline
T_INTRO = max(2.0, len(voices[0]) / SR + 0.45)
segs = []; t = T_INTRO
for i in range(6):
    d = max(1.35, len(voices[i + 1]) / SR + 0.3); segs.append((t, t + d)); t += d
T_END = t; DUR = T_END + 2.0; N = int(DUR * FPS)

# ---------- audio ----------
mix = np.zeros(int(DUR * SR) + SR, np.float32)
def put(a, t0, g=1.0):
    i = int(t0 * SR); mix[i:i + len(a)] += g * a[:max(0, len(mix) - i)]
env_v = np.zeros_like(mix)   # voice envelope -> "talking" bounce
put(voices[0], 0.35, 1.0); env_v[int(0.35 * SR):int(0.35 * SR) + len(voices[0])] += np.abs(voices[0])
for i, (a, b) in enumerate(segs):
    v = voices[i + 1]; put(v, a + 0.15, 1.0); s = int((a + 0.15) * SR); env_v[s:s + len(v)] += np.abs(v[:len(env_v) - s])
sfx = lambda n: dec(os.path.join(ROOT, 'sfx', n))
put(sfx('whoosh/' + sorted(os.listdir(os.path.join(ROOT, 'sfx', 'whoosh')))[0]), T_INTRO - 0.25, 0.5)
for i, (a, b) in enumerate(segs):
    put(sfx('pop/pop_0%d.mp3' % (i % 4 + 1)), a + 0.02, 0.45)
put(sfx('boing/boing_02.mp3'), T_END + 0.1, 0.6)
# bouncy funny music: major-key plucks (oom-pah bass + staccato melody), 132 bpm, copyright-free (code-made)
bpm = 132; beat = 60 / bpm; R = random.Random(7)
def tone(f, d, k=10, h=(1, .5, .25)):
    tt = np.arange(int(d * SR)) / SR; e = np.exp(-tt * k) * np.minimum(1, tt * 200)
    return sum(a * np.sin(2 * np.pi * f * (j + 1) * tt) for j, a in enumerate(h)) * e
C = 261.63; sc = [0, 2, 4, 5, 7, 9, 11, 12]
prog = [(0, 4, 7), (5, 9, 12), (7, 11, 14), (0, 4, 7)]   # I IV V I
mel = [4, 7, 9, 7, 4, 2, 0, 2, 4, 4, 7, 9, 12, 9, 7, 4]
nb = int(DUR / beat) + 1
for b in range(nb):
    t0 = b * beat; ch = prog[(b // 4) % 4]
    put(tone(C / 2 * 2 ** ((ch[0] if b % 2 == 0 else ch[2] - 12) / 12), beat * 0.45, 9, (1, .3)), t0, 0.16)          # oom-pah bass
    if b % 2 == 1: [put(tone(C * 2 ** (n / 12), 0.12, 25), t0, 0.05) for n in ch]                                      # chord stab
    put(tone(C * 2 * 2 ** (mel[b % 16] / 12), beat * 0.4, 14, (1, .6, .2, .1)), t0, 0.07)                               # melody
    if b % 4 == 3: put(tone(C * 2 * 2 ** ((mel[(b + 1) % 16] + 12) / 12), beat * 0.25, 18), t0 + beat / 2, 0.05)        # grace note
    kk = np.arange(int(0.08 * SR)) / SR; put(np.sin(2 * np.pi * (110 - 400 * kk) * kk) * np.exp(-kk * 40), t0, 0.12)   # soft kick
mix = mix[:int(DUR * SR)]; mix = np.clip(mix / max(1e-6, np.abs(mix).max()) * 0.9, -1, 1)
mix.astype(np.float32).tofile('/tmp/chintu_a.raw')
ev = env_v[:int(DUR * SR)]; win = SR // FPS
amp = np.array([ev[i * win:(i + 1) * win].mean() if i * win < len(ev) else 0 for i in range(N)]); amp = amp / max(1e-6, amp.max())

# ---------- video ----------
ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, x)))
def back(x):  # overshoot pop 0..1
    x = max(0, min(1, x)); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def cam_box(i):   # crop on sheet for character i
    n, tg, x0, x1, top, col = CH[i]; cx = (x0 + x1) / 2; h = max((FEET - top) * 1.3, 420); w = h * 16 / 9
    cy = (top + FEET) / 2 + h * 0.08; return (cx, cy, w)
def crop(img, cx, cy, w):
    h = w * 9 / 16; x0 = cx - w / 2; y0 = cy - h / 2
    x0 = max(0, min(img.width - w, x0)); y0 = max(0, min(img.height - h, y0))
    return img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS), (x0, y0, w / W)
def tag(d, x, y, txt, sub, col, s):
    if s < 0.05: return
    f = font(int(96 * s)); f2 = font(int(44 * s)); tw = d.textlength(txt, font=f)
    d.rounded_rectangle([x - 30 * s, y - 14 * s, x + tw + 30 * s, y + 118 * s], radius=int(26 * s), fill=col, outline=(0, 0, 0), width=max(1, int(6 * s)))
    d.text((x, y), txt, font=f, fill=(255, 255, 255), stroke_width=int(5 * s), stroke_fill=(0, 0, 0))
    if s > 0.6: d.text((x, y + 134 * s), sub, font=f2, fill=(30, 30, 30), stroke_width=int(4 * s), stroke_fill=(255, 255, 255))
def title(d, y, txt, sz, fill, s=1.0):
    if s < 0.05: return
    f = font(int(sz * s)); tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, y), txt, font=f, fill=fill, stroke_width=int(12 * s), stroke_fill=(0, 0, 0))

os.makedirs('/tmp/chintu_f', exist_ok=True)
for fi in range(N):
    t = fi / FPS; a = amp[fi]
    if t < T_INTRO:   # title over the family pizza scene, slow push-in
        z = 1 + 0.08 * t / T_INTRO; w = s5.width / z; img, _ = crop(s5, s5.width / 2, s5.height / 2, w)
        img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), 0.25); d = ImageDraw.Draw(img)
        k = back((t - 0.2) / 0.5); title(d, 330, 'CHINTU KI DUNIYA', 170, (255, 215, 40), max(0.01, k))
        if t > 0.9: title(d, 560, 'Milo poori family se!', 72, (255, 255, 255), back((t - 0.9) / 0.4))
    elif t < T_END:
        i = max(j for j in range(6) if segs[j][0] <= t); a0, b0 = segs[i]; p = (t - a0)
        cx, cy, w = cam_box(i)
        if i > 0 and p < 0.35:   # glide from previous character
            px, py, pw = cam_box(i - 1); e = ease(p / 0.35); cx, cy, w = px + (cx - px) * e, py + (cy - py) * e, pw + (w - pw) * e
        elif i == 0 and p < 0.35:
            e = ease(p / 0.35); W0 = 1344; cx, cy, w = sheet.width / 2 + (cx - sheet.width / 2) * e, sheet.height / 2 + (cy - sheet.height / 2) * e, W0 + (w - W0) * e
        # talking bounce: squash/stretch the speaking character from the feet, driven by the voice loudness
        sh = sheet.copy(); n, tg, x0, x1, top, col = CH[i]
        if p > 0.15:
            k = 1 + 0.045 * a + 0.012 * math.sin(t * 14); box = (x0 - 4, top - 6, x1 + 4, FEET + 4)
            part = sheet.crop(box); nw, nh = int(part.width * (2 - k) ** 0.5), int(part.height * k)
            sh.paste(Image.new('RGB', (box[2] - box[0], box[3] - box[1]), BG), box[:2])
            part = part.resize((nw, nh)); sh.paste(part, (int((x0 + x1) / 2 - nw / 2), FEET + 4 - nh))
        img, (ox, oy, sc) = crop(sh, cx, cy, w); d = ImageDraw.Draw(img)
        s = back((p - 0.2) / 0.35)
        if s > 0.01: tag(d, 90, 80, n, tg, col, s)
        # speech-bubble style subtitle at the bottom
        line = ['Main hoon Chintu! Tension mat lo!', 'Main Chutki! Sabki pol kholti hoon!', 'Aaj teri khair nahi, Chintu!', 'Mera belan kahan hai?!', 'Are, hamare zamane mein...', 'Bhau bhau!'][i]
        if p > 0.15:
            f = font(64); lw = d.textlength(line, font=f); y = H - 170
            d.rounded_rectangle([(W - lw) / 2 - 40, y - 20, (W + lw) / 2 + 40, y + 96], radius=40, fill=(255, 255, 255), outline=(0, 0, 0), width=6)
            d.text(((W - lw) / 2, y), line, font=f, fill=(20, 20, 20))
    else:             # end card on the chase scene
        p = t - T_END; z = 1.05 - 0.05 * min(1, p / 2.0); img, _ = crop(s3, s3.width / 2, s3.height / 2, s3.width / z)
        img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), 0.3); d = ImageDraw.Draw(img)
        title(d, 300, 'EPISODE 1', 110, (255, 255, 255), back(p / 0.4))
        title(d, 450, 'Mummy Ka Belan Gayab!', 120, (255, 215, 40), back((p - 0.25) / 0.45))
        if p > 0.7: title(d, 680, 'Jaldi aa raha hai...', 70, (120, 255, 150), back((p - 0.7) / 0.4))
    img.save(f'/tmp/chintu_f/f{fi:05d}.jpg', quality=90)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', '/tmp/chintu_f/f%05d.jpg', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/chintu_a.raw',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], check=True)
print('done', round(DUR, 1), 's')
