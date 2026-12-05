# Paper-cut diorama: river at sunset, jamun tree, monkey & crocodile puppets.
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from paper import *

CAMMAX = 820
def cw(p): return int(W + CAMMAX * p + 260)

# palette (paper stock colours)
SKY_T, SKY_M, SKY_B = (52, 92, 120), (236, 150, 112), (252, 206, 140)
SUN = [(255, 236, 170), (255, 206, 110), (250, 170, 80)]
MTN = (176, 140, 170); HILL1 = (120, 136, 140); HILL2 = (86, 122, 98); HILL3 = (64, 104, 74)
BANKF = (110, 120, 70); WATER0 = (78, 132, 150); WATER1 = (58, 112, 136); WATER2 = (40, 88, 116); WATER3 = (28, 66, 94)
GRASS = (96, 140, 60); GRASS_D = (64, 104, 46); TRUNK = (110, 70, 44); LEAF = [(44, 96, 58), (62, 122, 66), (92, 150, 78)]

def ridge(xs, seed, base, amp, scal=1.0):
    r = np.random.default_rng(seed); y = np.full(len(xs), float(base))
    for k in range(4):
        f = r.uniform(0.003, 0.010) * (k + 1) * scal; ph = r.uniform(0, 6.28)
        y += amp / (k + 1) * np.sin(np.array(xs) * f + ph)
    return y

def scallop_poly(w, top_fn, bottom):
    xs = list(range(-20, w + 21, 6)); ys = [top_fn(x) for x in xs]
    return list(zip(xs, ys)) + [(w + 20, bottom), (-20, bottom)]

def build():
    L = []
    # 0 sky: 3 bands of paper + sun rings + clouds
    w = cw(0.05)
    yy = np.arange(H, dtype=np.float32)[:, None]
    t = np.clip(yy / 620, 0, 1)
    col = np.where(t < 0.5, np.array(SKY_T) + (np.array(SKY_M) - np.array(SKY_T)) * (t / 0.5),
                   np.array(SKY_M) + (np.array(SKY_B) - np.array(SKY_M)) * ((t - 0.5) / 0.5))
    sky = np.broadcast_to(col[:, None, :] if col.ndim == 2 else col, (H, w, 3)).copy() if False else np.repeat(col[:, None, :], w, axis=1)
    tex = 0.95 + 0.05 * noise(w, H, 2, 1) + 0.04 * noise(w, H, 60, 2) + 0.05 * fibres(w, H, 3)
    L.append(Layer(np.dstack([sky * tex[..., None], np.full((H, w), 255.0)]), 0.05, shadow=(0, 0), sha=0))
    # sun: stacked discs on its own plane
    w = cw(0.08)
    pcs = []
    for i, (r_, c) in enumerate(zip((150, 112, 78), SUN)):
        m = mask_from(lambda d, k, r_=r_: P(d, deckle(ell(470, 470, r_, r_, 80), 1.2, i), k), w, H)
        pcs.append(paper(m, c, 10 + i))
    L.append(Layer(stack(pcs, w, H, sh=(3, 5), shr=4, sha=0.25), 0.08, shadow=(4, 6), shr=8, sha=0.18))
    # clouds (two planes)
    for j, (p, yb, c) in enumerate([(0.12, 250, (250, 214, 200)), (0.18, 330, (246, 190, 170))]):
        w = cw(p); r = np.random.default_rng(40 + j)
        def dc(d, k, r=r, yb=yb, w=w):
            for n in range(5):
                cx = r.uniform(60, w - 60); cy = yb + r.uniform(-60, 60)
                for b in range(5):
                    P(d, ell(cx + (b - 2) * 34, cy - (0 if b in (0, 4) else 18 + 10 * (b == 2)), 34 + 6 * (b == 2), 26, 28), k)
                d.rectangle([(cx - 100) * k, cy * k, (cx + 100) * k, (cy + 24) * k], fill=255)
        L.append(Layer(paper(mask_from(dc, w, H), c, 50 + j), p, shadow=(6, 9), shr=6, sha=0.22))
    # hills: 4 planes, atmospheric
    for j, (p, base, amp, c, extra) in enumerate([(0.2, 575, 52, MTN, None), (0.32, 590, 60, HILL1, None),
                                                   (0.45, 640, 46, HILL2, 'temple'), (0.58, 690, 26, HILL3, 'trees')]):
        w = cw(p); xs = list(range(-20, w + 21, 6)); ys = ridge(xs, 60 + j, base, amp)
        def dh(d, k, xs=xs, ys=ys, extra=extra, w=w, base=base, j=j):
            P(d, deckle(list(zip(xs, ys)) + [(w + 20, H), (-20, H)], 1.0, j), k)
            r = np.random.default_rng(70 + j)
            if extra == 'trees':
                for n in range(26):
                    x = r.uniform(0, w); y = float(np.interp(x, xs, ys)) + 6; s = r.uniform(18, 34)
                    P(d, [(x - s * 0.5, y), (x, y - s * 1.7), (x + s * 0.5, y)], k)
            if extra == 'temple':
                x = 0.62 * w; y = float(np.interp(x, xs, ys)) + 4
                P(d, [(x - 30, y), (x - 30, y - 40), (x - 14, y - 60), (x, y - 96), (x + 14, y - 60), (x + 30, y - 40), (x + 30, y)], k)
                d.rectangle([(x + 40) * k, (y - 30) * k, (x + 80) * k, y * k], fill=255)
        L.append(Layer(paper(mask_from(dh, w, H), c, 80 + j), p, shadow=(8, 11), shr=7, sha=0.32, blur=1.2 * (0.6 - p) if p < 0.6 else 0))
    # far water + far bank
    w = cw(0.64)
    def dwf(d, k):
        xs = list(range(-20, w + 21, 6)); ys = ridge(xs, 91, 712, 6, 2)
        P(d, deckle(list(zip(xs, ys)) + [(w + 20, H), (-20, H)], 0.8, 9), k)
    m = mask_from(dwf, w, H)
    rgba = paper(m, WATER0, 95)
    # painted light streaks on the far water (sun reflection), cut as thin slits
    r = np.random.default_rng(5); im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA'); d = ImageDraw.Draw(im)
    for n in range(40):
        x = 470 * 1 + r.normal(0, 60) + 0.64 * 0; y = r.uniform(730, 900); L_ = r.uniform(20, 70) * (1 - (y - 730) / 300)
        d.line([(x - L_, y), (x + L_, y)], fill=(255, 214, 150, 255), width=3)
    L.append(Layer(np.asarray(im, np.float32), 0.64, shadow=(6, 9), shr=6, sha=0.3))
    return L

