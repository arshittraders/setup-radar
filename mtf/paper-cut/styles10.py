# Eight more native looks on top of the paper-cut scene graph: each style swaps the MATERIAL every piece is made of,
# the sky, the shadow model and a finishing pass. Story, camera and acting come from film.py.
import os, sys, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import paper as PP, scene as SC, puppets as PU, film as FM
from paper import noise, fibres, shift, gblur, W, H

ROLE = ['bg']
FONT = '/home/claude/setup-radar/toon/fonts/baloo-2-devanagari-800-normal.woff2'
FONTL = '/home/claude/setup-radar/toon/fonts/baloo-2-latin-800-normal.woff2'
ANTON = '/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf'

def erode(m, r):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); return cv2.erode(m, k)
def dilate(m, r):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); return cv2.dilate(m, k)
def outline(m, r):
    return np.clip(m - erode(m, r), 0, 1)
def rgba(rgb, a): return np.dstack([np.clip(rgb, 0, 255), np.clip(a, 0, 1) * 255])
def col(c): return np.array(c, np.float32)[None, None]

# ======================= materials =======================
def m_water(mask, color, seed=0, grain=1.0, edge=1.0):
    h, w = mask.shape
    nz = noise(w, h, 30, seed + 5); fn = noise(w, h, 2, seed + 6)
    soft = gblur(mask, 1.6)
    a = np.clip((soft + 0.22 * (noise(w, h, 7, seed + 7) - 0.5)) * 1.7 - 0.35, 0, 1) * (0.86 if ROLE[0] == 'bg' else 0.95)
    pig = 255 - (255 - col(color)) * (0.72 + 0.4 * nz[..., None])
    pool = np.clip(a - gblur(a, 4), 0, 1)
    pig = pig * (1 - 0.55 * pool[..., None]) * (1 - 0.1 * fn[..., None])
    if ROLE[0] == 'char':
        ln = outline((mask > 0.5).astype(np.float32), 2) * (0.6 + 0.4 * noise(w, h, 5, seed))
        pig = pig * (1 - 0.8 * ln[..., None]) + col((70, 44, 30)) * 0.8 * ln[..., None]; a = np.maximum(a, ln)
    return rgba(pig, a)

def m_puppet(mask, color, seed=0, grain=1.0, edge=1.0):
    h, w = mask.shape; m = (mask > 0.5).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    c = np.array(color, np.float32)
    if ROLE[0] == 'char':
        # translucent dyed leather lit from behind: saturated, bright, punched border dots, dark cut outline
        g = c.mean(); dyed = (g + (c - g) * 1.8) * 1.25
        dyed = col(np.clip(dyed, 0, 255)) * (0.85 + 0.25 * noise(w, h, 6, seed)[..., None])
        holes = ((((xx + seed * 3) % 10) < 3) & (((yy + seed) % 10) < 3)).astype(np.float32) * erode(m, 6) * (1 - erode(m, 11))
        ln = outline(m, 3)
        rgb = dyed * (1 - ln[..., None]) + col((30, 16, 10)) * ln[..., None]
        return rgba(rgb, np.maximum(mask * 0.8 * (1 - holes), ln * mask))
    # scenery: leather silhouettes; lighter (distant) colours let more lamp light through
    lum = (c * np.array([0.3, 0.59, 0.11])).sum()
    dens = float(np.clip(1.4 - lum / 110, 0.0, 0.95))
    holes = ((((xx + seed * 5) % 19) < 4) & (((yy + seed * 2) % 19) < 4)).astype(np.float32) * erode(m, 12)
    rgb = col((52, 26, 14)) * (0.9 + 0.2 * noise(w, h, 8, seed)[..., None])
    return rgba(rgb, mask * dens * (1 - 0.95 * holes))

def m_flatline(mask, color, seed=0, grain=1.0, edge=1.0):   # used under the pixel pass
    m = (mask > 0.5).astype(np.float32); ln = outline(m, 5)
    rgb = col(color) * (1 - ln[..., None]) + col((24, 18, 30)) * ln[..., None]
    hl = np.clip(m - shift(m, 0, 8), 0, 1) * (1 - ln)
    rgb = rgb + 40 * hl[..., None]
    return rgba(rgb, m)

