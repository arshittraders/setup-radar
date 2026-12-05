# Painted village living room (warm bulb light) + family extras. numpy + PIL, 720x1280.
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from draw import W, H, S, OUT, noise_tex, _e, _l, _p, _a

FLOOR_Y = 720
BULB = (360, 92)

def _tex(seed, scale): return noise_tex(H, W, scale, seed)

def room2():
    rng = np.random.default_rng(21)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.zeros((H, W, 3), np.float32)
    # --- back wall: warm plaster with mottling
    t1, t2, t3 = _tex(1, 3), _tex(2, 18), _tex(3, 60)
    wall = np.array([236, 178, 112]) * (0.86 + 0.10 * t1[..., None] + 0.12 * t2[..., None] + 0.10 * t3[..., None])
    img[:] = wall
    # left side wall (darker, angled)
    side = xx < 70 + (yy - 120) * 0.02
    img = np.where(side[..., None], img * 0.72, img)
    # --- floor: packed earth, warm
    f1, f2 = _tex(4, 4), _tex(5, 30)
    floor = np.array([214, 138, 74]) * (0.82 + 0.12 * f1[..., None] + 0.14 * f2[..., None])
    img = np.where((yy >= FLOOR_Y)[..., None], floor, img)
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pil, 'RGBA')
    # skirting shadow
    d.rectangle([0, FLOOR_Y - 6, W, FLOOR_Y + 4], fill=(120, 66, 30, 200))
    # --- plaster damage: exposed bricks + cracks
    for (bx, by, bw, bh) in [(110, 470, 120, 70), (560, 200, 90, 60), (250, 590, 80, 46), (30, 300, 60, 90)]:
        d.rounded_rectangle([bx - 6, by - 6, bx + bw + 6, by + bh + 6], 10, fill=(190, 128, 80, 255))
        for r in range(int(bh // 16)):
            off = 0 if r % 2 else 14
            for c in range(-1, int(bw // 28) + 1):
                x0 = bx + c * 28 + off; y0 = by + r * 16
                if x0 + 24 < bx or x0 > bx + bw: continue
                col = (178 + rng.integers(-16, 16), 92 + rng.integers(-10, 10), 58)
                d.rectangle([max(bx, x0), y0 + 2, min(bx + bw, x0 + 24), y0 + 13], fill=col)
    for k in range(9):
        x, y = rng.uniform(60, 680), rng.uniform(140, 680); pts = [(x, y)]
        a = rng.uniform(0, 6.28)
        for s_ in range(rng.integers(5, 12)):
            a += rng.uniform(-0.8, 0.8); x += math.cos(a) * rng.uniform(8, 20); y += math.sin(a) * rng.uniform(8, 20); pts.append((x, y))
        d.line(pts, fill=(140, 86, 50, 200), width=2)
    # --- ceiling: wooden beams
    d.rectangle([0, 0, W, 120], fill=(110, 62, 30))
    for k in range(9):
        x0 = -40 + k * 100
        d.polygon([(x0, 0), (x0 + 60, 0), (x0 + 66, 120), (x0 + 10, 120)], fill=(150, 88, 42))
        d.line([(x0 + 10, 120), (x0 + 66, 120)], fill=(80, 40, 18), width=4)
        for g in range(4): d.line([(x0 + 14 + g * 12, 4), (x0 + 18 + g * 12, 116)], fill=(128, 72, 34), width=2)
    d.rectangle([0, 112, W, 136], fill=(96, 52, 24)); d.line([(0, 136), (W, 136)], fill=(60, 30, 12), width=3)
    # --- shelf with brass pots
    d.rectangle([140, 310, 330, 322], fill=(120, 70, 34)); d.polygon([(160, 322), (180, 322), (170, 350)], fill=(100, 56, 26)); d.polygon([(290, 322), (310, 322), (300, 350)], fill=(100, 56, 26))
    for (cx, w_, h_) in [(190, 34, 46), (240, 26, 34), (285, 30, 40)]:
        for r in range(int(w_), 0, -2):
            t = r / w_; col = (int(150 + 100 * (1 - t)), int(96 + 80 * (1 - t)), int(30 + 40 * (1 - t)))
            d.ellipse([cx - r, 310 - h_ * 0.5 - r * 0.8, cx + r, 310 - h_ * 0.5 + r * 0.8], fill=col)
        d.rectangle([cx - w_ * 0.45, 310 - h_ - 8, cx + w_ * 0.45, 310 - h_ + 2], fill=(170, 116, 40)); d.ellipse([cx - 6, 310 - h_ - 16, cx + 6, 310 - h_ - 6], fill=(200, 150, 60))
    # --- framed picture (generic palace silhouette)
    d.rectangle([60, 200, 150, 270], fill=(110, 64, 30)); d.rectangle([68, 208, 142, 262], fill=(250, 220, 170))
    d.ellipse([92, 222, 118, 248], fill=(236, 236, 230)); d.rectangle([84, 240, 126, 258], fill=(236, 236, 230))
    for mx in (78, 132): d.rectangle([mx - 2, 226, mx + 2, 258], fill=(236, 236, 230))
    # --- window with wooden shutters (right)
    d.rectangle([520, 250, 690, 470], fill=(96, 52, 24)); d.rectangle([534, 264, 676, 456], fill=(255, 214, 150))
    for k in range(5): d.line([(534 + k * 30, 264), (534 + k * 30, 456)], fill=(70, 50, 40), width=4)
    d.polygon([(520, 250), (470, 270), (470, 470), (520, 470)], fill=(140, 82, 40)); d.polygon([(690, 250), (720, 262), (720, 470), (690, 470)], fill=(140, 82, 40))
    for k in range(6): d.line([(476, 290 + k * 30), (516, 290 + k * 30)], fill=(100, 56, 26), width=3)
    # --- door on the far right (exit)
    d.rectangle([640, 480, 720, FLOOR_Y], fill=(80, 42, 18)); d.rectangle([652, 492, 720, FLOOR_Y], fill=(52, 28, 14))
    # --- old sofa with floral print (back wall)
    sofa = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sofa)
    sd.rounded_rectangle([300, 560, 640, 700], 40, fill=(190, 104, 46, 255)); sd.rounded_rectangle([280, 640, 660, 760], 30, fill=(176, 92, 40, 255))
    for ax in (280, 620): sd.rounded_rectangle([ax, 600, ax + 60, 770], 28, fill=(166, 86, 36, 255))
    for k in range(70):
        fx, fy = rng.uniform(290, 650), rng.uniform(570, 760)
        for p in range(5):
            a = p / 5 * 6.28; sd.ellipse([fx + math.cos(a) * 6 - 4, fy + math.sin(a) * 6 - 4, fx + math.cos(a) * 6 + 4, fy + math.sin(a) * 6 + 4], fill=(232, 176, 92, 200))
        sd.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(130, 50, 20, 230))
    sd.rectangle([300, 760, 640, 790], fill=(110, 56, 24, 255))
    for lx in (310, 620): sd.rectangle([lx, 790, lx + 14, 812], fill=(90, 44, 18, 255))
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).rectangle([0, 0, W, H], fill=255)
    pil.alpha_composite(sofa) if pil.mode == 'RGBA' else pil.paste(sofa, (0, 0), sofa)
    # --- carpet (perspective, ornamental)
    cp = Image.new('RGBA', (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cp)
    quad = [(40, 860), (680, 860), (740, 1230), (-20, 1230)]
    cd.polygon(quad, fill=(150, 46, 40, 255))
    def lerpq(u, v):
        top = (quad[0][0] + (quad[1][0] - quad[0][0]) * u, quad[0][1]); bot = (quad[3][0] + (quad[2][0] - quad[3][0]) * u, quad[3][1])
        return (top[0] + (bot[0] - top[0]) * v, top[1] + (bot[1] - top[1]) * v)
    for inset, col in [(0.03, (220, 170, 90)), (0.06, (40, 60, 110)), (0.09, (220, 170, 90))]:
        q = [lerpq(inset, inset), lerpq(1 - inset, inset), lerpq(1 - inset, 1 - inset), lerpq(inset, 1 - inset)]
        cd.polygon(q, outline=col + (255,), width=6)
    for i in range(6):
        for j in range(4):
            u = 0.17 + i * 0.133; v = 0.2 + j * 0.2
            c = lerpq(u, v); s_ = 16 + 14 * v
            cd.polygon([(c[0], c[1] - s_), (c[0] + s_ * 1.3, c[1]), (c[0], c[1] + s_), (c[0] - s_ * 1.3, c[1])], fill=(40, 60, 110, 255) if (i + j) % 2 else (220, 170, 90, 255))
            cd.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill=(240, 220, 180, 255))
    pil.paste(cp, (0, 0), cp)
    img = np.asarray(pil.convert('RGB'), np.float32)
    # --- warm bulb light: radial falloff + glow
    dist = np.sqrt((xx - BULB[0]) ** 2 + ((yy - BULB[1]) * 0.8) ** 2)
    light = 0.62 + 0.55 * np.exp(-dist / 520)
    img = img * light[..., None] * np.array([1.06, 0.98, 0.88])
    glow = np.exp(-dist / 70)[..., None] * np.array([255, 220, 140]) * 0.9
    img = img + glow
    # vignette
    v = 1 - 0.35 * (((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    img = img * v[..., None]
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(pil)
    # bulb + wire on top of the glow
    d.line([(360, 0), (360, 70)], fill=(30, 20, 10), width=3); d.rectangle([352, 66, 368, 78], fill=(80, 60, 40))
    d.ellipse([340, 74, 380, 114], fill=(255, 236, 170)); d.ellipse([350, 82, 370, 102], fill=(255, 252, 230))
    return np.asarray(pil, np.float32)

# ---------------- family extras ----------------
VEST, LUNGI = (246, 244, 238), (54, 92, 170)
def papa(d, x, y, state='read', t=0.0, k=0.62):
    """Papa sitting on the sofa reading the paper. (x,y)= seat point. state: read / peek / laugh"""
    ow = int(4 * k * S); SK = (206, 146, 100)
    # sitting: wide lap toward us, shins down to the floor
    _e(d, x, y + 20 * k, 92 * k, 40 * k, fill=LUNGI, outline=OUT, width=ow)
    for g in range(5): _l(d, [(x - 70 * k + g * 35 * k, y - 8 * k), (x - 70 * k + g * 35 * k, y + 52 * k)], fill=(40, 70, 140), width=int(3 * k * S))
    for sx in (-1, 1):
        _p(d, [(x + sx * 62 * k - 22 * k, y + 40 * k), (x + sx * 62 * k + 22 * k, y + 40 * k), (x + sx * 62 * k + 20 * k, y + 150 * k), (x + sx * 62 * k - 20 * k, y + 150 * k)], fill=LUNGI, outline=OUT, width=ow)
        _e(d, x + sx * 62 * k, y + 160 * k, 26 * k, 10 * k, fill=(90, 60, 40), outline=OUT, width=ow)
    # torso in vest
    _p(d, [(x - 62 * k, y - 170 * k), (x + 62 * k, y - 170 * k), (x + 66 * k, y + 10 * k), (x - 66 * k, y + 10 * k)], fill=VEST, outline=OUT, width=ow)
    hx, hy = x, y - 250 * k
    laugh_bob = 6 * k * abs(math.sin(t * 14)) if state == 'laugh' else 0
    # head
    _e(d, hx, hy - laugh_bob, 74 * k, 80 * k, fill=SK, outline=OUT, width=ow)
    d.chord([(hx - 78 * k) * S, (hy - 96 * k - laugh_bob) * S, (hx + 78 * k) * S, (hy - 10 * k - laugh_bob) * S], 180, 360, fill=(30, 20, 14), outline=OUT, width=ow)
    for c_ in range(6): _e(d, hx - 70 * k + c_ * 28 * k, hy - 70 * k - laugh_bob, 18 * k, 16 * k, fill=(30, 20, 14))
    ey = hy - 4 * k - laugh_bob
    if state == 'laugh':
        for sx in (-1, 1): _a(d, hx + sx * 26 * k, ey + 4 * k, 12 * k, 9 * k, 200, 340, fill=OUT, width=int(5 * k * S))
    else:
        er = 15 if state == 'peek' else 12
        for sx in (-1, 1):
            _e(d, hx + sx * 26 * k, ey, er * k, er * k, fill='white', outline=OUT, width=int(3 * k * S)); _e(d, hx + sx * 26 * k + 3 * k, ey + 2 * k, 5 * k, 5 * k, fill=OUT)
    _p(d, [(hx - 30 * k, ey + 30 * k), (hx + 30 * k, ey + 30 * k), (hx + 40 * k, ey + 44 * k), (hx - 40 * k, ey + 44 * k)], fill=(30, 20, 14))   # moustache
    if state == 'laugh': _e(d, hx, ey + 58 * k, 22 * k, 16 * k, fill=(120, 30, 40), outline=OUT, width=ow)
    # newspaper
    paper_y = {'read': ey + 30 * k, 'peek': ey + 74 * k, 'laugh': y - 60 * k}[state]
    pw, ph = 110 * k, 80 * k
    _p(d, [(hx - pw, paper_y - ph * 0.2), (hx + pw, paper_y - ph * 0.2), (hx + pw * 1.05, paper_y + ph), (hx - pw * 1.05, paper_y + ph)], fill=(236, 232, 218), outline=OUT, width=ow)
    _l(d, [(hx, paper_y - ph * 0.2), (hx, paper_y + ph)], fill=(160, 150, 140), width=int(3 * k * S))
    for r in range(5):
        for sx in (-1, 1):
            _l(d, [(hx + sx * 14 * k, paper_y + (r * 15) * k), (hx + sx * (pw - 12 * k), paper_y + (r * 15) * k)], fill=(120, 116, 110), width=int(3 * k * S))
    for sx in (-1, 1): _e(d, hx + sx * (pw + 4 * k), paper_y + ph * 0.4, 13 * k, 13 * k, fill=SK, outline=OUT, width=ow)

def sister(d, x, y, state='watch', t=0.0, k=0.62):
    """Little sister sitting cross-legged on the carpet. state: watch / gasp / giggle"""
    ow = int(4 * k * S); SK = (214, 156, 112)
    _e(d, x, y, 80 * k, 34 * k, fill=(240, 110, 160), outline=OUT, width=ow)   # frock spread
    _p(d, [(x - 48 * k, y - 120 * k), (x + 48 * k, y - 120 * k), (x + 70 * k, y), (x - 70 * k, y)], fill=(240, 110, 160), outline=OUT, width=ow)
    for g in range(6): _e(d, x - 50 * k + g * 20 * k, y - 60 * k + (g % 2) * 20 * k, 4 * k, 4 * k, fill='white')
    hx, hy = x, y - 190 * k
    bounce = 4 * k * abs(math.sin(t * 16)) if state == 'giggle' else 0
    for sx in (-1, 1):  # pigtails
        _e(d, hx + sx * 86 * k, hy + 10 * k - bounce, 22 * k, 34 * k, fill=(30, 20, 14), outline=OUT, width=ow)
        _e(d, hx + sx * 70 * k, hy - 16 * k - bounce, 8 * k, 8 * k, fill=(240, 60, 90))
    _e(d, hx, hy - bounce, 70 * k, 72 * k, fill=SK, outline=OUT, width=ow)
    d.chord([(hx - 72 * k) * S, (hy - 76 * k - bounce) * S, (hx + 72 * k) * S, (hy + 0 * k - bounce) * S], 180, 360, fill=(30, 20, 14), outline=OUT, width=ow)
    ey = hy + 4 * k - bounce
    if state == 'giggle':
        for sx in (-1, 1): _a(d, hx + sx * 24 * k, ey + 4 * k, 11 * k, 8 * k, 200, 340, fill=OUT, width=int(5 * k * S))
        _e(d, hx + 6 * k, ey + 44 * k, 14 * k, 12 * k, fill=SK, outline=OUT, width=ow)   # hand over mouth
    else:
        er = 15 if state == 'gasp' else 12
        for sx in (-1, 1):
            _e(d, hx + sx * 24 * k, ey, er * k, er * k, fill='white', outline=OUT, width=int(3 * k * S)); _e(d, hx + sx * 24 * k + 4 * k, ey + 2 * k, 6 * k, 6 * k, fill=OUT)
        if state == 'gasp': _e(d, hx, ey + 40 * k, 10 * k, 13 * k, fill=(120, 30, 40), outline=OUT, width=ow)
        else: _a(d, hx, ey + 28 * k, 16 * k, 10 * k, 20, 160, fill=OUT, width=int(5 * k * S))
    # toy bike beside her
    bx, by = x + 110 * k, y + 10 * k
    for sx in (-1, 1): _e(d, bx + sx * 34 * k, by, 18 * k, 18 * k, outline=OUT, width=int(5 * k * S))
    _p(d, [(bx - 34 * k, by), (bx - 6 * k, by - 30 * k), (bx + 30 * k, by - 26 * k), (bx + 34 * k, by)], fill=(220, 40, 40), outline=OUT, width=ow)