WATER_PLANES = [(0.74, 905, WATER1, 3), (0.86, 1010, WATER2, 4), (1.0, 1130, WATER3, 5)]
def water_strip(p, ytop, c, seed, t):
    """animated wave strip (re-cut every 1/12 s): scalloped crest that bobs."""
    w = cw(p); ph = math.floor(t * 12) / 12
    def dw(d, k):
        xs = list(range(-20, w + 21, 5))
        ys = [ytop + 9 * math.sin(x * 0.045 + ph * 3.2 + seed) + 5 * math.sin(x * 0.11 - ph * 2.1) for x in xs]
        P(d, list(zip(xs, ys)) + [(w + 20, H), (-20, H)], k)
    m = mask_from(dw, w, H)
    rgba = paper(m, c, 100 + seed)
    # crest highlight strip
    m2 = np.clip(m - shift(m, 0, 7), 0, 1)
    rgba[..., :3] = rgba[..., :3] * (1 - 0.6 * m2[..., None]) + np.array([200, 228, 232]) * 0.6 * m2[..., None]
    return rgba

def build_front():
    """near bank with the jamun tree (p=1.0) and blurred foreground reeds (p=1.45)."""
    out = []
    w = cw(1.0)
    pcs = []
    # bank
    def db(d, k):
        xs = list(range(-20, 420, 6)); ys = [1040 + 14 * math.sin(x * 0.03) + (max(0, x - 260) ** 1.7) * 0.2 for x in xs]
        P(d, deckle(list(zip(xs, ys)) + [(440, H + 10), (-20, H + 10)], 1.2, 3), k)
    pcs.append(paper(mask_from(db, w, H), GRASS, 201))
    def dg(d, k):   # grass blades on the bank lip
        r = np.random.default_rng(7)
        for n in range(60):
            x = r.uniform(0, 380); y = 1045 + 14 * math.sin(x * 0.03) + (max(0, x - 260) ** 1.7) * 0.2 + 6; hgt = r.uniform(14, 34)
            P(d, [(x - 4, y), (x + r.uniform(-6, 6), y - hgt), (x + 4, y)], k)
    pcs.append(paper(mask_from(dg, w, H), GRASS_D, 202))
    # trunk + branch
    def dt(d, k):
        P(d, deckle([(110, 1070), (130, 800), (118, 560), (150, 470), (182, 470), (176, 600), (196, 800), (214, 1070)], 1.4, 4), k)
        P(d, deckle([(170, 640), (300, 590), (440, 600), (446, 618), (300, 616), (186, 668)], 1.2, 5), k)
    pcs.append(paper(mask_from(dt, w, H), TRUNK, 203))
    def dbark(d, k):
        r = np.random.default_rng(9)
        for n in range(14):
            y = r.uniform(620, 1040); x = 140 + r.uniform(0, 50)
            P(d, [(x, y), (x + 3, y - 30), (x + 6, y)], k)
    pcs.append(paper(mask_from(dbark, w, H), (86, 52, 32), 204))
    # canopy: 3 tones of leaf clusters
    r = np.random.default_rng(12)
    blobs = [(170 + math.cos(a) * rr * 240, 400 + math.sin(a) * rr * 150, r.uniform(80, 120)) for a, rr in zip(r.uniform(0, 6.28, 22), r.uniform(0, 1, 22) ** 0.6)]
    for j, c in enumerate(LEAF):
        def dl(d, k, j=j):
            for (x, y, br) in blobs:
                s = 1 - 0.22 * j; ox, oy = -18 * j, -22 * j
                for q in range(9):   # scalloped leaf cluster
                    a = q / 9 * 6.283
                    P(d, ell(x + ox + math.cos(a) * br * s * 0.62, y + oy + math.sin(a) * br * s * 0.55, br * s * 0.42, br * s * 0.36, 18), k)
        pcs.append(paper(mask_from(dl, w, H), c, 210 + j))
    def dj(d, k):   # jamun fruits
        r2 = np.random.default_rng(13)
        for n in range(30):
            x, y = 170 + r2.normal(0, 130), 470 + r2.normal(0, 80)
            P(d, ell(x, y, 9, 11, 14), k)
    pcs.append(paper(mask_from(dj, w, H), (82, 34, 92), 220))
    out.append(Layer(stack(pcs, w, H, sh=(5, 7), shr=4, sha=0.38), 1.0, shadow=(12, 16), shr=9, sha=0.45))
    # foreground reeds / lotus (blurred, closest)
    w = cw(1.45)
    pcs = []
    def dr(d, k):
        r = np.random.default_rng(17)
        for cx in (40, 420, 980, 1420, 1900):
            for n in range(9):
                x = cx + r.uniform(-50, 50); h_ = r.uniform(160, 330); bend = r.uniform(-40, 40)
                P(d, [(x - 7, H + 10), (x + bend * 0.6, H - h_ * 0.6), (x + bend, H - h_), (x + bend * 0.6 + 6, H - h_ * 0.6), (x + 7, H + 10)], k)
    pcs.append(paper(mask_from(dr, w, H), (34, 58, 40), 230))
    def dlo(d, k):
        for cx, cy in ((600, 1200), (1250, 1180), (1700, 1215)):
            P(d, ell(cx, cy, 90, 26, 30), k)
    pcs.append(paper(mask_from(dlo, w, H), (50, 92, 56), 231))
    def dfl(d, k):
        for cx, cy in ((630, 1175), (1270, 1155)):
            for q in range(6):
                a = -math.pi / 2 + (q - 2.5) * 0.4
                P(d, [(cx, cy), (cx + math.cos(a - 0.2) * 34, cy + math.sin(a - 0.2) * 34), (cx + math.cos(a) * 52, cy + math.sin(a) * 52), (cx + math.cos(a + 0.2) * 34, cy + math.sin(a + 0.2) * 34)], k)
    pcs.append(paper(mask_from(dfl, w, H), (240, 150, 170), 232))
    out.append(Layer(stack(pcs, w, H), 1.45, shadow=(16, 22), shr=14, sha=0.35, blur=3.5))
    return out