def m_lowpoly(mask, color, seed=0, grain=1.0, edge=1.0):
    from scipy.spatial import Delaunay
    h, w = mask.shape; m8 = (mask > 0.5).astype(np.uint8)
    if m8.sum() < 20: return rgba(np.zeros((h, w, 3)), np.zeros((h, w)))
    ys, xs = np.nonzero(m8); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    sp = 16 if ROLE[0] == 'char' else 46
    r = np.random.default_rng(seed)
    gx, gy = np.meshgrid(np.arange(x0, x1 + sp, sp), np.arange(y0, y1 + sp, sp))
    pts = np.stack([gx.ravel() + r.uniform(-sp * 0.4, sp * 0.4, gx.size), gy.ravel() + r.uniform(-sp * 0.4, sp * 0.4, gy.size)], 1)
    cs, _ = cv2.findContours(m8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in cs:
        c = c[:, 0, :].astype(np.float32); step = max(1, int(sp * 0.6))
        pts = np.vstack([pts, c[::step]])
    tri = Delaunay(pts)
    im = Image.new('RGB', (w, h), (0, 0, 0)); d = ImageDraw.Draw(im)
    L = np.array([-0.5, -0.7, 0.5]); L /= np.linalg.norm(L)
    for s in tri.simplices:
        p = pts[s]; cxy = p.mean(0)
        nrm = np.array([r.normal(0, 0.45), r.normal(0, 0.45), 1.0]); nrm /= np.linalg.norm(nrm)
        k = 0.72 + 0.42 * max(0, nrm @ L)
        d.polygon([tuple(q) for q in p], fill=tuple(int(min(255, v * k)) for v in color))
    rgb = np.asarray(im, np.float32)
    a = (mask > 0.5).astype(np.float32)
    return rgba(rgb, gblur(a, 0.6))

def m_comic(mask, color, seed=0, grain=1.0, edge=1.0):
    h, w = mask.shape; m = (mask > 0.5).astype(np.float32)
    hgt = gblur(m, 10); gy, gx = np.gradient(hgt)
    shade = np.clip(0.5 + (gx * 0.55 + gy * 0.75) * 30, 0, 1)      # 1 = facing away from the light
    yy, xx = np.mgrid[0:h, 0:w]; cell = 8
    cx, cy = (xx % cell) - cell / 2, (yy % cell) - cell / 2; rr = np.sqrt(cx * cx + cy * cy)
    dots = (rr < shade * cell * 0.5).astype(np.float32) * (shade > 0.45)
    c = np.round(col(color) / 48) * 48 + 20
    ln = outline(m, 4)
    rgb = c * (1 - 0.5 * dots[..., None])
    rgb = rgb * (1 - ln[..., None])
    return rgba(rgb, m)

def m_white(mask, color, seed=0, grain=1.0, edge=1.0):
    h, w = mask.shape; m = (mask > 0.5).astype(np.float32)
    wob = shift(m, *np.random.default_rng(seed).uniform(-2, 2, 2))
    ln = np.clip(outline(m, 2) + 0.5 * outline(wob, 1), 0, 1) * (0.8 if ROLE[0] == 'bg' else 1.0)
    streak = cv2.resize(noise(w // 3 + 1, h * 2, 1, seed + 3), (w, h))
    fill = np.clip((streak - 0.25) * 2.4, 0, 1) * m * (0.16 if ROLE[0] == 'bg' else 0.8)
    rgb = 255 - (255 - col(color)) * fill[..., None]
    rgb = rgb * (1 - 0.92 * ln[..., None]) + col((30, 34, 44)) * 0.92 * ln[..., None]
    return rgba(rgb, np.maximum(fill * 1.6, ln))

MAD = [(212, 40, 46), (246, 186, 30), (26, 120, 70), (30, 70, 150), (230, 110, 30), (150, 40, 110)]
def m_madhubani(mask, color, seed=0, grain=1.0, edge=1.0):
    h, w = mask.shape; m = (mask > 0.5).astype(np.float32)
    c = np.array(color, np.float32); best = min(MAD, key=lambda q: np.sum((np.array(q) - c) ** 2) * (1 + 0.0 * seed))
    yy, xx = np.mgrid[0:h, 0:w]
    kind = seed % 3
    if kind == 0: pat = ((xx + yy) % 12 < 2)
    elif kind == 1: pat = (((xx % 14) - 7) ** 2 + ((yy % 14) - 7) ** 2 < 6)
    else: pat = (np.abs(((yy % 16) - 8) - 4 * np.sin(xx / 8.0)) < 1.1)
    inner = erode(m, 9)
    rgb = col(best) * (1 - 0.75 * (pat * inner)[..., None]) + col((20, 14, 10)) * 0.75 * (pat * inner)[..., None]
    ln = np.clip(outline(m, 3) + (outline(erode(m, 7), 2)), 0, 1)
    rgb = rgb * (1 - ln[..., None]) + col((20, 14, 10)) * ln[..., None]
    return rgba(rgb, m)

def m_flat(mask, color, seed=0, grain=1.0, edge=1.0):
    h, w = mask.shape; m = gblur((mask > 0.5).astype(np.float32), 0.6)
    ys = np.nonzero(m > 0.5)[0]
    if len(ys) == 0: return rgba(np.zeros((h, w, 3)), m)
    y0, y1 = ys.min(), ys.max(); t = np.clip((np.arange(h)[:, None] - y0) / max(1, y1 - y0), 0, 1)
    rgb = col(color) * (1.12 - 0.22 * t[..., None])
    rim = np.clip(m - shift(m, 0, 5), 0, 1)
    rgb = rgb + 50 * rim[..., None]
    return rgba(rgb, m)

# ======================= skies =======================
def sky_water(w):
    t = np.clip(np.arange(H, dtype=np.float32)[:, None] / 700, 0, 1)
    base = 255 - (255 - (np.array([120, 170, 210]) * (1 - t[..., None]) + np.array([250, 190, 150]) * t[..., None])) * (0.55 + 0.5 * noise(w, H, 70, 3)[..., None])
    bloom = noise(w, H, 120, 4)[..., None]
    base = base * (0.94 + 0.08 * bloom)
    return rgba(np.repeat(base, 1, axis=1) if base.shape[1] == w else np.broadcast_to(base, (H, w, 3)).copy(), np.ones((H, w)))
def sky_puppet(w):
    yy, xx = np.mgrid[0:H, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w * 0.35) / 1.0) ** 2 + ((yy - 560) * 0.9) ** 2)
    g = np.clip(1 - d / 1250, 0, 1) ** 1.1
    weave = 0.93 + 0.07 * ((xx.astype(int) % 4 < 2) ^ (yy.astype(int) % 4 < 2))
    rgb = (np.array([255, 196, 110]) * g[..., None] + np.array([120, 50, 20]) * (1 - g[..., None])) * weave[..., None]
    return rgba(rgb, np.ones((H, w)))
def sky_flatline(w):
    t = np.arange(H, dtype=np.float32)[:, None] / 700
    band = np.floor(np.clip(t, 0, 1) * 6) / 6
    rgb = np.array([60, 90, 200]) * (1 - band[..., None]) + np.array([250, 170, 120]) * band[..., None]
    return rgba(np.broadcast_to(rgb, (H, w, 3)).copy(), np.ones((H, w)))
def sky_lowpoly(w):
    from scipy.spatial import Delaunay
    r = np.random.default_rng(9); sp = 90
    gx, gy = np.meshgrid(np.arange(-sp, w + sp, sp), np.arange(-sp, H + sp, sp))
    pts = np.stack([gx.ravel() + r.uniform(-30, 30, gx.size), gy.ravel() + r.uniform(-30, 30, gy.size)], 1)
    im = Image.new('RGB', (w, H)); d = ImageDraw.Draw(im)
    for s in Delaunay(pts).simplices:
        p = pts[s]; y = np.clip(p[:, 1].mean() / 700, 0, 1)
        c = np.array([40, 60, 130]) * (1 - y) + np.array([250, 160, 110]) * y
        c = c * r.uniform(0.94, 1.06); d.polygon([tuple(q) for q in p], fill=tuple(int(min(255, v)) for v in c))
    return rgba(np.asarray(im, np.float32), np.ones((H, w)))
def sky_comic(w):
    yy, xx = np.mgrid[0:H, 0:w]
    t = np.clip(yy / 700, 0, 1); cell = 12
    rr = np.sqrt(((xx % cell) - cell / 2) ** 2 + ((yy % cell) - cell / 2) ** 2)
    dots = rr < (1 - t) * cell * 0.42
    rgb = np.where(dots[..., None], np.array([80, 170, 230]), np.array([250, 236, 160]))
    return rgba(rgb.astype(np.float32), np.ones((H, w)))
def sky_white(w):
    rgb = np.full((H, w, 3), 250.0) * (0.97 + 0.03 * noise(w, H, 80, 2)[..., None])
    return rgba(rgb, np.ones((H, w)))
def sky_mad(w):
    rgb = np.array([238, 214, 160], np.float32)[None, None] * (0.9 + 0.12 * noise(w, H, 3, 5)[..., None] + 0.05 * fibres(w, H, 6)[..., None])
    return rgba(np.broadcast_to(rgb, (H, w, 3)).copy(), np.ones((H, w)))
def sky_flat(w):
    t = np.clip(np.arange(H, dtype=np.float32)[:, None] / 720, 0, 1)
    rgb = np.where(t[..., None] < 0.55, np.array([24, 30, 80]) + (np.array([150, 70, 140]) - np.array([24, 30, 80])) * (t[..., None] / 0.55),
                   np.array([150, 70, 140]) + (np.array([255, 160, 90]) - np.array([150, 70, 140])) * ((t[..., None] - 0.55) / 0.45))
    rgb = np.broadcast_to(rgb, (H, w, 3)).copy()
    r = np.random.default_rng(3)
    for _ in range(140):
        x, y = int(r.uniform(0, w)), int(r.uniform(0, 380)); rgb[y:y + 2, x:x + 2] = 255
    return rgba(rgb, np.ones((H, w)))

# ======================= finishing passes =======================
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5
PAL = np.array([[20, 16, 32], [60, 40, 70], [40, 60, 120], [70, 110, 190], [110, 180, 230], [200, 230, 240], [255, 250, 230], [250, 200, 120],
                [240, 140, 90], [200, 80, 70], [130, 50, 60], [90, 60, 40], [150, 100, 60], [210, 160, 110], [250, 220, 170], [40, 80, 50],
                [60, 120, 60], [110, 170, 80], [170, 210, 100], [80, 40, 100], [150, 80, 160], [240, 230, 110], [60, 100, 110], [30, 50, 70]], np.float32)
def post_pixel(fr, t):
    s = 6; small = cv2.resize(fr.astype(np.float32), (W // s, H // s), interpolation=cv2.INTER_AREA)
    hh, ww = small.shape[:2]
    small = small + 40 * np.tile(BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww, None]
    d = ((small[..., None, :] - PAL[None, None]) ** 2).sum(-1); q = PAL[d.argmin(-1)]
    big = cv2.resize(q, (W, H), interpolation=cv2.INTER_NEAREST)
    im = Image.fromarray(np.clip(big, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(im)
    f = ImageFont.truetype(ANTON, 34)
    dr.rectangle([0, 0, W, 70], fill=(20, 16, 32))
    dr.text((24, 36), f'SCORE {int(t * 137) * 10:06d}', font=f, fill=(250, 250, 230), anchor='lm')
    for k in range(3):
        x = 520 + k * 52; dr.rectangle([x, 22, x + 36, 50], fill=(230, 60, 70)); dr.rectangle([x + 6, 16, x + 14, 24], fill=(230, 60, 70)); dr.rectangle([x + 22, 16, x + 30, 24], fill=(230, 60, 70))
    if int(t * 2) % 2 == 0 and t > 8: dr.text((W / 2, 1180), 'PRESS START', font=f, fill=(250, 220, 90), anchor='mm')
    return np.asarray(im, np.float32)

def post_comic(fr, t):
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255), width=26); d.rectangle([26, 26, W - 27, H - 27], outline=(10, 10, 10), width=8)
    fA = ImageFont.truetype(ANTON, 34)
    d.rectangle([50, 52, 420, 116], fill=(255, 232, 90), outline=(10, 10, 10), width=5)
    d.text((66, 84), 'MEANWHILE, AT THE RIVER...', font=fA, fill=(10, 10, 10), anchor='lm')
    def burst(x, y, txt, size, u):
        r = 120 * (0.6 + 0.4 * min(1, u * 4)); pts = []
        for i in range(22):
            a = i / 22 * 6.283; rr = r * (1.0 if i % 2 else 0.62); pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr * 0.75))
        d.polygon(pts, fill=(255, 230, 40), outline=(10, 10, 10)); d.line(pts + [pts[0]], fill=(10, 10, 10), width=6)
        f = ImageFont.truetype(FONT, size); d.text((x, y), txt, font=f, fill=(220, 30, 40), anchor='mm', stroke_width=5, stroke_fill=(10, 10, 10))
    if FM.T_JUMP <= t < FM.T_LAND: burst(250, 400, 'हूप', 70, (t - FM.T_JUMP))
    if FM.T_LAND <= t < FM.T_LAND + 1.2: burst(470, 650, 'छपाक', 76, (t - FM.T_LAND))
    if t > 6.6:
        for k in range(9):
            y = 820 + k * 22; d.line([(40, y), (40 + 120 + 30 * (k % 3), y)], fill=(10, 10, 10), width=4)
    return np.asarray(im, np.float32)

def post_white(fr, t, reveal_dur=3.2):
    """hand-drawn reveal: a marker sweeps the page; behind it the drawing exists, ahead it's blank board."""
    out = fr.copy()
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=(170, 176, 186), width=22)
    out = np.asarray(im, np.float32)
    if t < reveal_dur:
        u = t / reveal_dur
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        front = (yy / H * 0.6 + xx / W * 0.4) + 0.06 * noise(W, H, 40, 2)
        k = np.clip((u * 1.15 - front) * 14, 0, 1)
        out = out * k[..., None] + 250 * (1 - k[..., None])
        # marker + hand at the sweep front
        fy = (u * 1.15 - 0.4 * 0.5) / 0.6 * H; fx = W * (0.5 + 0.35 * math.sin(t * 9))
        fy = min(max(fy, 80), H - 80)
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.polygon([(fx, fy), (fx + 18, fy - 10), (fx + 120, fy - 110), (fx + 100, fy - 130), (fx - 6, fy - 22)], fill=(30, 60, 160), outline=(20, 20, 30))
        d.ellipse([fx + 70, fy - 150, fx + 190, fy - 40], fill=(232, 186, 150), outline=(120, 80, 60), width=3)
        d.rectangle([fx + 150, fy - 120, fx + 300, fy - 60], fill=(232, 186, 150))
        out = np.asarray(im, np.float32)
    return out

