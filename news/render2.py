"""Branded local-news bulletin with one illustration per story (9:16).
python3 news/render2.py script.json STORY_VOICE_DIR FIXED_VOICE_DIR IMG_DIR OUT.mp4 LOGO.png "REGION LINE"
STORY_VOICE_DIR: i0.mp3.. ; FIXED_VOICE_DIR: intro/outro/bathinda/punjab/next/bye.mp3 ; IMG_DIR: i0.png.. (optional, gradient if missing)"""
import sys, os, json, math, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import scenes as SC
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
S = json.load(open(sys.argv[1])); SV, FV, ID, OUT, LOGO = sys.argv[2:7]; REGION = sys.argv[7] if len(sys.argv) > 7 else ''
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS, SR = 1080, 1920, 30, 44100
FB = os.path.join(HERE, 'fonts', 'Poppins-Bold.ttf'); FM = os.path.join(HERE, 'fonts', 'Poppins-Medium.ttf')
def F(s, b=True): return ImageFont.truetype(FB if b else FM, max(1, int(s)), layout_engine=ImageFont.Layout.RAQM)
def dec(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32) if os.path.exists(f) else np.zeros(1, np.float32)
back = lambda x: (lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2)(max(0, min(1, x)))
ease = lambda x: 1 - (1 - max(0, min(1, x))) ** 3
NAVY, RED, GOLD = (16, 36, 100), (214, 28, 44), (255, 200, 40)
TAGC = [(214, 28, 44), (0, 110, 200), (0, 145, 90), (225, 115, 0), (120, 60, 200)]
items = S['items']; home = os.environ.get('HOME_HI', 'बठिंडा')
# ---- timeline: [intro] [ (transition) story ]* [outro] [bye]
segs = []; t = 0.6
def add(kind, clips, it=None, k=None, pad=0.35):
    global t
    aud = []; tt = t
    for c in clips: a = dec(c); aud.append((tt, a)); tt += len(a) / SR + 0.12
    segs.append({'kind': kind, 't0': t, 't1': tt + pad, 'aud': aud, 'it': it, 'k': k}); t = tt + pad
add('intro', [f'{FV}/intro.mp3'], pad=0.5)
for k, it in enumerate(items):
    pre = []
    if 'पंजाब' in it.get('city', '') and k > 0: pre = [f'{FV}/punjab.mp3']
    elif k > 0 and k % 2 == 0: pre = [f'{FV}/next.mp3']
    add('story', pre + [f'{SV}/i{k}.mp3'], it, k)
add('outro', [f'{FV}/outro.mp3', f'{FV}/bye.mp3'], pad=0.9)
DUR = t; N = int(DUR * FPS)
LG = Image.open(LOGO).convert('RGB'); LG = LG.resize((int(LG.width * 150 / LG.height), 150))
IMG = {}
for k, it in enumerate(items):
    p = f'{ID}/i{k}.png'
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        im = Image.open(p).convert('RGB'); s = max(1180 / im.width, 1250 / im.height); IMG[k] = im.resize((int(im.width * s), int(im.height * s)))
def grad_img(k):
    im = Image.new('RGB', (1180, 1250), NAVY); d = ImageDraw.Draw(im); c = TAGC[k % len(TAGC)]
    for i in range(1250): d.line([(0, i), (1180, i)], fill=tuple(int(NAVY[j] + (c[j] - NAVY[j]) * i / 1250) for j in range(3)))
    return im
NO_IMG = os.environ.get('NO_IMG') == '1' or not IMG
BASE = {}
SCN = {k: SC.detect(it) for k, it in enumerate(items)}
WORDS = {}
for sgm in segs:
    if sgm['kind'] != 'story' or not sgm['aud']: continue
    t0, a = sgm['aud'][-1]; dur = len(a) / SR; ws = sgm['it']['text'].split(); tot = sum(len(w) + 2 for w in ws) or 1; acc = 0; tl = []
    for w in ws: tl.append((w, t0 + dur * acc / tot)); acc += len(w) + 2
    pops, used = [], set()
    for w, tw0 in tl:
        kd = SC.pop_for(w)
        if kd and kd not in used: pops.append((kd, tw0)); used.add(kd)
    WORDS[sgm['k']] = {'tl': tl, 'pops': pops}
