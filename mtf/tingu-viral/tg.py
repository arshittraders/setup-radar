# Tingu Ki Pathshala — "Madam viral" — make-the-film version. numpy + PIL, 720x1280.
import sys, os, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from draw import W, H, S, OUT, ease, noise_tex, vgrad, _e, _l, _p, _a

FONTP = os.environ.get('TGFONT', '/home/claude/setup-radar/toon/fonts/baloo-2-devanagari-800-normal.woff2')
F = lambda n: ImageFont.truetype(FONTP, n)
SR, FPS = 48000, 30

SKIN_T, SKIN_M = (226, 164, 110), (204, 142, 102)
RED, ORANGE, BLUE = (214, 44, 52), (247, 140, 36), (52, 96, 190)
SAREE, SAREE_D, GOLD = (150, 36, 92), (112, 24, 68), (240, 190, 60)

# ---------------- set ----------------
def room():
    img = vgrad(H, W, [(0, (252, 236, 206)), (0.62, (246, 222, 186)), (0.62, (150, 98, 58)), (1, (112, 70, 40))])
    tex = noise_tex(H, W, 4, 3)
    yy = np.arange(H)[:, None]
    floor = yy >= 0.62 * H
    img = img * np.where(floor[..., None], 0.9 + 0.18 * tex[..., None], 1.0)
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pil)
    for k in range(9):  # floor planks
        y = 0.62 * H + k * 58 + k * k * 3
        d.line([(0, y), (W, y)], fill=(96, 60, 34), width=3)
    d.rectangle([0, 0.62 * H - 14, W, 0.62 * H], fill=(120, 80, 46))  # skirting
    # blackboard
    d.rounded_rectangle([60, 120, 660, 470], 14, fill=(120, 80, 46))
    d.rounded_rectangle([78, 136, 642, 452], 8, fill=(38, 74, 58))
    for k in range(5):
        d.line([(110 + k * 90, 160), (240 + k * 90, 300)], fill=(52, 92, 72), width=10)
    d.text((360, 190), 'आज का पाठ', font=F(46), fill=(240, 240, 230), anchor='mm')
    d.text((360, 268), 'अनुशासन', font=F(70), fill=(255, 236, 120), anchor='mm')
    d.rectangle([560, 440, 600, 450], fill=(240, 240, 230))
    # window + clock
    d.rectangle([40, 560, 190, 720], fill=(120, 80, 46)); d.rectangle([52, 572, 178, 708], fill=(150, 210, 245))
    d.line([(115, 572), (115, 708)], fill=(120, 80, 46), width=8); d.line([(52, 640), (178, 640)], fill=(120, 80, 46), width=8)
    d.ellipse([560, 560, 650, 650], fill='white', outline=OUT, width=6)
    d.line([(605, 605), (605, 575)], fill=OUT, width=5); d.line([(605, 605), (628, 615)], fill=OUT, width=5)
    # channel tag
    d.rounded_rectangle([230, 40, 490, 92], 26, fill=(247, 140, 36), outline=(150, 70, 10), width=3)
    d.text((360, 64), 'टिंगू की पाठशाला', font=F(32), fill='white', anchor='mm')
    return np.asarray(pil, np.float32)

def desk(d, x, y):
    _p(d, [(x - 150, y), (x + 150, y), (x + 170, y + 30), (x - 170, y + 30)], fill=(176, 116, 62), outline=OUT, width=int(5 * S))
    _p(d, [(x - 170, y + 30), (x + 170, y + 30), (x + 170, y + 46), (x - 170, y + 46)], fill=(130, 82, 42), outline=OUT, width=int(5 * S))
    for sx in (-1, 1):
        _p(d, [(x + sx * 150 - 10, y + 46), (x + sx * 150 + 10, y + 46), (x + sx * 150 + 10, y + 230), (x + sx * 150 - 10, y + 230)], fill=(110, 70, 36), outline=OUT, width=int(4 * S))

def phone(d, x, y, k=1.0, ang=0.0, glow=False):
    w, h = 34 * k, 62 * k
    c, s_ = math.cos(ang), math.sin(ang)
    pts = [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in [(-w, -h), (w, -h), (w, h), (-w, h)]]
    _p(d, pts, fill=(30, 30, 36), outline=OUT, width=int(4 * S))
    pts2 = [(x + px * c - py * s_, y + px * s_ + py * c) for px, py in [(-w + 5 * k, -h + 9 * k), (w - 5 * k, -h + 9 * k), (w - 5 * k, h - 9 * k), (-w + 5 * k, h - 9 * k)]]
    _p(d, pts2, fill=(120, 200, 255) if glow else (70, 80, 110))

