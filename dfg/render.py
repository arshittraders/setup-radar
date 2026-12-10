"""Digital For Grow daily reel renderer (free, code-made).  python3 dfg/render.py dfg/reels/dfg-01.json OUT.mp4 [--still T1,T2,..]
Spec JSON: voice mp3 + segs (from cb-vc.yml), one scene per voice line, Roman Hinglish captions (*word* = accent).
Scene types: hook, repo, chat, usecase, checks, settings, upload, recap, end.  See dfg/README.md."""
import sys, os, math, json, subprocess, random, textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SPEC = json.load(open(sys.argv[1])); OUT = sys.argv[2]
STILLS = [float(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')] if '--still' in sys.argv else None
W, H, FPS = 1080, 1920, 30
SPD = float(SPEC.get('atempo', 1.12)); GAP = float(SPEC.get('gap', 0.2)); TAIL = float(SPEC.get('tail', 2.4))
FD = os.path.join(HERE, 'fonts')
_fc = {}
def F(name, s):
    s = max(1, int(s))
    k = (name, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(os.path.join(FD, name), s)
    return _fc[k]
HB, PB, PM, MONO, SYM = 'ArchivoBlack-Regular.ttf', 'Poppins-Bold.ttf', 'Poppins-Medium.ttf', 'DejaVuSansMono-Bold.ttf', 'DejaVuSans-Bold.ttf'

INK = (20, 22, 34); MUTE = (110, 114, 132); BG1 = (250, 248, 244); LINE = (228, 224, 216)
ACC = tuple(SPEC.get('accent', [255, 92, 38])); ACC2 = tuple(SPEC.get('accent2', [108, 76, 241]))
GREEN = (22, 163, 94); YEL = (255, 196, 40); WHITE = (255, 255, 255)
def mix(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def ease(x): x = max(0., min(1., x)); return 1 - (1 - x) ** 3
def back(x):
    x = max(0., min(1., x)); c = 1.9; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def clamp(x, a=0., b=1.): return max(a, min(b, x))

# ---------------- voice timing ----------------
VO = os.path.join(ROOT, SPEC['voice']); SEGS = json.load(open(os.path.join(ROOT, SPEC['segs'])))
SR = 44100
full = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', VO, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-']), np.float32)
clips = []
for sc in SPEC['scenes']:
    a, b = SEGS[sc['line']]
    seg = full[int(max(0, a - 0.02) * SR):int((b + 0.05) * SR)]
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
                        f'atempo={SPD},silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse',
                        '-f', 'f32le', '-'], input=seg.tobytes(), capture_output=True, check=True)
    clips.append(np.frombuffer(p.stdout, np.float32).copy())
durs = [len(c) / SR + GAP for c in clips]; durs[-1] += TAIL
starts = np.cumsum([0.25] + durs[:-1]); starts[0] = 0.0; durs[0] += 0.25
TOT = float(starts[-1] + durs[-1]); NF = int(TOT * FPS)
VSTART = [s + (0.25 if i == 0 else 0) for i, s in enumerate(starts)]   # voice start per scene
print('total', round(TOT, 2), 's', [round(d, 2) for d in durs], flush=True)

# ---------------- captions: word timing ~ syllable weight ----------------
def cap_words(sc, i):
    words = sc['cap'].split(); d = len(clips[i]) / SR
    wts = [max(2, len(w.strip('*.,!?—:'))) + 1.5 for w in words]; tot = sum(wts); t = VSTART[i]; out = []
    for w, k in zip(words, wts):
        dd = d * k / tot; out.append((w, t, t + dd)); t += dd
    return out
CAPS = [cap_words(sc, i) for i, sc in enumerate(SPEC['scenes'])]
def chunks(ws, maxc=17):
    out, cur = [], []
    for w in ws:
        L = sum(len(x[0]) + 1 for x in cur) + len(w[0])
        if cur and (L > maxc or len(cur) >= 3): out.append(cur); cur = []
        cur.append(w)
        if w[0][-1] in '.!?,—:': out.append(cur); cur = []
    if cur: out.append(cur)
    return out
CH = [chunks(c) for c in CAPS]

# ---------------- background ----------------
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.zeros((H, W, 3), np.float32)
    r = np.sqrt(((xx - W * .2) / W) ** 2 + ((yy - H * .1) / H) ** 2)
    for c in range(3): g[..., c] = BG1[c] - 6 * np.clip(r, 0, 1.2)
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for x in range(0, W, 54):
        for y in range(0, H, 54): d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(226, 222, 214))
    return im
BG = make_bg()

def shadow_card(im, box, r=40, fill=WHITE, ol=LINE, sh=60, blur=22, dy=16):
    x0, y0, x1, y1 = [int(v) for v in box]
    m = Image.new('L', (x1 - x0 + 120, y1 - y0 + 120), 0)
    ImageDraw.Draw(m).rounded_rectangle((60, 60 + dy, 60 + x1 - x0, 60 + y1 - y0 + dy), r, fill=sh)
    m = m.filter(ImageFilter.GaussianBlur(blur)); im.paste((60, 50, 40), (x0 - 60, y0 - 60), m)
    ImageDraw.Draw(im).rounded_rectangle(box, r, fill=fill, outline=ol, width=3)