print('scenes', SCN)
def motion_bg(k, it, p, t):
    """Motion-graphics news background (no photo): category-colour gradient, sliding light stripes,
    pulsing radar rings, drifting dots and a big faded category word that glides across."""
    c = TAGC[k % len(TAGC)]
    if k not in BASE:
        b = Image.new('RGB', (W, 1250), NAVY); bd = ImageDraw.Draw(b)
        for i in range(1250): f = (i / 1250) ** 1.3; bd.line([(0, i), (W, i)], fill=tuple(int(c[j] * (1 - f) * 0.85 + NAVY[j] * (0.15 + f * 0.85)) for j in range(3)))
        BASE[k] = b
    im = BASE[k].copy(); ov = Image.new('RGBA', (W, 1250), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
    off = (t * 120) % 240                                   # diagonal light stripes
    for x in range(-1400, W + 240, 240): o.polygon([(x + off, 0), (x + off + 90, 0), (x + off - 1160, 1250), (x + off - 1250, 1250)], fill=(255, 255, 255, 14))
    kind = SCN.get(k, 'none')
    if kind != 'none':
        lay = Image.new('RGBA', (W, 1250), (0, 0, 0, 0)); SC.scene(ImageDraw.Draw(lay), kind, t, p, k + 1); ov.paste(lay, (0, -150), lay)   # lift so the headline box never hides the scene
        for kw, tw0 in WORDS.get(k, {}).get('pops', []):          # keyword pops: icon bounces in when the word is spoken
            q = t - tw0
            if 0 <= q < 1.6: sc = back(q / 0.35) * (1 - max(0, q - 1.3) / 0.3); SC.icon(o, kw, W - 190, 300, max(0.01, 0.9 * sc), t)
        im.paste(ov, (0, 0), ov); return im
    cx, cy = (W * (0.72 if k % 2 else 0.28)), 560          # radar pulse rings
    for r0 in range(3):
        r = ((t * 260 + r0 * 230) % 700); a = int(90 * (1 - r / 700))
        o.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, a), width=6)
    o.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=(255, 255, 255, 200))
    for i in range(36):                                     # drifting dots
        x = (i * 137 + t * (20 + i % 5 * 9)) % W; y = (i * 263 + t * 15 * (1 + i % 3)) % 1250
        o.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 255, 60 + (i % 4) * 25))
    for y in range(0, 1250, 80): o.line([(0, y), (W, y)], fill=(255, 255, 255, 10))   # grid
    tg = it.get('tag') or it.get('city', ''); fz = F(260); tw = o.textlength(tg, font=fz)
    o.text((W - (tw + W) * min(1, p / 8) + W * 0.1, 640), tg, font=fz, fill=(255, 255, 255, 26))   # big faded category word
    im.paste(ov, (0, 0), ov); return im
def wrap(d, txt, f, maxw):
    out, ln = [], ''
    for w in txt.split():
        if d.textlength((ln + ' ' + w).strip(), font=f) > maxw and ln: out.append(ln); ln = w
        else: ln = (ln + ' ' + w).strip()
    return out + [ln] if ln else out
