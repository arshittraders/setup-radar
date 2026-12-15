# 100-day goal challenge reel (code-made, original cartoon). python3 challenge/render.py SPEC.json OUT.mp4 [--still 1,5,9]
# SPEC: name, day, days, goal, jama, kamai, donation, stats{views,likes,subs}, qr (png), voice/segs (cb-vc), lines[{head, sub, mood, pose, cap}], music{bpm,seed}
import json, os, sys, subprocess, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(sys.argv[1])); OUT = sys.argv[2]
STILL = [float(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')] if '--still' in sys.argv else None
W, H, FPS, SR = 1080, 1920, 30, 44100
FD = os.path.join(ROOT, 'dfg', 'fonts')
def F(n, s): return ImageFont.truetype(os.path.join(FD, n), s)
def P(p): return p if os.path.isabs(p) else os.path.join(ROOT, p)
CREAM = (250, 238, 210); INK = (40, 30, 22); ORG = (245, 158, 30); GRN = (52, 168, 83); RED = (225, 72, 58); BRN = (150, 70, 40)
def inr(n):
    s = str(int(round(n)));
    if len(s) <= 3: return '₹' + s
    h, t = s[:-3], s[-3:]; parts = []
    while len(h) > 2: parts.insert(0, h[-2:]); h = h[:-2]
    if h: parts.insert(0, h)
    return '₹' + ','.join(parts + [t])
def ease(x): x = max(0., min(1., x)); return 1 - (1 - x) ** 3

# ---------------- voice ----------------
L = SPEC['lines']; GAP = 0.32; SPD = float(SPEC.get('atempo', 1.0))
vp = P(SPEC.get('voice', '_none_'))
if os.path.exists(vp):
    full = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', vp, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32)
    SEGS = json.load(open(P(SPEC['segs']))); clips = []
    for i in range(len(L)):
        a, b = SEGS[i]; seg = full[int(max(0, a - 0.02) * SR):int((b + 0.06) * SR)]
        p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                            f'atempo={SPD},silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse',
                            '-f', 'f32le', '-'], input=seg.tobytes(), capture_output=True, check=True)
        clips.append(np.frombuffer(p.stdout, np.float32).copy())
else:
    clips = [np.zeros(int(SR * max(2.5, len(l['cap']) / 13)), np.float32) for l in L]
durs = [len(c) / SR + GAP for c in clips]; durs[-1] += 1.6
starts = [0.4]; [starts.append(starts[-1] + d) for d in durs[:-1]]
TOT = starts[-1] + durs[-1]; NF = int(TOT * FPS)
print('total', round(TOT, 2), flush=True)
VOICE = np.zeros(int(TOT * SR) + SR, np.float32)
for c, s in zip(clips, starts): k = int(s * SR); VOICE[k:k + len(c)] += c
ENV = np.array([np.abs(VOICE[int(n / FPS * SR):int((n + 1) / FPS * SR)]).mean() if int(n / FPS * SR) < len(VOICE) else 0 for n in range(NF + 2)])
ENV = ENV / (np.percentile(ENV[ENV > 0], 95) + 1e-6) if (ENV > 0).any() else ENV
def cap_words(i):
    ws = L[i]['cap'].split(); d = len(clips[i]) / SR; wt = [max(2, len(w.strip('*.,!?—:'))) + 1.5 for w in ws]; T = sum(wt); t = starts[i]; out = []
    for w, k in zip(ws, wt): dd = d * k / T; out.append((w, t, t + dd)); t += dd
    return out
CAPS = [cap_words(i) for i in range(len(L))]

# ---------------- static layers ----------------
def scene_bg():
    im = Image.new('RGB', (W, 560)); d = ImageDraw.Draw(im)
    for y in range(560): t = y / 560; d.line([(0, y), (W, y)], fill=(int(120 + 100 * t), int(190 + 50 * t), int(240 - 10 * t)))
    d.ellipse((860, 40, 960, 140), fill=(255, 214, 80)); d.ellipse((845, 25, 975, 155), outline=(255, 230, 140), width=6)
    for cx, cy, s in [(180, 90, 1.0), (520, 60, 0.8), (760, 120, 0.6)]:
        for dx, r in [(-40, 30), (0, 42), (42, 30)]: d.ellipse((cx + dx * s - r * s, cy - r * s, cx + dx * s + r * s, cy + r * s), fill=(255, 255, 255))
    d.polygon([(0, 330), (180, 190), (330, 300), (480, 170), (690, 320), (860, 210), (1080, 330), (1080, 400), (0, 400)], fill=(120, 150, 170))
    d.polygon([(130, 228), (180, 190), (230, 230), (200, 222), (180, 236), (160, 222)], fill=(250, 250, 250))
    d.polygon([(430, 210), (480, 170), (530, 212), (500, 205), (480, 218), (460, 205)], fill=(250, 250, 250))
    d.rectangle((0, 390, W, 440), fill=(120, 190, 90))
    for x in range(20, W, 140): d.polygon([(x, 395), (x + 22, 340), (x + 44, 395)], fill=(60, 130, 70))
    d.rectangle((0, 430, W, 560), fill=(205, 175, 130)); d.rectangle((0, 470, W, 480), fill=(230, 210, 170))
    for x in range(0, W, 120): d.rectangle((x, 520, x + 60, 528), fill=(240, 236, 220))
    return im