# ---------------- characters ----------------
def tingu(d, x, y, mood='giggle', pose='phone', t=0.0, k=1.0, talk=0.0):
    """(x,y) = feet centre on floor."""
    ow = int(5 * k * S)
    by = y - 170 * k     # waist
    # legs + shoes
    for sx in (-1, 1):
        _l(d, [(x + sx * 22 * k, by + 40 * k), (x + sx * 24 * k, y - 18 * k)], fill=OUT, width=int(26 * k * S))
        _l(d, [(x + sx * 22 * k, by + 40 * k), (x + sx * 24 * k, y - 18 * k)], fill=SKIN_T, width=int(18 * k * S))
        _e(d, x + sx * 30 * k, y - 10 * k, 30 * k, 14 * k, fill=RED, outline=OUT, width=ow)
        _l(d, [(x + sx * 30 * k - 24 * k, y - 4 * k), (x + sx * 30 * k + 24 * k, y - 4 * k)], fill='white', width=int(5 * k * S))
    # shorts
    _p(d, [(x - 52 * k, by - 6 * k), (x + 52 * k, by - 6 * k), (x + 58 * k, by + 56 * k), (x + 4 * k, by + 56 * k), (x, by + 30 * k), (x - 4 * k, by + 56 * k), (x - 58 * k, by + 56 * k)], fill=BLUE, outline=OUT, width=ow)
    # shirt
    sy = by - 120 * k
    _p(d, [(x - 48 * k, sy), (x + 48 * k, sy), (x + 60 * k, by + 4 * k), (x - 60 * k, by + 4 * k)], fill=ORANGE, outline=OUT, width=ow)
    _e(d, x, sy + 56 * k, 24 * k, 24 * k, fill=(255, 236, 200), outline=(200, 90, 10), width=int(4 * k * S))
    d.text((x * S, (sy + 56 * k) * S), 'T', font=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf', int(30 * k * S)), fill=(200, 90, 10), anchor='mm')
    # arms by pose
    sh_l, sh_r = (x - 46 * k, sy + 14 * k), (x + 46 * k, sy + 14 * k)
    if pose == 'phone':
        hl, hr = (x - 14 * k, sy + 62 * k), (x + 14 * k, sy + 62 * k); ph = (x, sy + 50 * k)
    elif pose == 'reach':
        hl, hr = (x - 14 * k, sy + 62 * k), (x + 70 * k, sy + 10 * k); ph = None
    elif pose == 'sad':
        hl, hr = (x - 62 * k, by + 10 * k), (x + 62 * k, by + 10 * k); ph = None
    elif pose == 'take':
        hl, hr = (x + 62 * k, by + 10 * k), (x - 90 * k, sy + 30 * k); ph = (x - 96 * k, sy + 20 * k)
    elif pose == 'film':
        hl, hr = (x - 70 * k, sy - 40 * k), (x - 130 * k, sy - 40 * k); ph = (x - 100 * k, sy - 60 * k)
    else:
        hl, hr = (x - 62 * k, by + 10 * k), (x + 62 * k, by + 10 * k); ph = None
    for sh, hd in ((sh_l, hl), (sh_r, hr)):
        _l(d, [sh, hd], fill=OUT, width=int(24 * k * S)); _l(d, [sh, hd], fill=ORANGE if pose not in ('film',) else ORANGE, width=int(16 * k * S))
        _e(d, hd[0], hd[1], 13 * k, 13 * k, fill=SKIN_T, outline=OUT, width=ow)
    if ph: phone(d, ph[0], ph[1], k=0.75 * k, glow=True, ang=0.0 if pose != 'film' else 0.0)
    # head
    hx, hy = x, sy - 92 * k
    if pose == 'phone': hy += 10 * k  # looking down
    for sx in (-1, 1):
        _e(d, hx + sx * 84 * k, hy + 10 * k, 18 * k, 22 * k, fill=SKIN_T, outline=OUT, width=ow)
    _e(d, hx, hy, 86 * k, 82 * k, fill=SKIN_T, outline=OUT, width=ow)
    # cap (backwards): dome + brim to the right
    _p(d, [(hx + 60 * k, hy - 48 * k), (hx + 150 * k, hy - 30 * k), (hx + 146 * k, hy - 16 * k), (hx + 70 * k, hy - 26 * k)], fill=(170, 30, 38), outline=OUT, width=ow)
    d.chord([(hx - 88 * k) * S, (hy - 96 * k) * S, (hx + 88 * k) * S, (hy + 30 * k) * S], 180, 360, fill=RED, outline=OUT, width=ow)
    _p(d, [(hx - 10 * k, hy - 86 * k), (hx - 2 * k, hy - 66 * k), (hx + 8 * k, hy - 84 * k), (hx + 14 * k, hy - 64 * k)], outline=OUT, fill=None, width=int(4 * k * S))
    # freckles
    for fx, fy in ((-44, 22), (-36, 30), (-52, 30), (44, 22), (36, 30), (52, 30)):
        _e(d, hx + fx * k, hy + fy * k, 2.5 * k, 2.5 * k, fill=(170, 100, 60))
    # eyes
    ey = hy + 2 * k
    if mood == 'wink':
        _e(d, hx - 26 * k, ey, 15 * k, 18 * k, fill='white', outline=OUT, width=int(4 * k * S)); _e(d, hx - 22 * k, ey + 2 * k, 7 * k, 8 * k, fill=OUT)
        _a(d, hx + 26 * k, ey + 4 * k, 14 * k, 9 * k, 200, 340, fill=OUT, width=int(5 * k * S))
    elif mood == 'giggle':
        for sx in (-1, 1): _a(d, hx + sx * 26 * k, ey + 6 * k, 13 * k, 10 * k, 200, 340, fill=OUT, width=int(5 * k * S))
    else:
        er = 20 if mood == 'shock' else 17
        look = {'phone': (0, 8), 'sad': (0, 6), 'smug': (6, 0)}.get(mood, (0, 0))
        for sx in (-1, 1):
            _e(d, hx + sx * 26 * k, ey, er * 0.85 * k, er * k, fill='white', outline=OUT, width=int(4 * k * S))
            _e(d, hx + sx * 26 * k + look[0] * k, ey + 2 * k + look[1] * k, 7 * k, 8 * k, fill=OUT)
            if mood == 'sad': _l(d, [(hx + sx * 14 * k, ey - 24 * k), (hx + sx * 40 * k, ey - 16 * k)], fill=OUT, width=int(5 * k * S))
            if mood == 'smug': _l(d, [(hx + sx * 12 * k, ey - 16 * k), (hx + sx * 40 * k, ey - 16 * k)], fill=OUT, width=int(5 * k * S))
    # mouth
    my = hy + 46 * k
    op = talk
    if mood in ('giggle', 'wink', 'smug') and op < 0.15:
        _a(d, hx + (6 * k if mood != 'giggle' else 0), my - 8 * k, 26 * k, 16 * k, 15, 165, fill=OUT, width=int(5 * k * S))
        _p(d, [(hx - 6 * k, my + 6 * k), (hx + 6 * k, my + 6 * k), (hx + 6 * k, my + 13 * k), (hx - 6 * k, my + 13 * k)], fill='white')
    elif mood == 'sad' and op < 0.15:
        _a(d, hx, my + 10 * k, 18 * k, 10 * k, 200, 340, fill=OUT, width=int(5 * k * S))
    else:
        mh = 6 + 22 * op
        _e(d, hx, my, 18 * k, mh * k, fill=(130, 30, 40), outline=OUT, width=ow)

def madam(d, x, y, mood='angry', pose='stand', t=0.0, k=1.0, talk=0.0, flip=False):
    """(x,y) = hem centre on floor."""
    ow = int(5 * k * S); fx = -1 if flip else 1
    top = y - 430 * k
    # saree body
    _p(d, [(x - 70 * k, top + 70 * k), (x + 70 * k, top + 70 * k), (x + 110 * k, y), (x - 110 * k, y)], fill=SAREE, outline=OUT, width=ow)
    _p(d, [(x - 104 * k, y - 26 * k), (x + 104 * k, y - 26 * k), (x + 110 * k, y), (x - 110 * k, y)], fill=GOLD)
    # pallu across chest
    _p(d, [(x + fx * 60 * k, top + 70 * k), (x + fx * 70 * k, top + 70 * k), (x - fx * 60 * k, top + 230 * k), (x - fx * 90 * k, top + 210 * k)], fill=SAREE_D, outline=OUT, width=int(4 * k * S))
    _l(d, [(x + fx * 70 * k, top + 70 * k), (x - fx * 70 * k, top + 222 * k)], fill=GOLD, width=int(6 * k * S))
    # arms
    sl, sr = (x - 64 * k, top + 84 * k), (x + 64 * k, top + 84 * k)
    if pose == 'stand':   hl, hr = (x - 84 * k, top + 230 * k), (x + 84 * k, top + 230 * k)
    elif pose == 'point': hl, hr = (x - 84 * k, top + 230 * k), (x + fx * 190 * k, top + 60 * k)
    elif pose == 'grab':  hl, hr = (x - 84 * k, top + 230 * k), (x + fx * 200 * k, top + 150 * k)
    elif pose == 'hold':  hl, hr = (x - 30 * k, top + 150 * k), (x + 30 * k, top + 150 * k)
    elif pose == 'hair':  hl, hr = (x - 84 * k, top + 230 * k), (x + 70 * k, top - 70 * k)
    elif pose == 'give':  hl, hr = (x - 84 * k, top + 230 * k), (x + fx * 170 * k, top + 170 * k)
    elif pose == 'model': hl, hr = (x - 60 * k, top + 190 * k), (x + 100 * k, top - 40 * k)
    for sh, hd in ((sl, hl), (sr, hr)):
        _l(d, [sh, hd], fill=OUT, width=int(24 * k * S)); _l(d, [sh, hd], fill=SKIN_M, width=int(16 * k * S))
        _e(d, hd[0], hd[1], 13 * k, 13 * k, fill=SKIN_M, outline=OUT, width=ow)
    if pose in ('stand', 'point', 'model'):  # pointer stick in left hand
        _l(d, [(hl[0], hl[1]), (hl[0] - 60 * k, hl[1] + 150 * k)], fill=OUT, width=int(10 * k * S)); _l(d, [(hl[0], hl[1]), (hl[0] - 60 * k, hl[1] + 150 * k)], fill=(170, 120, 60), width=int(5 * k * S))
    if pose in ('grab', 'give'): phone(d, hr[0], hr[1] - 6 * k, k=0.7 * k, glow=True)
    if pose == 'hold': phone(d, x, top + 130 * k, k=0.8 * k, glow=True)
    # blouse neck
    _e(d, x, top + 66 * k, 30 * k, 16 * k, fill=SKIN_M, outline=OUT, width=int(4 * k * S))
    # head
    hx, hy = x, top - 20 * k
    _e(d, hx, hy - 76 * k, 40 * k, 34 * k, fill=(30, 24, 26), outline=OUT, width=ow)   # bun
    _e(d, hx, hy, 74 * k, 78 * k, fill=SKIN_M, outline=OUT, width=ow)
    d.chord([(hx - 76 * k) * S, (hy - 82 * k) * S, (hx + 76 * k) * S, (hy + 10 * k) * S], 180, 360, fill=(30, 24, 26), outline=OUT, width=ow)
    _p(d, [(hx - 2 * k, hy - 80 * k), (hx + 4 * k, hy - 80 * k), (hx + 2 * k, hy - 40 * k)], fill=(200, 40, 40))  # sindoor line
    _e(d, hx, hy - 20 * k, 5 * k, 5 * k, fill=(210, 30, 40))  # bindi
    ey = hy + 6 * k
    # glasses + eyes
    for sx in (-1, 1):
        ex = hx + sx * 28 * k
        if mood == 'blush':
            _a(d, ex, ey + 4 * k, 12 * k, 9 * k, 200, 340, fill=OUT, width=int(5 * k * S))
        elif mood == 'wink' and sx == 1:
            _a(d, ex, ey + 4 * k, 12 * k, 9 * k, 200, 340, fill=OUT, width=int(5 * k * S))
        else:
            er = 17 if mood == 'shock' else 13
            _e(d, ex, ey, er * 0.85 * k, er * k, fill='white', outline=OUT, width=int(3 * k * S))
            pr = 4 if mood == 'shock' else 6
            dy = 8 if mood == 'read' else 0
            _e(d, ex, ey + dy * k, pr * k, pr * k, fill=OUT)
        _e(d, ex, ey, 24 * k, 21 * k, outline=(60, 40, 30), width=int(5 * k * S))
        # brows
        if mood == 'angry': _l(d, [(ex - sx * 20 * k, ey - 36 * k), (ex + sx * 14 * k, ey - 22 * k)], fill=OUT, width=int(7 * k * S))
        elif mood == 'shock': _a(d, ex, ey - 30 * k, 18 * k, 10 * k, 200, 340, fill=OUT, width=int(6 * k * S))
        else: _l(d, [(ex - 16 * k, ey - 30 * k), (ex + 16 * k, ey - 30 * k)], fill=OUT, width=int(5 * k * S))
    _l(d, [(hx - 4 * k, ey), (hx + 4 * k, ey)], fill=(60, 40, 30), width=int(5 * k * S))
    if mood in ('blush', 'wink'):
        for sx in (-1, 1): _e(d, hx + sx * 44 * k, hy + 34 * k, 16 * k, 9 * k, fill=(240, 120, 130))
    my = hy + 50 * k
    if talk > 0.15 or mood == 'shock':
        mh = 8 + 22 * max(talk, 0.6 if mood == 'shock' else 0)
        _e(d, hx, my, 16 * k if mood != 'angry' else 22 * k, mh * k, fill=(130, 30, 40), outline=OUT, width=ow)
    elif mood in ('blush', 'wink', 'read'):
        _a(d, hx, my - 8 * k, 22 * k, 14 * k, 15, 165, fill=OUT, width=int(5 * k * S))
    else:
        _l(d, [(hx - 18 * k, my + 4 * k), (hx + 18 * k, my - 2 * k)], fill=OUT, width=int(6 * k * S))
