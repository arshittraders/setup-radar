# Tiklu Tashan — "Dadi ka gym" : set + characters (numpy + PIL), 720x1280
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from draw import W, H, S, OUT, ease, noise_tex, vgrad, _e, _l, _p, _a

FONTP = '/home/claude/setup-radar/toon/fonts/baloo-2-devanagari-800-normal.woff2'
LATP = '/home/claude/setup-radar/toon/fonts/baloo-2-latin-800-normal.woff2'
F = lambda n: ImageFont.truetype(FONTP, n)
FL = lambda n: ImageFont.truetype(LATP, n)
SKIN, SKIN_D = (220, 160, 116), (185, 127, 82)
HAIR = (36, 23, 15)
CAP, CAP_D, STRAP = (50, 155, 70), (32, 120, 50), (242, 194, 48)
STRIPE_R, STRIPE_W = (224, 71, 63), (250, 244, 236)
DENIM, SHOE = (59, 111, 182), (246, 196, 60)
D_SKIN = (204, 150, 110)
SAREE_W, SAREE_B = (246, 244, 236), (40, 140, 80)

def room():
    img = vgrad(H, W, [(0, (250, 224, 186)), (0.66, (240, 206, 160)), (0.66, (196, 170, 140)), (1, (160, 136, 110))])
    tex = noise_tex(H, W, 3, 9); yy = np.arange(H)[:, None]
    img = img * np.where((yy >= 0.66 * H)[..., None], 0.92 + 0.14 * tex[..., None], 0.97 + 0.05 * tex[..., None])
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pil)
    for k in range(8):  # floor tiles
        y = 0.66 * H + k * 60 + k * k * 2
        d.line([(0, y), (W, y)], fill=(150, 126, 100), width=2)
    for k in range(-6, 14):
        d.line([(360 + k * 40, 0.66 * H), (360 + k * 140, H)], fill=(150, 126, 100), width=2)
    d.rectangle([0, 0.66 * H - 16, W, 0.66 * H], fill=(150, 104, 70))
    # window with grill
    d.rectangle([60, 300, 260, 560], fill=(140, 96, 60)); d.rectangle([74, 314, 246, 546], fill=(160, 214, 240))
    for k in range(1, 5): d.line([(74 + k * 34, 314), (74 + k * 34, 546)], fill=(90, 70, 60), width=4)
    d.line([(74, 430), (246, 430)], fill=(90, 70, 60), width=4)
    # calendar + photo frame
    d.rectangle([330, 300, 420, 420], fill='white', outline=(120, 90, 60), width=4); d.rectangle([330, 300, 420, 330], fill=(220, 60, 60))
    for r in range(3):
        for c in range(4): d.rectangle([340 + c * 20, 342 + r * 24, 352 + c * 20, 354 + r * 24], fill=(180, 180, 180))
    d.rectangle([470, 280, 590, 400], fill=(150, 104, 70)); d.rectangle([482, 292, 578, 388], fill=(240, 220, 180))
    d.ellipse([510, 310, 550, 350], fill=(200, 150, 110)); d.ellipse([500, 340, 560, 390], fill=(246, 244, 236))
    # staircase to the roof (right)
    for k in range(8):
        x0 = 560 + k * 22; y0 = 0.66 * H - k * 46
        d.rectangle([x0, y0 - 46, W, y0], fill=(206, 180, 150), outline=(150, 120, 96), width=3)
    # channel tag
    d.rounded_rectangle([210, 60, 510, 112], 26, fill=(224, 71, 63), outline=(140, 30, 30), width=3)
    d.text((360, 84), 'टिकलू टशन', font=F(34), fill='white', anchor='mm')
    return np.asarray(pil, np.float32)