def chip(d, x, y, txt, fill=WHITE, fg=INK, font=None, ol=LINE, anchor='l', h=60, pad=26):
    font = font or F(PB, 30); w = d.textlength(txt, font=font) + pad * 2
    if anchor == 'c': x -= w / 2
    if anchor == 'r': x -= w
    d.rounded_rectangle((x, y, x + w, y + h), h // 2, fill=fill, outline=ol, width=2)
    d.text((x + w / 2, y + h / 2), txt, font=font, fill=fg, anchor='mm'); return w

def star(d, cx, cy, r, fill):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5; rr = r if k % 2 == 0 else r * .45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)

def check(d, cx, cy, s, col=WHITE, w=8):
    d.line([(cx - s * .5, cy), (cx - s * .12, cy + s * .38), (cx + s * .55, cy - s * .4)], fill=col, width=w, joint='curve')

def wrap(d, txt, font, maxw):
    out, cur = [], ''
    for w in txt.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) > maxw and cur: out.append(cur); cur = w
        else: cur = t
    if cur: out.append(cur)
    return out

def fmtk(n):
    return f'{n / 1000:.1f}K'.replace('.0K', 'K') if n >= 1000 else str(int(n))

def typed(txt, t, cps=26): return txt[:int(max(0, t) * cps)]

# ---------------- scenes (draw on full frame; t = seconds since scene start) ----------------
CARD = (70, 330, 1010, 1240)

def s_hook(im, d, sc, t, i):
    x0, y0, x1, y1 = 60, 300, 1020, 1250
    p = back(t * 3.2); s = 0.85 + 0.15 * p
    bw, bh = (x1 - x0) * s, (y1 - y0) * s; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    shadow_card(im, (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), 56, fill=WHITE)
    # sunburst behind (clipped to the card)
    rot = t * 0.4; L = Image.new('L', (W, H), 0); ld = ImageDraw.Draw(L)
    for k in range(18):
        a = rot + k * math.pi / 9
        ld.polygon([(cx, cy + 40), (cx + 900 * math.cos(a - .07), cy + 40 + 900 * math.sin(a - .07)), (cx + 900 * math.cos(a + .07), cy + 40 + 900 * math.sin(a + .07))], fill=18)
    M = Image.new('L', (W, H), 0); ImageDraw.Draw(M).rounded_rectangle((cx - bw / 2 + 4, cy - bh / 2 + 4, cx + bw / 2 - 4, cy + bh / 2 - 4), 52, fill=255)
    from PIL import ImageChops
    im.paste(ACC, (0, 0), ImageChops.multiply(L, M))
    if sc.get('tag'):
        a = ease(t * 4); chip(d, cx, y0 + 70 - 20 * (1 - a), sc['tag'], fill=ACC, fg=WHITE, ol=ACC, anchor='c', font=F(PB, 34), h=70)
    y = y0 + 170
    beat = 0.5 * (1 + math.cos(2 * math.pi * (t % 0.5) / 0.5)) if t > 1.2 else 0
    for k, row in enumerate(sc['big']):
        txt, col = (row, INK) if isinstance(row, str) else (row[0], {'acc': ACC, 'acc2': ACC2, 'green': GREEN, 'ink': INK}[row[1]])
        sz = sc.get('sizes', [150] * 9)[k]
        q = back((t - 0.12 - k * 0.22) * 4)
        if q <= 0.02: y += sz * 1.08; continue
        fs = int(sz * q * (1 + 0.025 * beat * (k == 0)))
        f = F(HB, max(8, fs))
        while d.textlength(txt, font=f) > 830 and fs > 40: fs -= 6; f = F(HB, fs)
        if col != INK and k == sc.get('box', -1):
            tw = d.textlength(txt, font=f); d.rounded_rectangle((cx - tw / 2 - 30, y + sz * .52 - fs * .62, cx + tw / 2 + 30, y + sz * .52 + fs * .55), 24, fill=col)
            d.text((cx, y + sz * .52), txt, font=f, fill=WHITE, anchor='mm')
        else:
            d.text((cx, y + sz * .52), txt, font=f, fill=col, anchor='mm')
        y += sz * 1.08
    if sc.get('prompt'):
        a = ease((t - 0.6) * 3); py = y1 - 230 + 30 * (1 - a)
        if a > 0:
            d.rounded_rectangle((120, py, 960, py + 110), 55, fill=(246, 244, 240), outline=LINE, width=3)
            tx = typed(sc['prompt'], t - 0.8, 30); cur = '|' if int(t * 3) % 2 else ''
            d.text((170, py + 55), tx + cur, font=F(PM, 36), fill=INK, anchor='lm')
            d.ellipse((870, py + 18, 944, py + 92), fill=ACC); d.text((907, py + 55), '↑', font=F(SYM, 44), fill=WHITE, anchor='mm')
    if sc.get('badges'):
        bx = cx; tot = sum(d.textlength(b, font=F(PB, 32)) + 52 + 20 for b in sc['badges']) - 20; x = cx - tot / 2
        for k, b in enumerate(sc['badges']):
            q = back((t - 0.9 - k * 0.2) * 4)
            if q > 0.05: x += chip(d, x, y1 - 125, b, fill=mix(WHITE, GREEN, .12), fg=GREEN, ol=GREEN, font=F(PB, int(32 * min(1, q)) + 1)) + 20
            else: x += d.textlength(b, font=F(PB, 32)) + 72

