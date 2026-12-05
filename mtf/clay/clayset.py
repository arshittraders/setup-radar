# Clay set: painted sky backdrop, sculpted clay hills, clay tree, glossy sculpted clay water.
import math, sys, os, numpy as np, cv2
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'pc'))
from clay import Sculpt, shade, noise, E, POLY, TUBE, MANY, W, H
from paper import Layer

CAMMAX = 820
def cw(p): return int(W + CAMMAX * p + 260)

def ridge(xs, seed, base, amp, scal=1.0):
    r = np.random.default_rng(seed); y = np.full(len(xs), float(base))
    for k in range(4):
        f = r.uniform(0.003, 0.010) * (k + 1) * scal; ph = r.uniform(0, 6.28)
        y += amp / (k + 1) * np.sin(np.array(xs) * f + ph)
    return y

def dof(rgba, r):
    if r <= 0: return rgba
    return np.dstack([cv2.GaussianBlur(rgba[..., c], (0, 0), r) for c in range(4)])

def grooves(S, amp=1.4, period=7.0, seed=0):
    """horizontal tool marks dragged across a sculpted surface"""
    yy, xx = np.mgrid[0:S.h, 0:S.w].astype(np.float32)
    S.H = S.H + amp * np.sin(yy / period + 3 * noise(S.w, S.h, 60, seed)) * (S.M > 0.5)

def build():
    L = []
    # sky backdrop: soft painted gradient + clay sun + puffy clay clouds (all out of focus)
    w = cw(0.06)
    t = np.clip(np.arange(H, dtype=np.float32)[:, None] / 640, 0, 1)
    top, mid, bot = np.array([70, 112, 150]), np.array([232, 158, 122]), np.array([252, 214, 150])
    col = np.where(t[..., None] < 0.5, top + (mid - top) * (t[..., None] / 0.5), mid + (bot - mid) * ((t[..., None] - 0.5) / 0.5))
    sky = np.repeat(col, w, axis=1) * (0.96 + 0.06 * noise(w, H, 50, 1)[..., None])
    S = Sculpt(w, H)
    S.add(E(470, 480, 120, 120), (255, 196, 96), 40, seed=2, lump=0.6)
    sun = shade(S); sun[..., :3] = sun[..., :3] * 0.6 + np.array([255, 210, 120]) * 0.55
    a = sun[..., 3:4] / 255; sky = sky * (1 - a) + sun[..., :3] * a
    glow = cv2.GaussianBlur((sun[..., 3] / 255).astype(np.float32), (0, 0), 70)[..., None]
    sky = sky + glow * np.array([120, 80, 30])
    S = Sculpt(w, H); r = np.random.default_rng(3)
    for n in range(7):
        cx, cy = r.uniform(40, w - 40), r.uniform(180, 380)
        for b in range(6): S.add(E(cx + (b - 2.5) * 30, cy - (16 if b in (2, 3) else 4), 32, 26), (250, 222, 210), 24, seed=10 + n * 7 + b, lump=0.8)
    cl = shade(S); a = cl[..., 3:4] / 255; sky = sky * (1 - a) + cl[..., :3] * a
    L.append(Layer(dof(np.dstack([np.clip(sky, 0, 255), np.full((H, w), 255.0)]), 3.5), 0.06, shadow=(0, 0), sha=0))
    # hills
    for j, (p, base, amp, c, extra, blur) in enumerate([(0.22, 585, 50, (170, 140, 168), None, 3.0), (0.34, 610, 46, (118, 140, 132), None, 2.2),
                                                         (0.47, 650, 40, (88, 128, 90), 'trees', 1.4), (0.6, 695, 20, (72, 112, 70), 'grass', 0.6)]):
        w = cw(p); xs = list(range(-20, w + 21, 6)); ys = ridge(xs, 60 + j, base, amp)
        S = Sculpt(w, H)
        S.add(POLY(list(zip(xs, ys)) + [(w + 20, H), (-20, H)]), c, 60, seed=30 + j, lump=1.6)
        grooves(S, 1.2, 6 + j, seed=j)
        rr = np.random.default_rng(80 + j)
        if extra == 'trees':
            for n in range(22):
                x = rr.uniform(0, w); y = float(np.interp(x, xs, ys)) + 8; s = rr.uniform(16, 28)
                S.add(POLY([(x - s * 0.6, y), (x, y - s * 1.8), (x + s * 0.6, y)]), (62, 104, 66), 10, z=24, seed=90 + n, lump=0.5)
        if extra == 'grass':
            for n in range(70):
                x = rr.uniform(0, w); y = float(np.interp(x, xs, ys)) + 4
                S.add(POLY([(x - 4, y + 4), (x + rr.uniform(-4, 4), y - rr.uniform(10, 20)), (x + 4, y + 4)]), (96, 146, 70), 3, z=14, seed=200 + n, lump=0.2)
        L.append(Layer(dof(shade(S, ao=0.8), blur), p, shadow=(8, 11), shr=8, sha=0.3))
    return L