tick = '   •   '.join([f"{it['city']}: {it['headline']}" for it in items]) + '   •   '
BG = Image.new('RGB', (W, H), (8, 16, 44))
os.makedirs('/tmp/n2f', exist_ok=True)
for fi in range(N):
    t = fi / FPS; im = BG.copy(); d = ImageDraw.Draw(im)
    sg = [s for s in segs if s['t0'] <= t < s['t1']]; sg = sg[0] if sg else segs[-1]; p = t - sg['t0']; L = sg['t1'] - sg['t0']
    if sg['kind'] == 'story':
        k = sg['k']; it = sg['it']
        if NO_IMG: pic = motion_bg(k, it, p, t)
        else:
            src = IMG.get(k) or grad_img(k)
            z = 1.0 + 0.10 * p / max(1, L); dx = (k % 2 * 2 - 1) * 40 * p / max(1, L)   # Ken Burns
            cw, ch_ = int(W / z), int(1250 / z); x0 = int((src.width - cw) / 2 + dx); y0 = int((src.height - ch_) / 2)
            pic = src.crop((max(0, x0), max(0, y0), max(0, x0) + cw, max(0, y0) + ch_)).resize((W, 1250))
        im.paste(pic, (0, 180)); ImageDraw.Draw(im).rectangle([0, 1430, W, 1700], fill=NAVY)
        sh = Image.new('RGBA', (W, 520), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for i in range(520): sd.line([(0, i), (W, i)], fill=(5, 10, 30, int(235 * (i / 520) ** 1.4)))
        im.paste(sh, (0, 910), sh); d = ImageDraw.Draw(im)
        # city pin + tag slide in
        e = ease(p / 0.45); cx = -500 + 540 * e; f = F(54); cw2 = d.textlength('📍' if False else it['city'], font=f)
        d.rounded_rectangle([cx, 220, cx + cw2 + 60, 300], radius=40, fill=RED); d.text((cx + 30, 228), it['city'], font=f, fill=(255, 255, 255))
        tg = it.get('tag', ''); ft = F(40); tw = d.textlength(tg, font=ft); tx = W + 20 - (tw + 80) * ease((p - 0.15) / 0.45)
        d.rounded_rectangle([tx, 230, tx + tw + 50, 292], radius=31, fill=GOLD); d.text((tx + 25, 236), tg, font=ft, fill=NAVY)
        # headline box rises
        e2 = ease((p - 0.25) / 0.5); hy = 1210 + (1 - e2) * 300; fh = F(64); hl = wrap(d, it['headline'], fh, 940)
        bh = 40 + 84 * len(hl); d.rounded_rectangle([40, hy - bh, W - 40, hy], radius=28, fill=(255, 255, 255)); d.rectangle([40, hy - bh, 58, hy], fill=RED)
        for i, ln in enumerate(hl): d.text((85, hy - bh + 18 + i * 84), ln, font=fh, fill=NAVY)
        # spoken text appears in 2 halves (subtitle feel)
        tl = WORDS.get(k, {}).get('tl') or [(w, sg['t0']) for w in it['text'].split()]
        cur = max([i for i, (w, tw0) in enumerate(tl) if tw0 <= t] or [0]); ch0 = (cur // 6) * 6; chunk = tl[ch0:ch0 + 6]   # 6-word chunks, spoken word highlighted
        fsb = F(54); lines, ln, lw0 = [], [], 0
        for i, (w, _) in enumerate(chunk):
            ww = d.textlength(w + ' ', font=fsb)
            if lw0 + ww > 980 and ln: lines.append(ln); ln, lw0 = [], 0
            ln.append((ch0 + i, w)); lw0 += ww
        if ln: lines.append(ln)
        yy = 1468
        for ln in lines[:2]:
            tw_ = sum(d.textlength(w + ' ', font=fsb) for _, w in ln); xx = (W - tw_) / 2
            for gi, w in ln:
                kw = SC.pop_for(w); col = GOLD if gi == cur else ((255, 120, 120) if kw else (255, 255, 255))
                d.text((xx, yy), w, font=fsb, fill=col); xx += d.textlength(w + ' ', font=fsb)
            yy += 78
        d.text((W - 140, 1370), f"{k + 1}/{len(items)}", font=F(40), fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
        if p < 0.18: ov = Image.new('RGB', (W, H), (255, 255, 255)); im = Image.blend(im, ov, 1 - p / 0.18); d = ImageDraw.Draw(im)   # flash transition
    else:
        g = Image.new('RGB', (W, H), 'white'); gd = ImageDraw.Draw(g)
        for i in range(0, H, 3): gd.line([(0, i), (W, i)], fill=(255 - int(18 * i / H), 255 - int(12 * i / H), 255))
        gd.polygon([(0, 1500), (W, 1350), (W, H), (0, H)], fill=NAVY); gd.polygon([(0, 1560), (W, 1410), (W, 1450), (0, 1600)], fill=RED)
        im = g; d = ImageDraw.Draw(im); s = back(p / 0.6); lb = Image.open(LOGO).convert('RGB'); lw = int(880 * s)
        if lw > 10: l = lb.resize((lw, int(lb.height * lw / lb.width))); im.paste(l, ((W - lw) // 2, 330))
        if sg['kind'] == 'intro':
            for i, (txt, sz, col, ty) in enumerate([('आज की बड़ी खबरें', 92, RED, 830), (S.get('date_hi', ''), 60, NAVY, 950)]):
                k2 = back((p - 0.5 - i * 0.25) / 0.4); f = F(sz * k2); tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, ty), txt, font=f, fill=col)
            for i, ln in enumerate(wrap(d, REGION, F(44, False), 900)): k2 = ease((p - 1.2) / 0.4); f = F(44 * k2, False); tw = d.textlength(ln, font=f); d.text(((W - tw) / 2, 1080 + i * 62), ln, font=f, fill=NAVY)
        else:
            for i, (txt, sz, col, ty) in enumerate([('फॉलो करें', 96, RED, 830), ('रोज़ सुबह 8 बजे', 72, NAVY, 960), ('कमेंट में अपने शहर का नाम लिखें', 46, NAVY, 1070)]):
                k2 = back((p - 0.3 - i * 0.3) / 0.4); f = F(sz * k2, i < 2); tw = d.textlength(txt, font=f); d.text(((W - tw) / 2, ty), txt, font=f, fill=col)
    # persistent chrome: logo bar + ticker
    if sg['kind'] == 'story':
        d.rectangle([0, 0, W, 180], fill=(255, 255, 255)); im.paste(LG, (30, 15)); d.rectangle([0, 172, W, 180], fill=RED)
        lv = 'LIVE' if int(t * 2) % 2 else ''; d.rounded_rectangle([W - 190, 55, W - 40, 120], radius=14, fill=RED); d.text((W - 160, 62), 'NEWS', font=F(40), fill=(255, 255, 255))
    d.rectangle([0, 1700, W, 1790], fill=RED); tf = F(40, False); tw = max(1, d.textlength(tick, font=tf)); tim = Image.new('RGB', (W - 240, 90), RED); td = ImageDraw.Draw(tim)
    td.text((-((t * 150) % tw), 18), tick + tick, font=tf, fill=(255, 255, 255)); im.paste(tim, (240, 1700)); d.rectangle([0, 1700, 240, 1790], fill=(255, 255, 255)); d.text((20, 1716), 'BREAKING', font=F(40), fill=RED)
    im.save(f'/tmp/n2f/f{fi:05d}.jpg', quality=88)
# ---- audio: voices + code-made news bed + whoosh per story + sting
mix = np.zeros(int(DUR * SR) + SR, np.float32)
for s in segs:
    for t0, a in s['aud']: i = int(t0 * SR); mix[i:i + len(a)] += a
tt = np.arange(len(mix)) / SR; mix += 0.022 * (np.sin(2 * np.pi * 110 * tt) + 0.6 * np.sin(2 * np.pi * 164.8 * tt) + 0.4 * np.sin(2 * np.pi * 220 * tt)) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 4))
for k in range(int(DUR / 0.5)):
    i = int(k * 0.5 * SR); n = int(0.12 * SR); x = np.arange(n) / SR; mix[i:i + n] += (0.05 * np.sin(2 * np.pi * (80 - 200 * x) * x) * np.exp(-x * 30))[:len(mix) - i]
rng = np.random.default_rng(3)
for s in segs:
    if s['kind'] != 'story': continue
    i = int(max(0, s['t0'] - 0.15) * SR); n = int(0.5 * SR); x = np.arange(n) / SR; noise = rng.standard_normal(n).astype(np.float32)
    mix[i:i + n] += (0.12 * noise * np.sin(np.pi * x / 0.5) ** 2)[:len(mix) - i]   # whoosh
n = int(1.2 * SR); x = np.arange(n) / SR; mix[:n] += 0.2 * np.sin(2 * np.pi * (300 + 900 * x) * x) * np.exp(-x * 3) * np.minimum(1, x * 50)
mix = mix[:int(DUR * SR)]; mix = np.clip(mix / np.abs(mix).max() * 0.95, -1, 1); mix.astype(np.float32).tofile('/tmp/n2a.raw')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', '/tmp/n2f/f%05d.jpg', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '/tmp/n2a.raw', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], check=True)
json.dump({'duration': round(DUR, 2)}, open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'meta.json'), 'w')); print('ok', round(DUR, 1))