def terminal(im, d, box, cmd, t, title='terminal', out=None, prompt='$ '):
    x0, y0, x1, y1 = box
    shadow_card(im, box, 30, fill=(24, 26, 38), ol=(24, 26, 38), sh=50)
    for k, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse((x0 + 30 + k * 34, y0 + 26, x0 + 52 + k * 34, y0 + 48), fill=c)
    d.text(((x0 + x1) / 2, y0 + 37), title, font=F(PM, 26), fill=(150, 154, 170), anchor='mm')
    f = F(MONO, 30); tx = typed(cmd, t, 34); lines = textwrap.wrap(prompt + tx, 46) or [prompt]
    y = y0 + 80
    for k, ln in enumerate(lines[:3]):
        d.text((x0 + 34, y), ln, font=f, fill=(120, 230, 150) if k == 0 and ln.startswith(prompt.strip()) else (230, 232, 240)); y += 44
    if len(tx) < len(cmd) or int(t * 3) % 2: d.rectangle((x0 + 34 + d.textlength(lines[min(len(lines), 3) - 1], font=f) + 4, y - 42, x0 + 34 + d.textlength(lines[min(len(lines), 3) - 1], font=f) + 22, y - 8), fill=(230, 232, 240))
    done = len(cmd) / 34 + 0.25
    if out and t > done:
        for k, o in enumerate(out):
            if t > done + k * 0.3: d.text((x0 + 34, y + 6 + k * 44), o, font=f, fill=(120, 230, 150) if o.startswith('✓') else (170, 174, 190))

def s_repo(im, d, sc, t, i):
    a = ease(t * 4); off = 60 * (1 - a)
    box = (70, 320 + off, 1010, 930 + off); shadow_card(im, box, 44)
    x0, y0 = box[0], box[1]
    if sc.get('rank'):
        q = back(t * 3.5); r = 62 * q
        d.ellipse((x0 + 50, y0 + 50, x0 + 50 + 2 * r, y0 + 50 + 2 * r), fill=ACC)
        d.text((x0 + 50 + r, y0 + 50 + r), sc['rank'], font=F(HB, int(56 * q) + 1), fill=WHITE, anchor='mm')
    nx = x0 + 200 if sc.get('rank') else x0 + 50
    owner, name = sc['repo'].split('/')
    d.text((nx, y0 + 64), owner + ' /', font=F(PM, 34), fill=MUTE)
    fn = F(HB, 62)
    while d.textlength(name, font=fn) > 1010 - nx - 50: fn = F(HB, fn.size - 4)
    d.text((nx, y0 + 108), name, font=fn, fill=INK)
    # description
    y = y0 + 230; f = F(PB, 46)
    for k, ln in enumerate(wrap(d, sc['desc'], f, 840)[:3]):
        q = ease((t - 0.15 - k * 0.12) * 4)
        if q > 0: d.text((x0 + 50 + 20 * (1 - q), y), ln, font=f, fill=mix(WHITE, INK, q))
        y += 62
    # chips row
    y = box[3] - 110; x = x0 + 50
    q = ease((t - 0.35) * 3)
    if q > 0:
        n = sc['stars'] * ease((t - 0.35) * 1.5)
        w = d.textlength(fmtk(n), font=F(PB, 34)) + 100
        d.rounded_rectangle((x, y, x + w, y + 66), 33, fill=(255, 248, 225), outline=YEL, width=3); star(d, x + 38, y + 33, 20, (240, 170, 0))
        d.text((x + 66, y + 33), fmtk(n), font=F(PB, 34), fill=INK, anchor='lm'); x += w + 18
        x += chip(d, x, y, sc['license'], fill=mix(WHITE, GREEN, .12), fg=GREEN, ol=GREEN, font=F(PB, 32), h=66) + 18
        chip(d, x, y, 'FREE', fill=ACC, fg=WHITE, ol=ACC, font=F(HB, 32), h=66)
    # tags
    if sc.get('tags'):
        y = box[3] - 200; x = x0 + 50
        for k, tg in enumerate(sc['tags']):
            q = back((t - 0.5 - k * 0.12) * 4)
            if q <= 0.05: continue
            x += chip(d, x, y + 10 * (1 - q), tg, fill=mix(WHITE, ACC2, .1), fg=ACC2, ol=mix(WHITE, ACC2, .4), font=F(PB, 28), h=56, pad=20) + 14
    if sc.get('cmd'):
        b = ease((t - 0.3) * 3)
        if b > 0: terminal(im, d, (70, 975 + 40 * (1 - b), 1010, 1235 + 40 * (1 - b)), sc['cmd'], t - 0.6, sc.get('term', 'Claude'), sc.get('out'), sc.get('pr', '> '))