SCENE = scene_bg()
QR = Image.open(P(SPEC['qr'])).convert('RGB').resize((190, 190), Image.NEAREST) if SPEC.get('qr') else None

def outline_text(d, xy, txt, font, fill, stroke, sw, anchor='mm'):
    d.text(xy, txt, font=font, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)

# ---------------- character (drawn at 2x, downscaled) ----------------
S = 2; CW, CH = 360, 520
def draw_char(mood, mouth, blink, pose, t):
    im = Image.new('RGBA', (CW * S, CH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def E(b, **k): d.ellipse([v * S for v in b], **k)
    def R(b, r, **k): d.rounded_rectangle([v * S for v in b], r * S, **k)
    def Pg(pts, **k): d.polygon([(x * S, y * S) for x, y in pts], **k)
    def Ln(pts, w, **k): d.line([(x * S, y * S) for x, y in pts], width=int(w * S), **k)
    skin = (236, 184, 140); skin_d = (214, 158, 116); beard = (52, 38, 30); turb = (30, 80, 160); turb_d = (22, 60, 128)
    jack = (60, 62, 70); shirt = (235, 200, 90); jean = (50, 80, 130)
    bob = math.sin(t * 2.2) * 2
    # legs + shoes
    R((128, 380, 168, 486), 14, fill=jean); R((192, 380, 232, 486), 14, fill=jean)
    R((116, 478, 172, 500), 10, fill=(30, 30, 34)); R((188, 478, 244, 500), 10, fill=(30, 30, 34))
    # body
    y0 = 248 + bob
    R((108, y0, 252, y0 + 150), 40, fill=jack); Pg([(160, y0), (200, y0), (190, y0 + 60), (170, y0 + 60)], fill=shirt)
    # arms by pose
    def arm(x0, ya, x1, y1, side):
        Ln([(x0, ya), (x1, y1)], 30, fill=jack); E((x1 - 18, y1 - 18, x1 + 18, y1 + 18), fill=skin)
    sw = math.sin(t * 7) * 14
    if pose == 'wave': arm(120, y0 + 30, 80, y0 - 70 + sw, 0); arm(240, y0 + 30, 262, y0 + 120, 1)
    elif pose == 'point': arm(120, y0 + 30, 96, y0 + 120, 0); arm(240, y0 + 30, 340, y0 + 10, 1)
    elif pose == 'heart': arm(120, y0 + 30, 160, y0 + 70, 0); arm(240, y0 + 30, 200, y0 + 70, 1); Pg([(166, y0 + 62), (180, y0 + 52), (194, y0 + 62), (180, y0 + 82)], fill=(230, 60, 80))
    elif pose == 'thumbs': arm(120, y0 + 30, 96, y0 + 120, 0); arm(240, y0 + 30, 290, y0 - 10, 1); R((282, y0 - 50, 298, y0 - 14), 6, fill=skin)
    elif pose == 'join': arm(120, y0 + 30, 172, y0 + 40, 0); arm(240, y0 + 30, 188, y0 + 40, 1)
    else: arm(120, y0 + 30, 96, y0 + 124, 0); arm(240, y0 + 30, 264, y0 + 124, 1)
    # neck + head
    R((164, y0 - 26, 196, y0 + 6), 8, fill=skin_d)
    hy = 150 + bob; E((112, hy - 20, 248, hy + 118), fill=skin)
    E((102, hy + 30, 124, hy + 62), fill=skin); E((236, hy + 30, 258, hy + 62), fill=skin)
    # beard
    Pg([(116, hy + 56), (134, hy + 104), (180, hy + 132), (226, hy + 104), (244, hy + 56), (232, hy + 70), (214, hy + 96), (180, hy + 104), (146, hy + 96), (128, hy + 70)], fill=beard)
    # moustache
    Pg([(150, hy + 76), (180, hy + 70), (210, hy + 76), (196, hy + 82), (180, hy + 78), (164, hy + 82)], fill=beard)
    # turban (patka style)
    E((108, hy - 46, 252, hy + 50), fill=turb); Pg([(110, hy + 18), (180, hy - 40), (250, hy + 18), (250, hy + 30), (110, hy + 30)], fill=turb_d)
    Ln([(124, hy + 6), (180, hy - 30), (236, hy + 6)], 5, fill=(50, 105, 190))
    R((108, hy + 22, 252, hy + 34), 6, fill=turb)
    # eyes
    ey = hy + 46; br = {'happy': -4, 'sad': 6, 'hope': -2, 'thanks': -3}.get(mood, 0)
    for ex in (152, 208):
        if blink: Ln([(ex - 12, ey), (ex + 12, ey)], 4, fill=INK)
        else:
            E((ex - 13, ey - 13, ex + 13, ey + 13), fill=(255, 255, 255)); E((ex - 7, ey - 6, ex + 7, ey + 8), fill=INK); E((ex - 3, ey - 4, ex + 1, ey), fill=(255, 255, 255))
        if mood == 'sad': Ln([(ex - 14, ey - 22 + (6 if ex < 180 else -2)), (ex + 14, ey - 22 + (-2 if ex < 180 else 6))], 5, fill=beard)
        else: Ln([(ex - 14, ey - 20 + br), (ex + 14, ey - 22 + br)], 5, fill=beard)
    # cheeks
    if mood in ('happy', 'thanks', 'hope'): E((126, ey + 16, 146, ey + 28), fill=(240, 150, 140)); E((214, ey + 16, 234, ey + 28), fill=(240, 150, 140))
    # mouth
    my = hy + 90; o = max(0, min(1, mouth))
    if o > 0.12: E((168, my - 4, 192, my + 4 + 18 * o), fill=(120, 40, 40))
    elif mood == 'sad': d.arc([v * S for v in (166, my, 194, my + 16)], 200, 340, fill=(120, 40, 40), width=4 * S)
    else: d.arc([v * S for v in (164, my - 12, 196, my + 8)], 20, 160, fill=(120, 40, 40), width=4 * S)
    return im.resize((CW, CH), Image.LANCZOS)

def draw_bike():
    im = Image.new('RGBA', (440 * S, 300 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def E(b, **k): d.ellipse([v * S for v in b], **k)
    def Ln(pts, w, **k): d.line([(x * S, y * S) for x, y in pts], width=int(w * S), **k)
    def Pg(pts, **k): d.polygon([(x * S, y * S) for x, y in pts], **k)
    for cx in (90, 350):
        E((cx - 70, 160, cx + 70, 300), fill=(34, 34, 38)); E((cx - 46, 184, cx + 46, 276), fill=(150, 150, 158)); E((cx - 12, 218, cx + 12, 242), fill=(60, 60, 66))
        for a in range(0, 360, 45): Ln([(cx, 230), (cx + 44 * math.cos(math.radians(a)), 230 + 44 * math.sin(math.radians(a)))], 2, fill=(110, 110, 118))
    Ln([(90, 230), (190, 160), (300, 160), (350, 230)], 12, fill=(120, 30, 30))
    Pg([(170, 110), (290, 110), (310, 160), (160, 170)], fill=(160, 40, 36))  # tank
    E((196, 126, 214, 140), fill=(120, 80, 50)); E((250, 140, 262, 150), fill=(120, 80, 50))  # rust spots
    Pg([(110, 120), (190, 112), (180, 128), (110, 134)], fill=(30, 30, 30))  # seat
    Ln([(300, 160), (330, 60)], 10, fill=(70, 70, 76)); Ln([(310, 60), (370, 50)], 8, fill=(40, 40, 44))
    E((330, 70, 366, 104), fill=(240, 230, 170)); Ln([(60, 200), (40, 236)], 8, fill=(90, 90, 96))
    Ln([(200, 230), (300, 236)], 10, fill=(130, 130, 136))  # exhaust
    return im.resize((440, 300), Image.LANCZOS)
BIKE = draw_bike()

def board():
    im = Image.new('RGBA', (260, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((118, 230, 142, 330), fill=(130, 80, 40))
    d.rounded_rectangle((0, 0, 260, 250), 22, fill=(250, 220, 150), outline=(130, 80, 40), width=8)
    if QR: im.paste(QR, (35, 14))
    d.text((130, 226), 'SCAN KARO', font=F('ArchivoBlack-Regular.ttf', 30), fill=INK, anchor='mm')
    return im
BOARD = board()

# ---------------- frame ----------------
DAY, DAYS, GOAL = SPEC['day'], SPEC['days'], SPEC['goal']
JAMA = SPEC.get('jama', 0); KAMAI = SPEC.get('kamai', 0); DON = SPEC.get('donation', 0)
def header(base, tt):
    d = ImageDraw.Draw(base)
    outline_text(d, (W / 2, 280), f'DAY {DAY}/{DAYS}', F('ArchivoBlack-Regular.ttf', 120), ORG, (120, 60, 10), 8)
    x0, x1, y = 110, 970, 380; pct = JAMA / GOAL if GOAL else 0
    d.rounded_rectangle((x0, y, x1, y + 34), 17, fill=(255, 255, 255), outline=(120, 100, 80), width=3)
    fw = max(34, (x1 - x0) * min(1, pct) * ease(tt / 1.2))
    d.rounded_rectangle((x0, y, x0 + fw, y + 34), 17, fill=GRN)
    f = F('Poppins-Bold.ttf', 34); d.text((x0, y + 58), f'{inr(JAMA)} / {inr(GOAL)}', font=f, fill=INK, anchor='lm')
    d.rounded_rectangle((x1 - 150, y + 40, x1, y + 78), 19, fill=GRN); d.text((x1 - 75, y + 59), f'{pct * 100:.2f}%', font=F('Poppins-Bold.ttf', 28), fill=(255, 255, 255), anchor='mm')
    d.text((W / 2, 488), SPEC.get('handle', ''), font=F('Poppins-Medium.ttf', 28), fill=(120, 100, 80), anchor='mm')

def headbox(base, i, lt):
    d = ImageDraw.Draw(base); l = L[i]; a = ease(lt * 4)
    y = 520 + int((1 - a) * 30)
    d.rounded_rectangle((110, y, 970, y + 140), 26, fill=(255, 250, 235), outline=ORG, width=6)
    f = F('ArchivoBlack-Regular.ttf', 54); txt = l['head']; size = 54
    while d.textlength(txt, font=f) > 800: size -= 3; f = F('ArchivoBlack-Regular.ttf', size)
    d.text((W / 2, y + 52), txt, font=f, fill=(200, 90, 20), anchor='mm')
    d.text((W / 2, y + 108), l.get('sub', ''), font=F('Poppins-Medium.ttf', 32), fill=INK, anchor='mm')

def hisaab(base, tt):
    d = ImageDraw.Draw(base); x0, y0, x1, y1 = 70, 1310, 1010, 1640
    d.rounded_rectangle((x0, y0, x1, y1), 30, fill=(255, 255, 255), outline=BRN, width=8)
    d.rounded_rectangle((W / 2 - 170, y0 - 30, W / 2 + 170, y0 + 30), 30, fill=ORG); d.text((W / 2, y0), 'Aaj ka Hisaab', font=F('Poppins-Bold.ttf', 36), fill=(255, 255, 255), anchor='mm')
    rows = [('Mehnat ki kamai', '+' + inr(KAMAI), GRN), ('Donation mila', '+' + inr(DON), GRN), ('Total jama', inr(JAMA), ORG), ('Baaki rakam', inr(GOAL - JAMA), RED)]
    f = F('Poppins-Bold.ttf', 40); fv = F('Poppins-Bold.ttf', 38)
    for k, (a, b, c) in enumerate(rows):
        y = y0 + 70 + k * 70; d.text((x0 + 40, y), a, font=f, fill=INK, anchor='lm')
        tw = d.textlength(b, font=fv); d.rounded_rectangle((x1 - 60 - tw - 30, y - 28, x1 - 40, y + 28), 28, fill=c); d.text((x1 - 40 - 15 - tw / 2 - 5, y), b, font=fv, fill=(255, 255, 255), anchor='mm')

def captions(base, tt):
    i = max([k for k in range(len(L)) if starts[k] <= tt] or [0]); ws = CAPS[i]; lines, cur = [], []
    for w in ws:
        if cur and sum(len(x[0]) + 1 for x in cur) + len(w[0]) > 22: lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    act = [l for l in lines if l[0][1] <= tt + 0.05] or [lines[0]]; ln = act[-1]
    d = ImageDraw.Draw(base); f = F('Poppins-Bold.ttf', 50); txt = [w[0].replace('*', '') for w in ln]
    tw = sum(d.textlength(x + ' ', font=f) for x in txt); x = W / 2 - tw / 2; y = 1196
    for (w, a, b), s in zip(ln, txt):
        on = a <= tt; col = (255, 210, 40) if w.startswith('*') else ((255, 255, 255) if on else (230, 220, 200))
        d.text((x, y), s, font=f, fill=col, stroke_width=5, stroke_fill=(40, 25, 15)); x += d.textlength(s + ' ', font=f)

BLINKS = set(); rng = np.random.RandomState(7); t = 1.0
while t < 200: BLINKS.update(range(int(t * FPS), int(t * FPS) + 4)); t += rng.uniform(2.2, 4.5)
def frame(n):
    tt = n / FPS; i = max([k for k in range(len(L)) if starts[k] <= tt] or [0]); lt = tt - starts[i]; l = L[i]
    base = Image.new('RGB', (W, H), CREAM); header(base, tt); headbox(base, i, lt)
    sc = SCENE.copy(); bx = 60 if l.get('bike') else -460
    if l.get('bike'): sc.paste(BIKE, (bx + int((1 - ease(lt * 2.5)) * -300), 250), BIKE)
    sc.paste(BOARD, (790, 200), BOARD)
    cx = 420 if l.get('bike') else 330
    talk = ENV[n] if starts[i] <= tt <= starts[i] + len(clips[i]) / SR else 0
    ch = draw_char(l.get('mood', 'happy'), talk * 1.2, n in BLINKS, l.get('pose', 'idle'), tt)
    ch = ch.resize((int(CW * 1.15), int(CH * 1.15)), Image.LANCZOS); sc.paste(ch, (cx - 30, -48), ch)
    m = Image.new('L', (W - 60, 500), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 61, 499), 34, fill=255)
    base.paste(sc.crop((30, 50, W - 30, 550)), (30, 680), m)
    ImageDraw.Draw(base).rounded_rectangle((30, 680, W - 30, 1180), 34, outline=BRN, width=8)
    captions(base, tt); hisaab(base, tt)
    return np.asarray(base)

if STILL:
    for s in STILL: Image.fromarray(frame(min(NF - 1, int(s * FPS)))).save(f'{OUT}-{s:g}.png')
    print('stills ok'); sys.exit()

# ---------------- music ----------------
mp = SPEC.get('music_file')
N = len(VOICE)
if mp and os.path.exists(P(mp)):
    mus = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', P(mp), '-ac', '1', '-ar', str(SR), '-t', str(TOT + 1), '-f', 'f32le', '-']), np.float32).copy()
    mus = np.pad(mus, (0, max(0, N - len(mus))))[:N]
else:  # own soft emotional piano + pad (A minor → C → G → F), ~72 bpm
    mus = np.zeros(N, np.float32); bpm = 72; beat = 60 / bpm
    def note(midi): return 440 * 2 ** ((midi - 69) / 12)
    prog = [[57, 60, 64], [60, 64, 67], [55, 59, 62], [53, 57, 60]]
    for k in range(int(TOT / beat) + 2):
        ch = prog[(k // 4) % 4]; s0 = int(k * beat * SR); Ld = int(beat * 2.4 * SR); tt = np.arange(Ld) / SR
        nt = ch[[0, 2, 1, 2][k % 4]] + 12
        sig = (np.sin(2 * np.pi * note(nt) * tt) + 0.35 * np.sin(4 * np.pi * note(nt) * tt) + 0.12 * np.sin(6 * np.pi * note(nt) * tt)) * np.exp(-tt * 2.6) * np.minimum(1, tt * 400)
        e = min(N, s0 + Ld); mus[s0:e] += 0.16 * sig[:e - s0]
        if k % 4 == 0:
            Lb = int(beat * 4 * SR); tb = np.arange(Lb) / SR; env = np.minimum(1, tb * 1.5) * np.minimum(1, (beat * 4 - tb) * 1.5)
            pad = sum(np.sin(2 * np.pi * note(m) * tb) for m in ch) * env; bass = np.sin(2 * np.pi * note(ch[0] - 12) * tb) * env
            e = min(N, s0 + Lb); mus[s0:e] += (0.04 * pad + 0.08 * bass)[:e - s0]
duck = np.convolve((np.abs(VOICE) > 0.02).astype(np.float32), np.ones(9000) / 9000, 'same')
mus = mus / (np.abs(mus).max() + 1e-6) * 0.45
mix = VOICE / (np.abs(VOICE).max() + 1e-6) * 0.95 + mus * (1 - 0.5 * np.clip(duck * 3, 0, 1))
mix = (mix / (np.abs(mix).max() + 1e-6) * 0.9)[:int(TOT * SR)].astype(np.float32)
AUD = OUT + '.f32'; open(AUD, 'wb').write(mix.tobytes())
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', AUD, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p',
                      '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-t', f'{TOT:.2f}', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for n in range(NF): p.stdin.write(frame(n).tobytes())
p.stdin.close(); p.wait(); os.remove(AUD); print('ok', OUT, round(TOT, 1))
