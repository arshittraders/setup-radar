# One story, 15 looks. Captures the Bandar-Magarmach layers per frame and re-renders them in different art styles.
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import render as R
from draw import W, H, water_over, ease

# ---------------- layer capture ----------------
def story(t):
    rec = {'base': None, 'layers': [], 'zooms': []}
    oc, oz = R.comp, R.zoom
    def comp(base, lay, water=None, t=0.0):
        if rec['base'] is None: rec['base'] = base.copy()
        a = lay.copy()
        if water is not None:
            tmp = np.dstack([a[..., :3].copy(), a[..., 3]]); a = water_over(tmp, water, t)
        rec['layers'].append(a)
        return oc(base, lay, water, t)
    def zoom(fr, z, cx, cy):
        rec['zooms'].append((z, cx, cy)); return oz(fr, z, cx, cy)
    R.comp, R.zoom = comp, zoom
    try:
        if t < 6.1: fr = zoom(R.shot_bank_open(t), 1.16 + 0.03 * t / 6.1, 340, 800)
        elif t < 15.4: fr = R.shot_river(t)
        else: fr = zoom(R.shot_bank_end(t), 1.16, 340, 800)
    finally:
        R.comp, R.zoom = oc, oz
    def zz(a):
        for z, cx, cy in rec['zooms']:
            if z <= 1.001: continue
            w, h = W / z, H / z; x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
            chans = [Image.fromarray(np.clip(a[..., c], 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)) for c in range(a.shape[2])]
            a = np.dstack([np.asarray(c, np.float32) for c in chans])
        return a
    base = zz(rec['base']); layers = [zz(l) for l in rec['layers']]
    return base, layers, fr

def over(b, l): a = l[..., 3:4] / 255; return b * (1 - a) + l[..., :3] * a
def alpha_union(layers):
    a = np.zeros((H, W), np.float32)
    for l in layers: a = np.maximum(a, l[..., 3])
    return a

# ---------------- shared helpers ----------------
_C = {}
def tex(name, scale, seed, amp=1.0):
    k = (name, scale, seed)
    if k not in _C:
        r = np.random.default_rng(seed); sm = r.random((H // scale + 2, W // scale + 2)).astype(np.float32)
        _C[k] = np.asarray(Image.fromarray((sm * 255).astype(np.uint8)).resize((W + 2 * scale, H + 2 * scale), Image.BICUBIC), np.float32)[:H, :W] / 255
    return _C[k]
def lum(a): return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
def sobel(g):
    gx = np.zeros_like(g); gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]; gy[1:-1] = g[2:] - g[:-2]
    return np.sqrt(gx * gx + gy * gy)
def blur(a, r):
    if r <= 0: return a
    if a.ndim == 2: return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)
    return np.dstack([blur(a[..., c], r) for c in range(a.shape[2])])
def blurf(a, r):  # float-safe blur for 0..1 maps
    return blur(a * 255, r) / 255
def posterize(a, levels):
    q = 255 / (levels - 1); return np.round(a / q) * q
def sat(a, s):
    g = lum(a)[..., None]; return g + (a - g) * s
def step_t(t, fps): return math.floor(t * fps) / fps
def jitter(seed, amt):
    r = np.random.default_rng(seed); return r.uniform(-amt, amt), r.uniform(-amt, amt)
def shift(a, dx, dy):
    return np.roll(np.roll(a, int(round(dy)), 0), int(round(dx)), 1)
def shade3d(alpha, light=(-0.6, -0.8), soft=10, strength=0.55):
    """fake volume from a silhouette: blurred alpha as a height map."""
    hgt = blurf(alpha / 255, soft)
    gy, gx = np.gradient(hgt)
    nx, ny = -gx * 18, -gy * 18
    lam = np.clip(0.75 + (nx * light[0] + ny * light[1]), 0.25, 1.35)
    spec = np.clip(nx * light[0] + ny * light[1], 0, 1) ** 3
    return (1 - strength) + strength * lam, spec

# ---------------- the 15 looks ----------------
def s_flat(t, base, L, fr): return fr