def s_chat(im, d, sc, t, i):
    box = CARD; shadow_card(im, box, 44)
    x0, y0, x1, y1 = box
    d.text((x0 + 50, y0 + 58), sc.get('title', 'Claude chat'), font=F(PB, 34), fill=MUTE, anchor='lm')
    d.line([(x0 + 30, y0 + 110), (x1 - 30, y0 + 110)], fill=LINE, width=3)
    # user bubble
    f = F(PM, 38); ul = wrap(d, sc['user'], f, 640)
    a = ease(t * 4); bh = 40 + 54 * len(ul); bx1 = x1 - 40; bx0 = bx1 - max(d.textlength(l, font=f) for l in ul) - 64
    d.rounded_rectangle((bx0, y0 + 150 + 20 * (1 - a), bx1, y0 + 150 + bh + 20 * (1 - a)), 34, fill=ACC)
    for k, l in enumerate(ul): d.text((bx0 + 32, y0 + 170 + k * 54 + 20 * (1 - a)), l, font=f, fill=WHITE)
    y = y0 + 190 + bh
    # skill loaded pill
    if sc.get('skill') and t > 0.7:
        q = back((t - 0.7) * 4); w = chip(d, x0 + 40, y, SPEC.get('chip', 'SKILL: ') + sc['skill'], fill=mix(WHITE, YEL, .25), fg=INK, ol=YEL, font=F(PB, int(32 * q) + 1), h=64); y += 96
    # assistant steps
    for k, st in enumerate(sc.get('steps', [])):
        tk = 1.0 + k * sc.get('step_dt', 0.45)
        if t < tk: break
        q = ease((t - tk) * 4); ok = t > tk + 0.35
        d.ellipse((x0 + 44, y + 4, x0 + 96, y + 56), fill=GREEN if ok else LINE)
        if ok: check(d, x0 + 70, y + 30, 28, w=7)
        d.text((x0 + 122 + 20 * (1 - q), y + 30), st, font=F(PB, 40), fill=mix(WHITE, INK, q), anchor='lm'); y += 84
    if sc.get('film') and t > sc.get('film_t', 2.0):
        q = ease((t - sc.get('film_t', 2.0)) * 2); fy = y1 - 230
        d.rounded_rectangle((x0 + 40, fy, x1 - 40, fy + 190), 24, fill=(24, 26, 38))
        for k in range(6):
            fx = x0 + 70 + k * 140 - (t * 120) % 140
            if fx < x0 + 50 or fx > x1 - 170: continue
            hue = [(255, 140, 90), (120, 170, 255), (140, 220, 160), (255, 200, 90), (200, 140, 255), (255, 120, 150)][k % 6]
            d.rounded_rectangle((fx, fy + 40, fx + 120, fy + 150), 10, fill=mix((24, 26, 38), hue, q))
        for hx in range(x0 + 50, x1 - 50, 40):
            d.rectangle((hx, fy + 12, hx + 20, fy + 26), fill=(80, 84, 100)); d.rectangle((hx, fy + 164, hx + 20, fy + 178), fill=(80, 84, 100))

ICONS = {}
def icon(d, kind, cx, cy, s, t):
    if kind == 'rocket':
        d.polygon([(cx, cy - s), (cx + s * .38, cy + s * .2), (cx - s * .38, cy + s * .2)], fill=ACC)
        d.rounded_rectangle((cx - s * .38, cy - s * .2, cx + s * .38, cy + s * .55), 18, fill=ACC)
        d.ellipse((cx - s * .16, cy - s * .15, cx + s * .16, cy + s * .17), fill=WHITE)
        fl = s * (.35 + .15 * math.sin(t * 20))
        d.polygon([(cx - s * .25, cy + s * .55), (cx + s * .25, cy + s * .55), (cx, cy + s * .55 + fl)], fill=YEL)
    elif kind == 'title':
        d.rounded_rectangle((cx - s, cy - s * .62, cx + s, cy + s * .62), 22, fill=INK)
        tw = SPEC.get('titleword', 'TITLE')[:max(1, int(t * 6))]
        d.text((cx, cy), tw, font=F(HB, int(s * .45)), fill=YEL, anchor='mm')
    elif kind == 'reel':
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=ACC2)
        for k in range(5):
            a = t * 2 + k * 2 * math.pi / 5; d.ellipse((cx + s * .55 * math.cos(a) - s * .18, cy + s * .55 * math.sin(a) - s * .18, cx + s * .55 * math.cos(a) + s * .18, cy + s * .55 * math.sin(a) + s * .18), fill=WHITE)
        d.ellipse((cx - s * .12, cy - s * .12, cx + s * .12, cy + s * .12), fill=WHITE)
    elif kind == 'folder':
        d.rounded_rectangle((cx - s, cy - s * .55, cx - s * .1, cy - s * .3), 12, fill=mix(YEL, ACC, .3))
        d.rounded_rectangle((cx - s, cy - s * .4, cx + s, cy + s * .7), 20, fill=YEL)
        d.text((cx, cy + s * .15), SPEC.get('folder', 'SKILL.md'), font=F(MONO, int(s * .26)), fill=INK, anchor='mm')