def build_front():
    out = []
    w = cw(1.0)
    S = Sculpt(w, H)
    xs = list(range(-20, 420, 6)); ys = [1040 + 14 * math.sin(x * 0.03) + (max(0, x - 260) ** 1.7) * 0.2 for x in xs]
    S.add(POLY(list(zip(xs, ys)) + [(440, H + 10), (-20, H + 10)]), (104, 146, 66), 50, seed=300, lump=1.8)
    rr = np.random.default_rng(7)
    for n in range(46):
        x = rr.uniform(0, 380); y = 1046 + 14 * math.sin(x * 0.03) + (max(0, x - 260) ** 1.7) * 0.2 + rr.uniform(0, 30)
        S.add(POLY([(x - 5, y + 6), (x + rr.uniform(-7, 7), y - rr.uniform(14, 30)), (x + 5, y + 6)]), (86, 136, 56), 4, z=48, seed=310 + n, lump=0.2)
    for n in range(5):
        x = rr.uniform(30, 330); y = 1120 + rr.uniform(0, 100)
        S.add(E(x, y, rr.uniform(14, 26), rr.uniform(10, 16)), (150, 140, 130), 12, z=50, seed=360 + n, lump=0.6)
    # trunk (twisted grooves) + branch
    S.add(POLY([(110, 1080), (132, 800), (120, 560), (150, 470), (184, 470), (178, 600), (198, 800), (216, 1080)]), (112, 72, 46), 34, z=40, seed=370, lump=1.2)
    for n in range(10):
        y0 = 560 + n * 50
        S.carve(TUBE([(126, y0), (160, y0 + 18), (200, y0 + 30)], 3), (82, 50, 30), depth=3)
    S.add(TUBE([(176, 650), (300, 604), (440, 606)], 22), (112, 72, 46), 11, z=60, seed=380, lump=0.8)
    # canopy: three tones of clay balls
    r = np.random.default_rng(12)
    blobs = [(170 + math.cos(a) * rr_ * 240, 400 + math.sin(a) * rr_ * 150) for a, rr_ in zip(r.uniform(0, 6.28, 60), r.uniform(0, 1, 60) ** 0.6)]
    for j, c in enumerate([(46, 98, 56), (62, 124, 64), (92, 152, 76)]):
        for i, (x, y) in enumerate(blobs[j::3]):
            rad = r.uniform(42, 64) * (1 - 0.15 * j)
            S.add(E(x - 16 * j, y - 18 * j, rad, rad * 0.86), c, rad * 0.8, z=70 + 20 * j, seed=400 + 30 * j + i, lump=1.2)
    for i in range(28):
        x, y = 170 + np.clip(r.normal(0, 95), -200, 200), 440 + np.clip(r.normal(0, 60), -110, 120)
        S.add(E(x, y, 9, 11), (86, 30, 96), 9, z=140, seed=500 + i, gloss=0.9, lump=0.1)
    out.append(Layer(shade(S), 1.0, shadow=(14, 18), shr=10, sha=0.45))
    # foreground: out-of-focus pebbles + reeds
    w = cw(1.45); S = Sculpt(w, H); r = np.random.default_rng(17)
    for cx in (40, 420, 980, 1420, 1900):
        for n in range(7):
            x = cx + r.uniform(-50, 50); hh = r.uniform(170, 320); bend = r.uniform(-40, 40)
            S.add(TUBE([(x, H + 10), (x + bend * 0.5, H - hh * 0.6), (x + bend, H - hh)], 12), (44, 74, 46), 6, seed=600 + n, lump=0.3)
    for cx, cy in ((600, 1215), (1250, 1195), (1700, 1225)):
        S.add(E(cx, cy, 90, 26), (52, 100, 58), 14, seed=650, lump=0.5)
        for q in range(6):
            a = -math.pi / 2 + (q - 2.5) * 0.4
            S.add(E(cx + 20 + math.cos(a) * 26, cy - 24 + math.sin(a) * 26, 16, 9), (240, 156, 176), 8, z=16, seed=660 + q, lump=0.3)
    out.append(Layer(dof(shade(S), 5.0), 1.45, shadow=(16, 22), shr=14, sha=0.3))
    return out

WATER_TOP = 712
def water(camx, t, z=1.0):
    """glossy sculpted clay water in screen space; ridges re-sculpted at 12 fps (boil)."""
    ts = math.floor(t * 12) / 12
    h = H - WATER_TOP + 40
    S = Sculpt(W, h)
    S.add(POLY([(-10, 0), (W + 10, 0), (W + 10, h), (-10, h)]), (64, 122, 142), 30, seed=700 + int(ts * 12) % 3, lump=0.25)
    yy, xx = np.mgrid[0:h, 0:W].astype(np.float32)
    depth = yy / h
    xw = xx + camx * (0.64 + 0.4 * depth)
    ridges = np.sin((yy * (0.11 - 0.05 * depth)) + 0.9 * np.sin(xw * 0.018 + ts * 2.6 + yy * 0.02))
    S.H = S.H + 3.2 * np.clip(ridges, -0.2, 1) * (S.M > 0.5)
    S.A = (np.array([84, 146, 160]) * (1 - depth[..., None]) + np.array([30, 78, 104]) * depth[..., None]).astype(np.float32)
    S.gloss[:] = 0.75
    img = shade(S, boil_seed=int(ts * 12) % 3, fp=0.0)
    # sun glints sculpted in
    r = np.random.default_rng(int(ts * 12) % 4)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA'); d = ImageDraw.Draw(im)
    for n in range(12):
        x = 470 - camx * 0.64 + r.normal(0, 55); y = r.uniform(10, 200); L_ = r.uniform(14, 50) * (1 - y / 240)
        d.line([(x - L_, y), (x + L_, y)], fill=(255, 226, 170, 255), width=3)
    return np.asarray(im, np.float32)