def mad_border(fr, t):
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    B = 34
    for (x0, y0, x1, y1) in [(0, 0, W, B), (0, H - B, W, H), (0, 0, B, H), (W - B, 0, W, H)]:
        d.rectangle([x0, y0, x1, y1], fill=(212, 40, 46))
    for x in range(0, W, 24):
        d.polygon([(x, B), (x + 12, B - 18), (x + 24, B)], fill=(246, 186, 30), outline=(20, 14, 10))
        d.polygon([(x, H - B), (x + 12, H - B + 18), (x + 24, H - B)], fill=(246, 186, 30), outline=(20, 14, 10))
    for y in range(0, H, 24):
        d.polygon([(B, y), (B - 18, y + 12), (B, y + 24)], fill=(26, 120, 70), outline=(20, 14, 10))
        d.polygon([(W - B, y), (W - B + 18, y + 12), (W - B, y + 24)], fill=(26, 120, 70), outline=(20, 14, 10))
    d.rectangle([B, B, W - B, H - B], outline=(20, 14, 10), width=5)
    return np.asarray(im, np.float32)

def post_water(fr, t):
    paper = 0.92 + 0.08 * noise(W, H, 2, 77)[..., None] + 0.04 * fibres(W, H, 78)[..., None]
    return fr * paper