def s_usecase(im, d, sc, t, i):
    box = CARD; a = ease(t * 4); shadow_card(im, box, 44)
    x0, y0, x1, y1 = box
    d.text((x0 + 50, y0 + 70), sc.get('kicker', 'USE CASE'), font=F(PB, 34), fill=MUTE, anchor='lm')
    q = back(t * 3); d.text((x1 - 60, y0 + 40), sc['num'], font=F(HB, int(170 * q) + 1), fill=mix(WHITE, ACC, .9), anchor='ra')
    icon(d, sc['icon'], (x0 + x1) / 2, y0 + 400, 150 * back((t - 0.2) * 3), t)
    f = F(HB, 76); y = y0 + 630
    for k, ln in enumerate(wrap(d, sc['title'], f, 840)):
        qq = ease((t - 0.35 - k * .12) * 4); d.text(((x0 + x1) / 2, y + 30 * (1 - qq)), ln, font=f, fill=mix(WHITE, INK, qq), anchor='mm'); y += 92
    if sc.get('sub'):
        qq = ease((t - 0.8) * 3)
        if qq > 0: chip(d, (x0 + x1) / 2, y + 10, sc['sub'], fill=mix(WHITE, ACC2, .1), fg=ACC2, ol=mix(WHITE, ACC2, .4), anchor='c', font=F(PB, 34), h=68)

def s_checks(im, d, sc, t, i):
    box = CARD; shadow_card(im, box, 44); x0, y0, x1, y1 = box
    d.text((x0 + 50, y0 + 70), sc.get('title', 'AUTO CHECK'), font=F(PB, 38), fill=MUTE, anchor='lm')
    y = y0 + 150; dt = sc.get('dt', 0.55)
    for k, it in enumerate(sc['items']):
        tk = 0.3 + k * dt; q = ease((t - tk) * 4); ok = t > tk + 0.3
        d.rounded_rectangle((x0 + 40, y, x1 - 40, y + 140), 30, fill=mix(WHITE, GREEN, .1) if ok else (247, 245, 241), outline=GREEN if ok else LINE, width=3)
        d.ellipse((x0 + 70, y + 35, x0 + 140, y + 105), fill=GREEN if ok else LINE)
        if ok: check(d, x0 + 105, y + 70, 36, w=8)
        d.text((x0 + 175, y + 70), it, font=F(HB, 50), fill=mix((200, 200, 200), INK, q), anchor='lm')
        y += 165

def s_settings(im, d, sc, t, i):
    box = CARD; shadow_card(im, box, 44); x0, y0, x1, y1 = box
    chip(d, x0 + 40, y0 + 40, sc['step'], fill=ACC, fg=WHITE, ol=ACC, font=F(HB, 34), h=70)
    d.text((x0 + 50, y0 + 170), sc['path'], font=F(PB, 44), fill=INK, anchor='lm')
    d.line([(x0 + 40, y0 + 230), (x1 - 40, y0 + 230)], fill=LINE, width=3)
    y = y0 + 270
    for k, (lab, on0) in enumerate(sc['rows']):
        hi = k == sc.get('active', -1); on = on0 or (hi and t > sc.get('flip', 1.4))
        if hi:
            pulse = 0.5 + 0.5 * math.sin(t * 6)
            d.rounded_rectangle((x0 + 30, y - 14, x1 - 30, y + 116), 26, fill=mix(WHITE, ACC, .08 + .06 * pulse), outline=ACC, width=4)
        lines = wrap(d, lab, F(PB, 40), 560)
        for j, ln in enumerate(lines[:2]): d.text((x0 + 60, y + 50 + (j - (len(lines[:2]) - 1) / 2) * 48), ln, font=F(PB, 40), fill=INK, anchor='lm')
        tx = x1 - 190; k_ = ease((t - sc.get('flip', 1.4)) * 5) if (hi and not on0) else (1 if on0 else 0)
        d.rounded_rectangle((tx, y + 18, tx + 130, y + 84), 33, fill=mix(LINE, GREEN, k_))
        kx = tx + 33 + 64 * k_; d.ellipse((kx - 27, y + 24, kx + 27, y + 78), fill=WHITE)
        y += 150
    if sc.get('menu') and t > sc.get('menu_t', 1.2):
        q = back((t - sc.get('menu_t', 1.2)) * 4); mx, my = x1 - 470, y0 + 160
        shadow_card(im, (mx, my, mx + 420 * q, my + (80 + 96 * len(sc['menu'])) * q), 26)
        if q > 0.9:
            for k, m in enumerate(sc['menu']):
                hi = k == len(sc['menu']) - 1 and t > sc.get('menu_t', 1.2) + 0.8
                if hi: d.rounded_rectangle((mx + 16, my + 30 + k * 96, mx + 404, my + 112 + k * 96), 20, fill=mix(WHITE, ACC, .15))
                d.text((mx + 40, my + 71 + k * 96), m, font=F(PB, 38), fill=ACC if hi else INK, anchor='lm')
    if sc.get('note'):
        q = ease((t - 2.0) * 3)
        if q > 0:
            f = F(PB, 36); ls = wrap(d, sc['note'], f, 760); ny = y1 - 60 - 52 * len(ls)
            d.rounded_rectangle((x0 + 50, ny - 30, x1 - 50, y1 - 50), 30, fill=mix(WHITE, ACC2, .08 * q), outline=mix(WHITE, ACC2, .5 * q), width=3)
            for k, l in enumerate(ls): d.text(((x0 + x1) / 2, ny + 22 + k * 52), l, font=f, fill=mix(WHITE, INK, q), anchor='mm')
    if sc.get('cursor'):
        cx, cy = sc['cursor']; q = ease((t - 0.6) * 2); px, py = 900 + (cx - 900) * q, 1500 + (cy - 1500) * q
        d.polygon([(px, py), (px + 40, py + 70), (px + 52, py + 36), (px + 88, py + 34)], fill=INK, outline=WHITE)