def cylinder(d, x, y, k=1.0, ang=0.0):
    """LPG cylinder, (x,y) = base centre."""
    w, h = 62 * k, 200 * k
    c, s = math.cos(ang), math.sin(ang)
    R = lambda px, py: (x + px * c - py * s, y + px * s + py * c)
    body = [R(-w, 0), R(w, 0), R(w, -h), R(w * 0.75, -h - 26 * k), R(-w * 0.75, -h - 26 * k), R(-w, -h)]
    _p(d, body, fill=(208, 40, 44), outline=OUT, width=int(5 * k * S))
    _p(d, [R(-w + 10 * k, -12 * k), R(-w + 24 * k, -12 * k), R(-w + 24 * k, -h + 10 * k), R(-w + 10 * k, -h + 10 * k)], fill=(236, 96, 90))
    _p(d, [R(-w, -50 * k), R(w, -50 * k), R(w, -60 * k), R(-w, -60 * k)], fill=(150, 20, 26))
    # valve + guard ring
    _p(d, [R(-14 * k, -h - 26 * k), R(14 * k, -h - 26 * k), R(14 * k, -h - 50 * k), R(-14 * k, -h - 50 * k)], fill=(170, 170, 170), outline=OUT, width=int(4 * k * S))
    _p(d, [R(-40 * k, -h - 44 * k), R(40 * k, -h - 44 * k), R(40 * k, -h - 70 * k), R(-40 * k, -h - 70 * k)], fill=None, outline=OUT, width=int(6 * k * S))
    cx, cy = R(0, -h * 0.55)
    d.text((cx * S, cy * S), 'LPG', font=FL(int(34 * k * S)), fill='white', anchor='mm')
    return R(0, -h - 60 * k)