def s_paper(t, base, L, fr):
    bq = posterize(blur(base, 1.5), 5)
    g = lum(bq); band = np.round(g / 40)
    sh = shift(band, 6, 8)
    shadow = (sh > band) * 0.22
    out = bq * (1 - shadow[..., None])
    out = out * (0.9 + 0.12 * tex('paper', 2, 3)[..., None])
    for k, l in enumerate(L):
        jx, jy = jitter(int(t * 8) * 10 + k, 2.5)
        l = shift(l, jx, jy)
        a = l[..., 3] / 255
        edge = np.clip(blurf(a, 2.5) * 3, 0, 1)
        sha = shift(blurf(a, 5), 10, 12)
        out = out * (1 - 0.42 * sha[..., None])
        out = out * (1 - edge[..., None]) + 250 * edge[..., None]       # white cut border
        col = posterize(l[..., :3], 6) * (0.92 + 0.1 * tex('paper2', 2, 9)[..., None])
        out = out * (1 - a[..., None]) + col * a[..., None]
    return out

def s_clay(t, base, L, fr):
    out = sat(blur(base, 3.5), 1.2) * 0.92 * (0.92 + 0.12 * tex('felt', 3, 6)[..., None])
    fp = tex('finger', 3, 5)
    for l in L:
        a = l[..., 3]; m = (a / 255)[..., None]
        shd, spec = shade3d(a, soft=14, strength=0.95)
        col = posterize(blur(l[..., :3], 2.0), 10) * shd[..., None] * (0.9 + 0.16 * fp[..., None]) + 150 * spec[..., None]
        out = out * (1 - 0.35 * shift(blurf(a / 255, 8), 8, 14)[..., None])
        out = out * (1 - m) + col * m
    return out

def s_mini(t, base, L, fr):
    out = s_clay(t, base, L, fr)
    out = sat(out, 1.45); out = (out - 128) * 1.12 + 128
    yy = np.arange(H, dtype=np.float32)
    w = np.clip((np.abs(yy - 640) - 340) / 240, 0, 1)
    b1 = blur(out, 7)
    return out * (1 - w[:, None, None]) + b1 * w[:, None, None]

def s_3d(t, base, L, fr):
    out = base * 1.0
    yy = np.arange(H, dtype=np.float32)[:, None]
    out = out * (0.92 + 0.12 * (1 - yy / H))[..., None]
    for l in L:
        a = l[..., 3]; m = (a / 255)[..., None]
        shd, spec = shade3d(a, soft=18, strength=0.85)
        rim = np.clip(blurf(a / 255, 3) - blurf(a / 255, 9), 0, 1)
        col = l[..., :3] * shd[..., None] + 90 * spec[..., None] + 160 * rim[..., None] * np.array([1, 0.95, 0.8])
        out = out * (1 - 0.3 * shift(blurf(a / 255, 12), 6, 16)[..., None])
        out = out * (1 - m) + col * m
    return out

def s_water(t, base, L, fr):
    sm = blur(fr, 3)
    q = posterize(sm, 7)
    g = lum(sm); e = np.clip(sobel(blur(g, 1)) / 30, 0, 1)
    paper = 0.88 + 0.14 * tex('wc', 3, 2)[..., None] + 0.05 * tex('wc2', 40, 4)[..., None]
    out = (q * 0.55 + sm * 0.45) * (1 - 0.35 * e[..., None])
    out = 255 - (255 - out) * 0.82
    bleed = blur(out, 8); out = out * 0.75 + bleed * 0.25
    return out * paper

def s_pencil(t, base, L, fr):
    tb = int(t * 8)
    g = lum(blur(fr, 0.8)); e = np.clip(sobel(g) / 22, 0, 1)
    paper = 238 + 12 * tex('pp', 2, 11)
    yy, xx = np.mgrid[0:H, 0:W]
    hatch = ((xx + yy + (tb % 3) * 2) % 9 < 2).astype(np.float32)
    hatch2 = ((xx - yy) % 11 < 2).astype(np.float32)
    dark = np.clip((170 - g) / 120, 0, 1)
    ink = np.clip(e + hatch * dark * 0.6 + hatch2 * np.clip((110 - g) / 80, 0, 1) * 0.6, 0, 1)
    ink = ink * (0.75 + 0.25 * tex('pn', 2, 20 + tb % 3))
    out = paper[..., None] * (1 - 0.85 * ink[..., None]) * np.array([1, 0.98, 0.94])
    return out