def s_upload(im, d, sc, t, i):
    box = CARD; shadow_card(im, box, 44); x0, y0, x1, y1 = box
    chip(d, x0 + 40, y0 + 40, sc['step'], fill=ACC, fg=WHITE, ol=ACC, font=F(HB, 34), h=70)
    dz = (x0 + 50, y0 + 150, x1 - 50, y0 + 560)
    dash = mix(LINE, ACC, .6)
    d.rounded_rectangle(dz, 34, fill=(249, 247, 243), outline=dash, width=5)
    fx = (x0 + x1) / 2; q = ease((t - 0.2) * 2); fy = y0 + 250 + 80 * q
    if t < 0.25: d.text((fx, y0 + 360), 'ZIP yahan daalo', font=F(PB, 44), fill=MUTE, anchor='mm')
    if 0.25 <= t < 1.6: icon(d, 'folder', fx, fy, 120, t); d.text((fx, fy + 140), sc.get('file', 'my-skill.zip'), font=F(MONO, 34), fill=INK, anchor='mm')
    p = clamp((t - 1.0) / 1.2)
    d.rounded_rectangle((x0 + 80, y0 + 610, x1 - 80, y0 + 650), 20, fill=LINE)
    d.rounded_rectangle((x0 + 80, y0 + 610, x0 + 80 + (x1 - x0 - 160) * p, y0 + 650), 20, fill=GREEN)
    d.text((x1 - 80, y0 + 690), f'{int(p * 100)}%', font=F(PB, 34), fill=MUTE, anchor='ra')
    if p >= 1:
        q = back((t - 2.2) * 4)
        d.rounded_rectangle((x0 + 50, y0 + 750, x1 - 50, y0 + 870), 30, fill=mix(WHITE, GREEN, .1), outline=GREEN, width=3)
        d.text((x0 + 90, y0 + 810), sc.get('skill', 'my-skill'), font=F(HB, 46), fill=INK, anchor='lm')
        tx = x1 - 200; d.rounded_rectangle((tx, y0 + 777, tx + 130, y0 + 843), 33, fill=GREEN); d.ellipse((tx + 70, y0 + 783, tx + 124, y0 + 837), fill=WHITE)
        if t < 1.6: pass
    if 1.6 <= t:
        d.text((fx - 30, y0 + 360), 'Drop', font=F(HB, 70), fill=GREEN, anchor='mm'); check(d, fx + 110, y0 + 360, 34, col=GREEN, w=10)

def s_recap(im, d, sc, t, i):
    box = CARD; shadow_card(im, box, 44); x0, y0, x1, y1 = box
    d.text((x0 + 50, y0 + 70), sc.get('title', 'RECAP'), font=F(PB, 38), fill=MUTE, anchor='lm')
    y = y0 + 140
    for k, it in enumerate(sc['items']):
        tk = 0.15 + k * 0.18; q = back((t - tk) * 4)
        if q <= 0.02: y += 118; continue
        d.rounded_rectangle((x0 + 40, y, x1 - 40, y + 100), 28, fill=(247, 245, 241))
        d.ellipse((x0 + 64, y + 22, x0 + 120, y + 78), fill=GREEN); check(d, x0 + 92, y + 50, 28, w=7)
        d.text((x0 + 150, y + 50), it, font=F(HB, int(44 * min(1, q)) + 1), fill=INK, anchor='lm')
        d.text((x1 - 70, y + 50), 'FREE', font=F(HB, 34), fill=ACC, anchor='rm'); y += 118
    if sc.get('foot'):
        q = back((t - 1.2) * 3)
        if q > 0.05: chip(d, (x0 + x1) / 2, y1 - 110, sc['foot'], fill=ACC, fg=WHITE, ol=ACC, anchor='c', font=F(HB, int(40 * q) + 1), h=80)