def tiklu(d, x, y, mood='smug', pose='stand', t=0.0, k=1.0, talk=0.0, red=0.0, sit=False):
    """(x,y) = feet centre."""
    ow = int(5 * k * S)
    knee = 0.0
    if pose == 'lift': knee = 1.0
    hip = y - (150 - 50 * knee) * k
    if sit: hip = y - 40 * k
    # legs
    for sx in (-1, 1):
        if sit:
            kx, ky = x + sx * 70 * k, y - 60 * k; fx, fy = x + sx * 110 * k, y - 8 * k
        else:
            kx, ky = x + sx * (30 + 40 * knee) * k, (hip + y) / 2 + 10 * k; fx, fy = x + sx * (30 + 20 * knee) * k, y - 18 * k
        for wdt, col in ((24, OUT), (16, SKIN)):
            _l(d, [(x + sx * 22 * k, hip + 30 * k), (kx, ky), (fx, fy)], fill=col, width=int(wdt * k * S), joint='curve')
        _p(d, [(fx - 30 * k, fy - 12 * k), (fx + 30 * k, fy - 12 * k), (fx + 34 * k, fy + 12 * k), (fx - 30 * k, fy + 12 * k)], fill=SHOE, outline=OUT, width=ow)
        _l(d, [(fx - 30 * k, fy + 8 * k), (fx + 34 * k, fy + 8 * k)], fill='white', width=int(5 * k * S))
    # shorts
    _p(d, [(x - 58 * k, hip - 10 * k), (x + 58 * k, hip - 10 * k), (x + 62 * k, hip + 50 * k), (x + 6 * k, hip + 50 * k), (x, hip + 24 * k), (x - 6 * k, hip + 50 * k), (x - 62 * k, hip + 50 * k)], fill=DENIM, outline=OUT, width=ow)
    for kk in range(10): _e(d, x - 54 * k + kk * 12 * k, hip + 44 * k, 2.5 * k, 2 * k, fill=(170, 200, 240))
    # torso (striped tee)
    top = hip - 140 * k
    lean = 0
    tl, tr = (x - 56 * k + lean, top), (x + 56 * k + lean, top)
    _p(d, [tl, tr, (x + 60 * k, hip), (x - 60 * k, hip)], fill=STRIPE_W, outline=OUT, width=ow)
    for kk in range(4):
        yy = top + 16 * k + kk * 32 * k
        _p(d, [(x - 58 * k, yy), (x + 58 * k, yy), (x + 59 * k, yy + 15 * k), (x - 59 * k, yy + 15 * k)], fill=STRIPE_R)
    _p(d, [tl, tr, (x + 60 * k, hip), (x - 60 * k, hip)], outline=OUT, width=ow)
    # arms
    shl, shr = (x - 54 * k, top + 18 * k), (x + 54 * k, top + 18 * k)
    if pose == 'flex':
        arms = [(shl, (x - 150 * k, top + 4 * k), (x - 150 * k, top - 80 * k)), (shr, (x + 150 * k, top + 4 * k), (x + 150 * k, top - 80 * k))]
    elif pose == 'lift':
        arms = [(shl, (x - 70 * k, top + 70 * k), (x - 46 * k, hip + 40 * k)), (shr, (x + 70 * k, top + 70 * k), (x + 46 * k, hip + 40 * k))]
    elif pose == 'sheep':
        arms = [(shl, (x - 80 * k, top + 80 * k), (x - 70 * k, hip)), (shr, (x + 110 * k, top - 20 * k), (x + 70 * k, top - 150 * k))]
    elif pose == 'sitshock':
        arms = [(shl, (x - 90 * k, top + 60 * k), (x - 130 * k, hip + 10 * k)), (shr, (x + 90 * k, top + 60 * k), (x + 130 * k, hip + 10 * k))]
    else:
        arms = [(shl, (x - 74 * k, top + 70 * k), (x - 70 * k, hip)), (shr, (x + 74 * k, top + 70 * k), (x + 70 * k, hip))]
    for a, b, c in arms:
        for wdt, col in ((24, OUT), (16, SKIN)): _l(d, [a, b, c], fill=col, width=int(wdt * k * S), joint='curve')
        _e(d, a[0] + (b[0] - a[0]) * 0.3, a[1] + (b[1] - a[1]) * 0.3, 18 * k, 18 * k, fill=STRIPE_R, outline=OUT, width=ow)
        _e(d, c[0], c[1], 15 * k, 15 * k, fill=SKIN, outline=OUT, width=ow)
        if pose == 'flex':  # the famous tiny 'dole'
            bx, by = (a[0] + b[0]) / 2 + (b[0] - a[0]) * 0.1, (b[1] + c[1]) / 2 + 10 * k
            _e(d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 10 * k * (1 + 0.6 * red), 13 * k, (9 + 6 * red) * k, fill=SKIN, outline=OUT, width=int(3 * k * S))
    # head
    hx, hy = x, top - 116 * k
    if pose == 'lift': hy += 10 * k
    skin = tuple(int(c_ * (1 - red) + r_ * red) for c_, r_ in zip(SKIN, (230, 80, 70)))
    for sx in (-1, 1): _e(d, hx + sx * 106 * k, hy + 10 * k, 18 * k, 26 * k, fill=skin, outline=OUT, width=ow)
    _e(d, hx, hy, 108 * k, 118 * k, fill=skin, outline=OUT, width=ow)
    # spiky hair + backward cap
    spikes = [(hx - 112 * k, hy - 20 * k)]
    for kk in range(9):
        u = kk / 8
        spikes += [(hx - 100 * k + u * 200 * k, hy - 74 * k + (14 * k if kk % 2 else 0) + 20 * k * abs(u - 0.5)), ]
    spikes += [(hx + 112 * k, hy - 20 * k), (hx + 100 * k, hy - 110 * k), (hx - 100 * k, hy - 110 * k)]
    _p(d, spikes, fill=HAIR)
    _p(d, [(hx + 70 * k, hy - 112 * k), (hx + 180 * k, hy - 98 * k), (hx + 170 * k, hy - 76 * k), (hx + 84 * k, hy - 84 * k)], fill=CAP_D, outline=OUT, width=ow)
    d.chord([(hx - 112 * k) * S, (hy - 186 * k) * S, (hx + 112 * k) * S, (hy - 30 * k) * S], 180, 360, fill=CAP, outline=OUT, width=ow)
    _e(d, hx, hy - 186 * k + 4 * k, 8 * k, 6 * k, fill=CAP_D)
    _p(d, [(hx - 40 * k, hy - 132 * k), (hx + 40 * k, hy - 132 * k), (hx + 40 * k, hy - 116 * k), (hx - 40 * k, hy - 116 * k)], fill=STRAP, outline=(160, 120, 20), width=int(3 * k * S))
    # freckles
    for fx, fy in ((-58, 34), (-46, 44), (-66, 46), (58, 34), (46, 44), (66, 46)): _e(d, hx + fx * k, hy + fy * k, 3 * k, 3 * k, fill=(185, 120, 80))
    ey = hy - 10 * k
    if mood == 'strain':
        for sx in (-1, 1):
            _l(d, [(hx + sx * 50 * k, ey - 12 * k), (hx + sx * 24 * k, ey), (hx + sx * 50 * k, ey + 12 * k)], fill=OUT, width=int(6 * k * S))
        _p(d, [(hx - 34 * k, hy + 44 * k), (hx + 34 * k, hy + 44 * k), (hx + 30 * k, hy + 66 * k), (hx - 30 * k, hy + 66 * k)], fill='white', outline=OUT, width=ow)
        for kk in range(1, 6): _l(d, [(hx - 34 * k + kk * 11.3 * k, hy + 44 * k), (hx - 32 * k + kk * 11 * k, hy + 66 * k)], fill=OUT, width=int(2 * k * S))
        _l(d, [(hx - 34 * k, hy + 55 * k), (hx + 34 * k, hy + 55 * k)], fill=OUT, width=int(2 * k * S))
        # sweat drops
        for kk, (sx_, sy_) in enumerate([(-96, -60), (100, -40), (-104, 10)]):
            dy = ((t * 2 + kk * 0.33) % 1) * 40 * k
            _p(d, [(hx + sx_ * k, hy + sy_ * k + dy - 14 * k), (hx + sx_ * k + 8 * k, hy + sy_ * k + dy), (hx + sx_ * k - 8 * k, hy + sy_ * k + dy)], fill=(140, 200, 245))
            _e(d, hx + sx_ * k, hy + sy_ * k + dy + 2 * k, 8 * k, 8 * k, fill=(140, 200, 245))
        return
    er = 22 if mood == 'shock' else 18
    for sx in (-1, 1):
        _e(d, hx + sx * 32 * k, ey, er * 0.88 * k, er * k, fill='white', outline=OUT, width=int(4 * k * S))
        px = {'smug': 4, 'sheep': -6}.get(mood, 0) * k
        pr = 6 if mood == 'shock' else 9
        _e(d, hx + sx * 32 * k + px, ey + 3 * k, pr * k, pr * k, fill=(42, 26, 18)); _e(d, hx + sx * 32 * k + px + 3 * k, ey - 1 * k, 3 * k, 3 * k, fill='white')
        if mood == 'smug':   _l(d, [(hx + sx * 14 * k, ey - 30 * k), (hx + sx * 50 * k, ey - 24 * k)], fill=HAIR, width=int(8 * k * S))
        elif mood == 'shock': _a(d, hx + sx * 32 * k, ey - 34 * k, 18 * k, 10 * k, 200, 340, fill=HAIR, width=int(7 * k * S))
        elif mood == 'sheep': _l(d, [(hx + sx * 16 * k, ey - 38 * k), (hx + sx * 50 * k, ey - 26 * k)], fill=HAIR, width=int(7 * k * S))
    _a(d, hx + 4 * k, hy + 14 * k, 6 * k, 10 * k, 270, 90, fill=SKIN_D, width=int(4 * k * S))
    my = hy + 56 * k
    if talk > 0.15 or mood == 'shock':
        _e(d, hx, my, 22 * k, (8 + 24 * max(talk, 0.7 if mood == 'shock' else 0)) * k, fill=(130, 30, 40), outline=OUT, width=ow)
    elif mood == 'smug':
        _a(d, hx + 10 * k, my - 18 * k, 30 * k, 18 * k, 20, 150, fill=OUT, width=int(6 * k * S))
    elif mood == 'sheep':
        _a(d, hx, my - 14 * k, 26 * k, 16 * k, 20, 160, fill=OUT, width=int(6 * k * S))
        for sx in (-1, 1): _e(d, hx + sx * 60 * k, hy + 30 * k, 16 * k, 8 * k, fill=(240, 130, 130))
    else:
        _a(d, hx, my - 14 * k, 26 * k, 16 * k, 20, 160, fill=OUT, width=int(6 * k * S))