def post_puppet(fr, t):
    flick = 0.95 + 0.05 * math.sin(t * 17) * math.sin(t * 7.3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.45 * (((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.45) / (H * 0.75)) ** 2)
    return fr * v[..., None] * flick
def post_flat(fr, t):
    br = np.clip(fr - 200, 0, 255); glow = cv2.GaussianBlur(br.astype(np.float32), (0, 0), 18)
    return fr + glow * 0.6
def post_lowpoly(fr, t):
    g = fr.mean(2, keepdims=True); return g + (fr - g) * 1.12

STYLES = {
    'watercolor': dict(mat=m_water, sky=sky_water, sk=0.0, post=post_water, title=('वॉटरकलर', 'Watercolor Storybook')),
    'puppet': dict(mat=m_puppet, sky=sky_puppet, sk=0.55, post=post_puppet, title=('कठपुतली छाया', 'Shadow Puppet')),
    'pixel': dict(mat=m_flatline, sky=sky_flatline, sk=0.0, post=post_pixel, title=('पिक्सल गेम', 'Pixel Game')),
    'lowpoly': dict(mat=m_lowpoly, sky=sky_lowpoly, sk=0.4, post=post_lowpoly, title=('लो-पॉली थ्रीडी', 'Low-Poly 3D')),
    'comic': dict(mat=m_comic, sky=sky_comic, sk=0.0, post=post_comic, title=('कॉमिक बुक', 'Comic Book')),
    'whiteboard': dict(mat=m_white, sky=sky_white, sk=0.0, post=post_white, title=('व्हाइटबोर्ड स्केच', 'Whiteboard Sketch')),
    'madhubani': dict(mat=m_madhubani, sky=sky_mad, sk=0.0, post=mad_border, title=('मधुबनी कला', 'Madhubani Folk Art')),
    'flat': dict(mat=m_flat, sky=sky_flat, sk=0.35, post=post_flat, title=('फ़्लैट एनिमेशन', 'Modern Flat')),
}

def activate(name):
    st = STYLES[name]
    mat = st['mat']
    for mod in (PP, SC, PU, FM): mod.paper = mat
    sk = st['sk']
    orig_init = PP.Layer.__init__
    def init(self, rgba_, p, shadow=(8, 12), shr=6.0, sha=0.45, blur=0.0, y0=0, x0=0):
        orig_init(self, rgba_, p, shadow=shadow, shr=shr, sha=sha * sk, blur=blur, y0=y0, x0=x0)
    PP.Layer.__init__ = init
    orig_stack = PP.stack
    def stack(pieces, w, h, sh=(4, 6), shr=3.0, sha=0.42): return orig_stack(pieces, w, h, sh=sh, shr=shr, sha=sha * max(sk, 0.0))
    for mod in (PP, SC, PU, FM): mod.stack = stack
    orig_put = FM.put
    def put(base, rgba_, x, y, shadow=(5, 7), sha=0.42, shr=4): return orig_put(base, rgba_, x, y, shadow=shadow, sha=sha * sk, shr=shr)
    FM.put = put
    orig_pup = FM.puppet
    def puppet(kind, pose):
        ROLE[0] = 'char'
        try: return orig_pup(kind, pose)
        finally: ROLE[0] = 'bg'
    FM.puppet = puppet
    orig_build = SC.build
    def build():
        L = orig_build()
        w = L[0].im.size[0]
        L[0] = PP.Layer(st['sky'](w), 0.05, shadow=(0, 0), sha=0)
        return L
    SC.build = build; FM.build = build
    return st

def frame(n, st):
    t = n / FM.FPS
    fr = FM.frame(n).astype(np.float32)
    return np.clip(st['post'](fr, t), 0, 255).astype(np.uint8)