def s_end(im, d, sc, t, i):
    box = (60, 300, 1020, 1250); shadow_card(im, box, 56); x0, y0, x1, y1 = box; cx = (x0 + x1) / 2
    d.text((cx, y0 + 90), 'Digital For Grow', font=F(HB, 54), fill=INK, anchor='mm')
    d.text((cx, y0 + 150), '@digitalforgrow2025', font=F(PM, 36), fill=MUTE, anchor='mm')
    q = back(t * 3); pulse = 1 + 0.05 * math.sin(t * 2 * math.pi * 2)
    bw, bh = 560 * q * pulse, 150 * q * pulse; by = y0 + 330
    d.rounded_rectangle((cx - bw / 2, by - bh / 2, cx + bw / 2, by + bh / 2), int(bh / 2), fill=ACC)
    if q > 0.3: d.text((cx, by), '+ FOLLOW', font=F(HB, int(70 * q * pulse)), fill=WHITE, anchor='mm')
    # tap ripple on the button
    if t > 0.6:
        for j in range(2):
            tap = ((t - 0.6) * 1.2 + j * .5) % 1; rr = 1 + .35 * tap
            d.rounded_rectangle((cx - bw / 2 * rr, by - bh / 2 * rr, cx + bw / 2 * rr, by + bh / 2 * rr), int(bh / 2 * rr), outline=mix(WHITE, ACC, 1 - tap), width=5)
    # comment bubble
    a = ease((t - 0.8) * 3)
    if a > 0:
        cy0 = y0 + 520 + 40 * (1 - a)
        d.rounded_rectangle((x0 + 70, cy0, x1 - 70, cy0 + 220), 40, fill=(245, 243, 255), outline=ACC2, width=4)
        d.polygon([(x0 + 150, cy0 + 220), (x0 + 200, cy0 + 220), (x0 + 140, cy0 + 270)], fill=ACC2)
        d.text((x0 + 120, cy0 + 60), 'Comment karo:', font=F(PB, 40), fill=MUTE, anchor='lm')
        kw = typed(SPEC['keyword'], t - 1.1, 8); kq = back((t - 1.1 - len(SPEC['keyword']) / 8) * 4)
        d.text((x0 + 120, cy0 + 150), kw, font=F(HB, 92), fill=ACC2, anchor='lm')
    b = ease((t - 1.8) * 3)
    if b > 0:
        ty = y1 - 140 + 30 * (1 - b)
        # paper plane
        px, py = cx - 300, ty + 50
        d.polygon([(px - 50, py), (px + 50, py - 40), (px + 20, py + 40)], fill=ACC); d.polygon([(px - 50, py), (px + 50, py - 40), (px - 5, py + 15)], fill=mix(ACC, INK, .25))
        d.text((cx + 40, ty + 50), sc.get('dm', 'skill DM mein'), font=F(HB, 54), fill=INK, anchor='mm')

SCN = dict(hook=s_hook, repo=s_repo, chat=s_chat, usecase=s_usecase, checks=s_checks, settings=s_settings, upload=s_upload, recap=s_recap, end=s_end)

def header(d, i, tt):
    sc = SPEC['scenes'][i]
    lab = sc.get('head', SPEC.get('head', 'FREE CLAUDE SKILLS'))
    d.rounded_rectangle((70, 222, 1010, 286), 32, fill=WHITE, outline=LINE, width=2)
    d.ellipse((96, 240, 124, 268), fill=ACC); d.text((140, 254), lab, font=F(PB, 28), fill=INK, anchor='lm')
    p = tt / TOT; d.rounded_rectangle((640, 248, 980, 260), 6, fill=LINE); d.rounded_rectangle((640, 248, 640 + 340 * p, 260), 6, fill=ACC)

def captions(d, i, tt):
    cur = None
    for ch in CH[i]:
        if ch[0][1] - 0.05 <= tt: cur = ch
    if cur is None: return
    st = cur[0][1]; a = back((tt - st) * 7)
    words = [(w.replace('*', ''), '*' in w, s, e) for w, s, e in cur]
    f = F(HB, 74); sp = 22
    tw = sum(d.textlength(w, font=f) for w, *_ in words) + sp * (len(words) - 1)
    if tw > 960: f = F(HB, int(74 * 960 / tw)); tw = sum(d.textlength(w, font=f) for w, *_ in words) + sp * (len(words) - 1)
    x = W / 2 - tw / 2; y = 1395 + 18 * (1 - a)
    act = max([k for k, w_ in enumerate(words) if w_[2] <= tt] or [-1])
    for k, (w, acc, s, e) in enumerate(words):
        wl = d.textlength(w, font=f); on = s <= tt
        if k == act and tt < e + 0.25:
            d.rounded_rectangle((x - 12, y - 52, x + wl + 12, y + 48), 18, fill=ACC if not acc else ACC2)
            col = WHITE
        else:
            col = (ACC2 if acc else INK) if on else (ACC2 if acc else INK)
        # outline for readability
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            if col != WHITE: d.text((x + ox, y + oy), w, font=f, fill=WHITE, anchor='lm')
        d.text((x, y), w, font=f, fill=col, anchor='lm'); x += wl + sp

def frame(n):
    tt = n / FPS; i = int(np.searchsorted(starts, tt, side='right') - 1); t = tt - starts[i]
    im = BG.copy(); d = ImageDraw.Draw(im)
    # beat pulse ring (120 bpm)
    bp = (tt % 0.5) / 0.5; r = 380 + 60 * bp
    d.ellipse((W - 150 - r, 1700 - r, W - 150 + r, 1700 + r), outline=mix(BG1, ACC, .10 * (1 - bp)), width=6)
    header(d, i, tt)
    SCN[SPEC['scenes'][i]['type']](im, d, SPEC['scenes'][i], t, i)
    # scene-in flash wipe
    if t < 0.12 and i > 0:
        d.rectangle((0, 0, W, H), fill=None)
    captions(d, i, tt)
    return im