def dadi(d, x, y, mood='flat', pose='stand', t=0.0, k=1.0, talk=0.0, flip=False):
    """Small hunched grandma; (x,y) = hem centre. pose: stand / point / carry (cylinder on shoulder, drawn by caller)."""
    ow = int(5 * k * S); fx = -1 if flip else 1
    top = y - 330 * k
    # saree
    _p(d, [(x - 60 * k, top + 60 * k), (x + 60 * k, top + 60 * k), (x + 96 * k, y), (x - 96 * k, y)], fill=SAREE_W, outline=OUT, width=ow)
    _p(d, [(x - 92 * k, y - 22 * k), (x + 92 * k, y - 22 * k), (x + 96 * k, y), (x - 96 * k, y)], fill=SAREE_B)
    _l(d, [(x - fx * 60 * k, top + 60 * k), (x + fx * 70 * k, top + 200 * k)], fill=SAREE_B, width=int(10 * k * S))
    # arms
    shl, shr = (x - 56 * k, top + 74 * k), (x + 56 * k, top + 74 * k)
    if pose == 'point':
        hs = [(shl, (x - 70 * k, top + 190 * k)), (shr, (x + fx * 170 * k, top + 110 * k))]
    elif pose == 'carry':
        hs = [(shl, (x - 70 * k, top + 190 * k)), (shr, (x + fx * 110 * k, top - 10 * k))]
    elif pose == 'hip':
        hs = [(shl, (x - 80 * k, top + 150 * k)), (shr, (x + 80 * k, top + 150 * k))]
    else:
        hs = [(shl, (x - 70 * k, top + 190 * k)), (shr, (x + 70 * k, top + 190 * k))]
    for a, c in hs:
        for wdt, col in ((22, OUT), (14, D_SKIN)): _l(d, [a, c], fill=col, width=int(wdt * k * S))
        _e(d, c[0], c[1], 13 * k, 13 * k, fill=D_SKIN, outline=OUT, width=ow)
    if pose in ('stand', 'point'):  # walking stick
        sx_, sy_ = hs[0][1]
        _l(d, [(sx_, sy_), (sx_ - 10 * k, y)], fill=OUT, width=int(11 * k * S)); _l(d, [(sx_, sy_), (sx_ - 10 * k, y)], fill=(150, 100, 50), width=int(6 * k * S))
        _a(d, sx_ + 10 * k, sy_, 12 * k, 12 * k, 180, 360, fill=(150, 100, 50), width=int(6 * k * S))
    # head (white hair bun)
    hx, hy = x + fx * 10 * k, top - 30 * k
    _e(d, hx - fx * 40 * k, hy - 50 * k, 30 * k, 26 * k, fill=(236, 236, 236), outline=OUT, width=ow)
    _e(d, hx, hy, 70 * k, 72 * k, fill=D_SKIN, outline=OUT, width=ow)
    d.chord([(hx - 72 * k) * S, (hy - 76 * k) * S, (hx + 72 * k) * S, (hy + 6 * k) * S], 180, 360, fill=(236, 236, 236), outline=OUT, width=ow)
    for kk in range(3): _a(d, hx, hy + 10 * k + kk * 8 * k, 50 * k, 10 * k, 200, 250, fill=(170, 120, 90), width=int(2 * k * S))
    ey = hy + 6 * k
    for sx in (-1, 1):
        ex = hx + sx * 26 * k
        if mood == 'flat':
            _e(d, ex, ey, 12 * k, 11 * k, fill='white', outline=OUT, width=int(3 * k * S)); _e(d, ex, ey + 2 * k, 5 * k, 5 * k, fill=OUT)
            _l(d, [(ex - 13 * k, ey - 3 * k), (ex + 13 * k, ey - 3 * k)], fill=OUT, width=int(5 * k * S))   # heavy lid
        elif mood == 'smug':
            _a(d, ex, ey + 4 * k, 11 * k, 8 * k, 200, 340, fill=OUT, width=int(5 * k * S))
        else:
            _e(d, ex, ey, 12 * k, 12 * k, fill='white', outline=OUT, width=int(3 * k * S)); _e(d, ex, ey + 1 * k, 5 * k, 5 * k, fill=OUT)
        _e(d, ex, ey, 22 * k, 19 * k, outline=(60, 40, 30), width=int(4 * k * S))
        _l(d, [(ex - 14 * k, ey - 24 * k), (ex + 14 * k, ey - 22 * k - sx * fx * 3 * k)], fill=(200, 200, 200), width=int(5 * k * S))
    _e(d, hx, hy - 16 * k, 4 * k, 4 * k, fill=(200, 40, 40))
    my = hy + 42 * k
    if talk > 0.15:
        _e(d, hx, my, 14 * k, (6 + 16 * talk) * k, fill=(110, 30, 40), outline=OUT, width=ow)
    elif mood == 'smug':
        _a(d, hx, my - 10 * k, 20 * k, 12 * k, 20, 160, fill=OUT, width=int(5 * k * S))
    else:
        _l(d, [(hx - 14 * k, my), (hx + 14 * k, my + 3 * k)], fill=OUT, width=int(5 * k * S))
    return hs[1][1]

def lift_hands(d, x, ring_y, k=1.0):
    for sx in (-1, 1): _e(d, x + sx * 40 * k, ring_y, 15 * k, 15 * k, fill=SKIN, outline=OUT, width=int(5 * k * S))