def s_ink(t, base, L, fr):
    g = lum(blur(fr, 1.2))
    wash = blur(np.clip((g - 30) * 1.25, 0, 255), 3)
    e = np.clip(sobel(g) / 25, 0, 1)
    ink = np.clip(1 - wash / 255 * 1.05 + e * 0.9, 0, 1)
    paper = 236 + 14 * tex('rice', 2, 7)
    out = paper[..., None] * (1 - 0.9 * ink[..., None]) * np.array([1, 0.97, 0.9])
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([600, 880, 670, 990], 6, fill=(196, 40, 40))
    d.text((635, 935), 'कथा', font=ImageFont.truetype('/home/claude/setup-radar/toon/fonts/baloo-2-devanagari-800-normal.woff2', 30), fill=(250, 230, 220), anchor='mm')
    return np.asarray(im, np.float32)

def s_crayon(t, base, L, fr):
    tb = int(t * 8)
    q = posterize(sat(fr, 1.3), 5)
    streak = tex(f'cr{tb % 3}', 1, 30 + tb % 3)
    streak = np.asarray(Image.fromarray((streak * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0)).resize((W // 3, H * 3)).rotate(0).resize((W, H)), np.float32) / 255
    paper = np.full_like(q, 250)
    streak = np.clip((streak - 0.5) * 2.2 + 0.5, 0, 1)
    cov = np.clip(0.15 + 0.95 * streak, 0, 1)[..., None]
    out = paper * (1 - cov) + q * cov
    g = lum(fr); e = sobel(g)
    wob = shift(e, *jitter(tb, 2))
    e2 = np.clip(wob / 25, 0, 1)
    return out * (1 - 0.8 * e2[..., None])

def s_chalk(t, base, L, fr):
    tb = int(t * 8)
    g = lum(fr); e = np.clip(sobel(blur(g, 0.7)) / 20, 0, 1)
    grain = tex(f'ch{tb % 3}', 1, 50 + tb % 3)
    chalk = np.clip(e * (0.5 + 0.8 * grain), 0, 1)
    board = np.array([40, 64, 52]) * (0.85 + 0.2 * tex('bd', 30, 8)[..., None])
    fill = sat(fr, 0.8) * 0.28 * (grain[..., None] > 0.45)
    out = board + fill + chalk[..., None] * 230
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=(130, 86, 46), width=22)
    return np.asarray(im, np.float32)

def s_comic(t, base, L, fr):
    q = posterize(sat(fr, 1.35), 4)
    g = lum(fr); e = (sobel(blur(g, 0.8)) > 16).astype(np.float32)
    e = np.asarray(Image.fromarray((e * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W]
    cell = 9; cx = (xx % cell) - cell / 2; cy = (yy % cell) - cell / 2
    r = np.sqrt(cx * cx + cy * cy)
    dark = np.clip((180 - g) / 160, 0, 1)
    dots = (r < dark * cell * 0.55).astype(np.float32)
    out = q * (1 - 0.45 * dots[..., None]) * (1 - e[..., None])
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline='black', width=14)
    d.rectangle([40, 150, 420, 230], fill=(255, 236, 120), outline='black', width=5)
    d.text((56, 190), 'MEANWHILE... AT THE RIVER', font=ImageFont.truetype('/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf', 30), fill='black', anchor='lm')
    return np.asarray(im, np.float32)

def s_pixel(t, base, L, fr):
    small = Image.fromarray(np.clip(sat(fr, 1.2), 0, 255).astype(np.uint8)).resize((W // 9, H // 9), Image.BILINEAR)
    small = small.quantize(colors=20, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')
    big = small.resize((W, H), Image.NEAREST)
    out = np.asarray(big, np.float32)
    out[::9] *= 0.85
    return out

def s_neon(t, base, L, fr):
    g = lum(fr); e = np.clip(sobel(blur(g, 1)) / 18, 0, 1)
    col = sat(fr, 2.2); col = col / (col.max(axis=2, keepdims=True) + 1) * 255
    lines = e[..., None] * col
    glow = blur(lines, 8) * 2.2 + blur(lines, 20) * 1.5
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    bgc = np.array([10, 6, 30]) + np.array([20, 4, 30]) * (yy / H)
    return bgc + glow + lines * 1.2

def s_puppet(t, base, L, fr):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt((xx - 360) ** 2 + ((yy - 560) * 0.8) ** 2)
    screen = np.dstack([255 - 0 * d, 190 - d * 0.12, 90 - d * 0.08]) * (0.92 + 0.1 * tex('cloth', 2, 4)[..., None])
    b = base; sky = (b[..., 2] > b[..., 0] + 12) | (lum(b) > 232)
    sil = (~sky).astype(np.float32)
    sil = blurf(sil, 1.2)
    out = screen * (1 - 0.82 * sil[..., None]) + np.array([40, 20, 10]) * 0.82 * sil[..., None]
    for l in L:
        a = l[..., 3] / 255
        holes = ((xx % 14 < 3) & (yy % 14 < 3) & (lum(l[..., :3]) > 170)).astype(np.float32)   # punched pattern
        body = np.array([60, 24, 14]) * (1 - holes[..., None]) + screen * holes[..., None] * 0.9
        rim = np.clip(blurf(a, 2) - blurf(a, 5), 0, 1)
        out = out * (1 - a[..., None]) + body * a[..., None] + rim[..., None] * np.array([255, 150, 40]) * 0.6
    return out

def s_film(t, base, L, fr):
    f = step_t(t, 18); seed = int(t * 18)
    r = np.random.default_rng(seed)
    g = lum(fr)
    sep = np.dstack([g * 1.07, g * 0.92, g * 0.72])
    sep = (sep - 128) * 1.15 + 128
    sep = sep * (0.92 + 0.08 * r.random())
    grain = r.normal(0, 12, (H // 2, W // 2)).astype(np.float32)
    grain = np.asarray(Image.fromarray(np.clip(grain + 128, 0, 255).astype(np.uint8)).resize((W, H)), np.float32) - 128
    out = sep + grain[..., None]
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.55 * (((xx - W / 2) / (W * 0.65)) ** 2 + ((yy - H / 2) / (H * 0.65)) ** 2)
    out = out * vig[..., None]
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for k in range(r.integers(1, 4)):
        x = r.uniform(0, W); d.line([(x, 0), (x + r.uniform(-20, 20), H)], fill=(230, 220, 200), width=1)
    for k in range(r.integers(0, 5)):
        x, y = r.uniform(0, W), r.uniform(0, H); d.ellipse([x, y, x + 4, y + 3], fill=(20, 15, 10))
    dy = int(r.uniform(-3, 3))
    return np.roll(np.asarray(im, np.float32), dy, 0)

STYLES = [  # (fn, Hindi, English, fps-step)
    (s_flat, 'फ़्लैट कार्टून', 'Flat Cartoon', 30),
    (s_paper, 'पेपर कट लेयर्स', 'Paper Cut Layers', 10),
    (s_clay, 'क्ले एनिमेशन', 'Claymation', 12),
    (s_mini, 'मिनिएचर दुनिया', 'Miniature Diorama', 12),
    (s_3d, 'थ्रीडी शेडिंग', '3D Toon Shading', 30),
    (s_water, 'वॉटरकलर', 'Watercolor Painting', 15),
    (s_pencil, 'पेंसिल स्केच', 'Pencil Sketch', 10),
    (s_ink, 'स्याही चित्र', 'Ink Wash (Sumi-e)', 15),
    (s_crayon, 'क्रेयॉन ड्रॉइंग', 'Crayon Drawing', 10),
    (s_chalk, 'चॉकबोर्ड', 'Chalkboard', 12),
    (s_comic, 'कॉमिक बुक', 'Comic Book', 15),
    (s_pixel, 'पिक्सल गेम', 'Pixel Art Game', 12),
    (s_neon, 'नियॉन ग्लो', 'Neon Glow', 30),
    (s_puppet, 'कठपुतली छाया', 'Shadow Puppet', 15),
    (s_film, 'पुरानी फ़िल्म', 'Old Film', 18),
]

def styled(i, t_story, t_abs):
    fn, _, _, fps = STYLES[i]
    ts = step_t(t_story, fps)
    base, L, fr = story(ts)
    return fn(t_abs, base, L, fr)
