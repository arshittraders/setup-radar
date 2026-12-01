"""Local news bulletin video (9:16): python3 news/render.py script.json VOICEDIR OUT.mp4 "CHANNEL NAME" "REGION LINE"
Cards are code-drawn (no third-party photos). Voice clips from news/tts.py. Music bed is code-made."""
import sys, os, json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
S = json.load(open(sys.argv[1])); VD, OUT = sys.argv[2], sys.argv[3]; LOGO = os.environ.get('LOGO', ''); BRAND = sys.argv[4] if len(sys.argv) > 4 else 'LOCAL NEWS'; REGION = sys.argv[5] if len(sys.argv) > 5 else ''
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS, SR = 1080, 1920, 30, 44100
FB = os.path.join(HERE, 'fonts', 'Poppins-Bold.ttf'); FM = os.path.join(HERE, 'fonts', 'Poppins-Medium.ttf')
def F(s, b=True): return ImageFont.truetype(FB if b else FM, s, layout_engine=ImageFont.Layout.RAQM)
def dec(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
back = lambda x: (lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2)(max(0, min(1, x)))
RED, GOLD, NAVY, GREY = (214, 28, 44), (255, 196, 0), (12, 22, 48), (85, 88, 110)
TAGC = [(214, 28, 44), (0, 122, 204), (0, 150, 90), (230, 120, 0), (120, 60, 200), (0, 140, 150)]
segs = [('intro', None)] + [(f'i{k}', it) for k, it in enumerate(S['items'])] + [('outro', None)]
T = []; t = 0.4; aud = []
for n, it in segs:
    a = dec(f'{VD}/{n}.mp3'); d = len(a) / SR; T.append((t, t + d + 0.55, n, it)); aud.append((t, a)); t += d + 0.55
DUR = t + 0.8; N = int(DUR * FPS)
def wrap(d, txt, f, maxw):
    out, ln = [], ''
    for w in txt.split():
        if d.textlength((ln + ' ' + w).strip(), font=f) > maxw and ln: out.append(ln); ln = w
        else: ln = (ln + ' ' + w).strip()
    return out + [ln] if ln else out
BG = Image.new('RGB', (W, H), NAVY); bd = ImageDraw.Draw(BG)
for i in range(0, H, 4): bd.line([(0, i), (W, i)], fill=(12 + int(8 * math.sin(i / 120)), 22 + int(6 * math.sin(i / 200)), 50))
LG = None
if LOGO and os.path.exists(LOGO):
    LG = Image.open(LOGO).convert('RGB'); LG = LG.resize((int(LG.width * 215 / LG.height), 215))
CY0 = 360 if LG is not None else 330
tick = '   •   '.join([f"{it['city']}: {it['headline']}" for it in S['items']]) + '   •   '
os.makedirs('/tmp/news_f', exist_ok=True)
for fi in range(N):
    t = fi / FPS; im = BG.copy(); d = ImageDraw.Draw(im)
    for k in range(7):
        x = (k * 210 + t * 35) % (W + 500) - 250; d.polygon([(x, 0), (x + 70, 0), (x - 320, H), (x - 390, H)], fill=(18, 30, 64))
    if LG is not None:
        d.rectangle([0, 0, W, 250], fill=(255, 255, 255)); im.paste(LG, ((W - LG.width) // 2, 18)); d.rectangle([0, 250, W, 310], fill=(6, 12, 30))
        sub = (S.get('date_hi', '') + '  •  आज की बड़ी खबरें').strip(' •'); sw = d.textlength(sub, font=F(36, False)); d.text(((W - sw) / 2, 256), sub, font=F(36, False), fill=(255, 255, 255))
    else:
        d.rectangle([0, 0, W, 170], fill=(6, 12, 30)); bw = d.textlength(BRAND, font=F(58)); d.text(((W - bw) / 2, 22), BRAND, font=F(58), fill=GOLD)
        sub = (S.get('date_hi', '') + '  •  आज की बड़ी खबरें').strip(' •'); sw = d.textlength(sub, font=F(36, False)); d.text(((W - sw) / 2, 100), sub, font=F(36, False), fill=(220, 225, 240))
    # ticker
    d.rectangle([0, 1650, W, 1740], fill=RED); tf = F(40, False); tw = max(1, d.textlength(tick, font=tf)); tim = Image.new('RGB', (W - 250, 90), RED); td = ImageDraw.Draw(tim)
    x0 = -((t * 150) % tw); td.text((x0, 18), tick + tick, font=tf, fill=(255, 255, 255)); im.paste(tim, (250, 1650)); d.rectangle([0, 1650, 250, 1740], fill=(255, 255, 255)); d.text((22, 1666), 'BREAKING', font=F(42), fill=RED)
    cur = [s for s in T if s[0] <= t < s[1]]; a0, a1, n, it = cur[0] if cur else (T[-1] if t >= T[-1][0] else T[0])
    p = t - a0; sc = back(p / 0.4)
    card = Image.new('RGBA', (960, 1200), (0, 0, 0, 0)); cd = ImageDraw.Draw(card); cd.rounded_rectangle([0, 0, 959, 1199], radius=44, fill=(255, 255, 255, 248))
    def cc(y, txt, f, fill):
        w = cd.textlength(txt, font=f); cd.text(((960 - w) / 2, y), txt, font=f, fill=fill)
    if n == 'intro':
        cd.rounded_rectangle([0, 0, 959, 210], radius=44, fill=RED + (255,)); cd.rectangle([0, 150, 959, 210], fill=RED + (255,)); cc(60, 'आज की बड़ी खबरें', F(80), (255, 255, 255))
        y = 300
        for ln in wrap(cd, S['intro'], F(66), 820): cc(y, ln, F(66), NAVY); y += 90
        y += 40
        for ln in wrap(cd, REGION, F(44, False), 840): cc(y, ln, F(44, False), GREY); y += 62
        cc(1060, f"{len(S['items'])} खबरें  •  60 सेकंड", F(48), RED)
    elif n == 'outro':
        y = 220
        for ln in wrap(cd, S['outro'], F(70), 840): cc(y, ln, F(70), NAVY); y += 96
        cc(800, 'रोज़ सुबह 8 बजे', F(64), RED); cc(900, 'फॉलो करें • कमेंट में अपना शहर लिखें', F(44, False), GREY)
    else:
        k = int(n[1:]); col = TAGC[k % len(TAGC)]
        cd.rounded_rectangle([0, 0, 959, 190], radius=44, fill=NAVY + (255,)); cd.rectangle([0, 140, 959, 190], fill=NAVY + (255,)); cc(48, '📍 ' + it['city'] if False else it['city'], F(84), (255, 255, 255))
        tg = it.get('tag', ''); tw2 = cd.textlength(tg, font=F(44)); cd.rounded_rectangle([(960 - tw2) / 2 - 30, 230, (960 + tw2) / 2 + 30, 310], radius=40, fill=col + (255,)); cd.text(((960 - tw2) / 2, 238), tg, font=F(44), fill=(255, 255, 255))
        y = 370
        for ln in wrap(cd, it['headline'], F(74), 840): cc(y, ln, F(74), NAVY); y += 98
        y += 30; cd.line([(120, y), (840, y)], fill=(225, 228, 238), width=4); y += 40
        for ln in wrap(cd, it['text'], F(48, False), 840): cc(y, ln, F(48, False), (40, 44, 70)); y += 68
        if it.get('src'): cc(1120, 'स्रोत: ' + it['src'], F(30, False), (140, 140, 160))
        d.text((60, CY0 + 1215), f"{k + 1} / {len(S['items'])}", font=F(44), fill=(255, 255, 255))
    cs = card.resize((max(1, int(960 * sc)), max(1, int(1200 * sc)))); im.paste(cs, (int((W - cs.width) / 2), int(CY0 + (1200 - cs.height) / 2)), cs)
    im.save(f'/tmp/news_f/f{fi:05d}.jpg', quality=88)
mix = np.zeros(int(DUR * SR) + SR, np.float32)
for t0, a in aud: i = int(t0 * SR); mix[i:i + len(a)] += a
tt = np.arange(len(mix)) / SR; mix += 0.02 * (np.sin(2 * np.pi * 110 * tt) + 0.6 * np.sin(2 * np.pi * 164.8 * tt) + 0.4 * np.sin(2 * np.pi * 220 * tt)) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 4))
for k in range(int(DUR / 0.5)):
    i = int(k * 0.5 * SR); n_ = int(0.12 * SR); x = np.arange(n_) / SR; mix[i:i + n_] += (0.05 * np.sin(2 * np.pi * (80 - 200 * x) * x) * np.exp(-x * 30))[:len(mix) - i]
for t0, e, n, it in T: i = int(t0 * SR); n_ = int(0.25 * SR); x = np.arange(n_) / SR; mix[i:i + n_] += (0.08 * np.sin(2 * np.pi * 880 * x) * np.exp(-x * 14))[:len(mix) - i]   # ding per story
mix = mix[:int(DUR * SR)]; mix = np.clip(mix / np.abs(mix).max() * 0.95, -1, 1); mix.astype(np.float32).tofile('/tmp/news_a.raw')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', '/tmp/news_f/f%05d.jpg', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/news_a.raw', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], check=True)
json.dump({'duration': round(DUR, 2)}, open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'meta.json'), 'w')); print('ok', round(DUR, 1))