if STILLS:
    for s in STILLS:
        frame(int(s * FPS)).save(OUT.replace('.mp4', f'-{s:05.1f}.png')); print('still', s)
    sys.exit(0)

# ---------------- audio ----------------
N = int(TOT * SR) + SR
voice = np.zeros(N, np.float32)
for c, st in zip(clips, VSTART):
    k = int(st * SR); voice[k:k + len(c)] += c[:N - k]
rng = np.random.RandomState(SPEC.get('seed', 1)); mus = np.zeros(N, np.float32)
bpm = 120; beat = 60 / bpm; bar = beat * 4
keys = [196.0, 220.0, 246.9, 261.6, 293.7]; root = keys[SPEC.get('seed', 1) % len(keys)]
PROGS = [[0, 5, 3, 4], [0, 4, 5, 3], [5, 3, 0, 4], [0, 3, 4, 3]]; prog = PROGS[SPEC.get('seed', 1) % len(PROGS)]
MAJ = [0, 2, 4, 5, 7, 9, 11]
def deg(dg, o=0): return root * 2 ** ((MAJ[dg % 7] + 12 * (dg // 7) + 12 * o) / 12)
def chord(c): return [deg(c), deg(c + 2), deg(c + 4)]
def add(s0, sig):
    if s0 >= N or s0 < 0: return
    L = min(len(sig), N - s0); mus[s0:s0 + L] += sig[:L]
kt = np.arange(int(0.3 * SR)) / SR; KICK = (np.sin(2 * np.pi * (48 + 120 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 8)).astype(np.float32)
ct = np.arange(int(0.2 * SR)) / SR; CLAP = np.convolve(rng.randn(len(ct)) * np.exp(-ct * 20), [1, -0.9], 'same').astype(np.float32)
HAT = (np.diff(rng.randn(2400), prepend=0) * np.exp(-np.arange(2400) / 300)).astype(np.float32)
melody = [rng.choice([0, 2, 4, 7, 9, 11, -1]) for _ in range(16)]  # own pentatonic-ish motif, 16 eighths
nb = int(TOT / beat) + 2
for k in range(nb):
    s0 = int(k * beat * SR); c = chord(prog[(k // 4) % 4])
    add(s0, 0.6 * KICK)
    if k % 2 == 1: add(s0, 0.22 * CLAP)
    add(int((k + .5) * beat * SR), 0.08 * HAT); add(int((k + .75) * beat * SR), 0.04 * HAT)
    bt = np.arange(int(beat * .45 * SR)) / SR; f0 = c[0] / 2
    add(int((k + .5) * beat * SR), (0.2 * np.tanh(3 * np.sin(2 * np.pi * f0 * bt)) * np.exp(-bt * 5)).astype(np.float32))
    for q in range(2):
        m = melody[(k * 2 + q) % 16]
        if m < 0: continue
        fr = root * 2 ** ((m + 12) / 12); pt = np.arange(int(0.24 * SR)) / SR
        sig = (0.6 * np.sin(2 * np.pi * fr * pt) + 0.25 * np.sign(np.sin(2 * np.pi * fr * pt)) + 0.15 * np.sin(4 * np.pi * fr * pt)) * np.exp(-pt * 11)
        add(int((k + q * .5) * beat * SR), (0.07 * sig).astype(np.float32))
for k in range(int(TOT / bar) + 1):
    s0 = int(k * bar * SR); L = int(bar * SR); pt = np.arange(L) / SR; c = chord(prog[k % 4])
    env = np.minimum(1, pt * 3) * np.minimum(1, (bar - pt) * 3)
    add(s0, (0.03 * env * sum(np.sin(2 * np.pi * f * pt) + 0.5 * np.sin(2 * np.pi * f * 1.006 * pt) for f in c)).astype(np.float32))
for st in starts[1:]:
    s0 = int(max(0, st - 0.25) * SR); L = int(0.45 * SR); nz = np.convolve(rng.randn(L), np.ones(30) / 30, 'same').astype(np.float32)
    env = np.sin(np.linspace(0, np.pi, L)) ** 2; mus[s0:s0 + L] += (0.3 * nz * env)[:N - s0]
duck = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(8000) / 8000, 'same')
mus = mus / (np.abs(mus).max() + 1e-6) * 0.62
mixd = voice / (np.abs(voice).max() + 1e-6) * 0.95 + mus * (1 - 0.5 * np.clip(duck * 3, 0, 1))
mixd = mixd / (np.abs(mixd).max() + 1e-6) * 0.9
AUD = OUT + '.f32'; open(AUD, 'wb').write(mixd[:int(TOT * SR)].astype(np.float32).tobytes())
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', AUD,
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-maxrate', '4500k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p',
                      '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '160k', '-ac', '2', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for n in range(NF): p.stdin.write(frame(n).tobytes())
p.stdin.close(); p.wait(); os.remove(AUD); print('ok', OUT, round(TOT, 1), 's')
