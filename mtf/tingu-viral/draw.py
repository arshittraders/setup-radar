# Bandar & Magarmach — code-drawn renderer (numpy + PIL), 720x1280 portrait.
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
S = 2  # supersample for characters
OUT = (40, 26, 20)

def lerp(a, b, t): return a + (b - a) * t
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))
def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)

rng = np.random.default_rng(7)

def vgrad(h, w, stops):
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, w, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys >= p0) & (ys <= p1)
        t = np.clip((ys - p0) / max(1e-6, p1 - p0), 0, 1)
        col = np.array(c0)[None, None] * (1 - t[..., None]) + np.array(c1)[None, None] * t[..., None]
        out = np.where(m[..., None], np.broadcast_to(col, (h, w, 3)), out)
    return out

def ridge(xs, seed, base, amp):
    r = np.random.default_rng(seed); y = np.full_like(xs, base, dtype=np.float32)
    for k in range(5):
        f = r.uniform(0.002, 0.012) * (k + 1) ** 0.7; ph = r.uniform(0, 6.28)
        y += amp / (k + 1) * np.sin(xs * f + ph)
    return y

def noise_tex(h, w, scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((h // scale + 2, w // scale + 2)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((w + scale * 2, h + scale * 2), Image.BICUBIC)
    return np.asarray(im, np.float32)[:h, :w] / 255.0

def world(width, horizon, river_top, seed=1, bank='left'):
    """Static painted world strip: sky, two hill layers, far bank, river bed colour. Returns float RGB array."""
    h = H
    img = vgrad(h, width, [(0, (92, 170, 226)), (horizon / h * 0.85, (190, 222, 240)), (horizon / h, (255, 226, 180)), (1, (255, 226, 180))])
    xs = np.arange(width, dtype=np.float32)
    yy = np.arange(h, dtype=np.float32)[:, None]
    # sun glow
    sx, sy = width * 0.72, horizon - 260
    d = np.sqrt((xs[None] - sx) ** 2 + (yy - sy) ** 2)
    img += (np.clip(1 - d / 520, 0, 1) ** 2)[..., None] * np.array([60, 40, 10])
    img = np.where((d < 46)[..., None], np.array([255, 246, 214]), img)
    # far hills (bluish), near hills (green)
    for seedk, base, amp, c_top, c_bot in [(seed, horizon - 150, 70, (150, 182, 196), (176, 198, 200)),
                                           (seed + 9, horizon - 60, 55, (96, 150, 88), (64, 112, 66))]:
        top = ridge(xs, seedk, base, amp)
        m = yy >= top[None]
        t = np.clip((yy - top[None]) / 220, 0, 1)
        col = np.array(c_top)[None, None] * (1 - t[..., None]) + np.array(c_bot)[None, None] * t[..., None]
        img = np.where(m[..., None], col, img)
    # far bank strip
    bank_top = river_top - 34 + ridge(xs, seed + 3, 0, 6)
    m = (yy >= bank_top[None]) & (yy < river_top)
    tex = noise_tex(h, width, 6, seed + 4)
    gcol = np.array([88, 150, 62])[None, None] * (0.85 + 0.3 * tex[..., None])
    img = np.where(m[..., None], gcol, img)
    # river
    t = np.clip((yy - river_top) / (h - river_top), 0, 1)
    rcol = np.array([92, 178, 190])[None, None] * (1 - t[..., None]) + np.array([24, 92, 118])[None, None] * t[..., None]
    rcol = np.broadcast_to(rcol, (h, width, 3))
    img = np.where((yy >= river_top)[..., None], rcol, img)
    # soft reflection of sky near river top
    refl = np.clip(1 - (yy - river_top) / 120, 0, 1) * (yy >= river_top)
    img = img * (1 - 0.25 * refl[..., None]) + np.array([255, 236, 200]) * 0.25 * refl[..., None]
    return np.clip(img, 0, 255)

def near_bank(img, x0, x1, top_y, seed=5):
    """Near grassy bank (where the tree stands), from x0..x1, top edge top_y, down to bottom."""
    h, w, _ = img.shape
    xs = np.arange(w, dtype=np.float32); yy = np.arange(h, dtype=np.float32)[:, None]
    edge = top_y + ridge(xs, seed, 0, 10)
    # bank slopes into river at its right end
    slope = np.clip((xs - (x1 - 160)) / 160, 0, 1) ** 1.6 * 900
    edge = edge + slope
    m = (yy >= edge[None]) & (xs[None] >= x0) & (xs[None] <= x1 + 40)
    tex = noise_tex(h, w, 5, seed + 1); tex2 = noise_tex(h, w, 22, seed + 2)
    t = np.clip((yy - edge[None]) / 300, 0, 1)
    col = np.array([110, 172, 70])[None, None] * (1 - t[..., None]) + np.array([66, 120, 48])[None, None] * t[..., None]
    col = col * (0.82 + 0.25 * tex[..., None] + 0.12 * tex2[..., None])
    img = np.where(m[..., None], col, img)
    # muddy lip along the edge
    lip = (yy >= edge[None] - 2) & (yy < edge[None] + 10) & (xs[None] >= x0) & (xs[None] <= x1 + 40)
    img = np.where(lip[..., None], np.array([130, 104, 62]) * (0.9 + 0.2 * tex[..., None]), img)
    return img, edge

def draw_tree(d, x, ground, s=1.0, seed=3):
    """Jamun tree. Returns branch tip (x,y) where monkey sits."""
    r = np.random.default_rng(seed)
    bark, bark_d = (120, 82, 50), (86, 56, 34)
    # trunk
    pts = [(x - 46 * s, ground), (x - 26 * s, ground - 300 * s), (x - 36 * s, ground - 520 * s),
           (x + 30 * s, ground - 520 * s), (x + 26 * s, ground - 300 * s), (x + 50 * s, ground)]
    d.polygon(pts, fill=bark, outline=OUT, width=int(5 * s))
    d.polygon([(x + 6 * s, ground), (x + 6 * s, ground - 500 * s), (x + 30 * s, ground - 520 * s), (x + 26 * s, ground - 300 * s), (x + 50 * s, ground)], fill=bark_d)
    for k in range(6):
        yy = ground - (60 + k * 70) * s
        d.arc([x - 30 * s, yy, x + 10 * s, yy + 30 * s], 200, 320, fill=bark_d, width=int(3 * s))
    # long branch over the river (to the right)
    bx0, by0 = x + 20 * s, ground - 430 * s
    bx1, by1 = x + 330 * s, ground - 470 * s
    d.line([(bx0, by0), ((bx0 + bx1) / 2, by0 - 30 * s), (bx1, by1)], fill=OUT, width=int(30 * s), joint='curve')
    d.line([(bx0, by0), ((bx0 + bx1) / 2, by0 - 30 * s), (bx1, by1)], fill=bark, width=int(22 * s), joint='curve')
    # canopy clusters
    cx, cy = x + 40 * s, ground - 640 * s
    blobs = []
    for k in range(26):
        a = r.uniform(0, 6.28); rr = r.uniform(0, 1) ** 0.6
        bx = cx + math.cos(a) * rr * 260 * s; by = cy + math.sin(a) * rr * 150 * s
        blobs.append((bx, by, r.uniform(70, 110) * s))
    for bx, by, br in blobs:  # outline pass
        d.ellipse([bx - br - 5 * s, by - br - 5 * s, bx + br + 5 * s, by + br + 5 * s], fill=OUT)
    for bx, by, br in sorted(blobs, key=lambda b: b[1]):
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=(52, 118, 52))
    for bx, by, br in blobs:  # highlights (light from top-left)
        hb = br * 0.72
        d.ellipse([bx - hb - br * 0.18, by - hb - br * 0.22, bx + hb - br * 0.18, by + hb - br * 0.22], fill=(84, 156, 66))
    for bx, by, br in blobs[::2]:
        hb = br * 0.35
        d.ellipse([bx - hb - br * 0.3, by - hb - br * 0.35, bx + hb - br * 0.3, by + hb - br * 0.35], fill=(126, 190, 86))
    # jamun fruits
    for k in range(34):
        a = r.uniform(0, 6.28); rr = r.uniform(0.2, 1)
        fx = cx + math.cos(a) * rr * 250 * s; fy = cy + math.sin(a) * rr * 140 * s + 30 * s
        d.ellipse([fx - 9 * s, fy - 11 * s, fx + 9 * s, fy + 11 * s], fill=(72, 30, 88), outline=(40, 16, 50), width=int(2 * s))
        d.ellipse([fx - 5 * s, fy - 7 * s, fx - 1 * s, fy - 2 * s], fill=(170, 120, 190))
    return (bx1 - 40 * s, by1 + 8 * s)

# ---------------- characters (drawn on a 2x canvas; coordinates given in 1x and scaled) -------------

def _e(d, cx, cy, rx, ry, **kw): d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], **kw)
def _l(d, pts, **kw): d.line([(x * S, y * S) for x, y in pts], **kw)
def _p(d, pts, **kw): d.polygon([(x * S, y * S) for x, y in pts], **kw)
def _a(d, cx, cy, rx, ry, a0, a1, **kw): d.arc([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], a0, a1, **kw)

FUR, FUR_D, FACE = (150, 92, 52), (112, 64, 36), (246, 214, 172)

def monkey(d, x, y, k=1.0, face='happy', t=0.0, tail=0.0, arm=0.0, flip=False, squash=1.0):
    """Monkey centred at (x,y) = body centre. k = size. face: happy/shock/clever/laugh/think."""
    sx = -1 if flip else 1
    ow = int(5 * k * S)
    # tail (curly, behind)
    pts = []
    for i in range(24):
        u = i / 23
        ang = -0.6 + u * 4.2 + tail * math.sin(t * 3 + u * 3) * 0.4
        rad = 60 * k * (1 - 0.55 * u)
        pts.append((x - sx * (40 * k) - sx * math.cos(ang) * rad * 0.9 * (1 - u * 0.3) - sx * u * 30 * k,
                    y + 20 * k - math.sin(ang) * rad * 0.7 - u * 40 * k))
    _l(d, pts, fill=OUT, width=int(17 * k * S), joint='curve'); _l(d, pts, fill=FUR_D, width=int(10 * k * S), joint='curve')
    # legs
    for side in (-1, 1):
        _l(d, [(x + side * 22 * k, y + 30 * k), (x + side * 30 * k, y + 62 * k * squash)], fill=OUT, width=int(20 * k * S))
        _l(d, [(x + side * 22 * k, y + 30 * k), (x + side * 30 * k, y + 62 * k * squash)], fill=FUR, width=int(13 * k * S))
        _e(d, x + side * 33 * k, y + 66 * k * squash, 15 * k, 9 * k, fill=FACE, outline=OUT, width=ow)
    # body
    _e(d, x, y + 10 * k, 44 * k, 50 * k * squash, fill=FUR, outline=OUT, width=ow)
    _e(d, x + 4 * k * sx, y + 18 * k, 26 * k, 32 * k * squash, fill=FACE)
    # arms
    for side, lift in ((-1, 0.0), (1, arm)):
        ax = x + side * sx * 40 * k; ay = y - 4 * k
        hx = ax + side * sx * (18 + 20 * lift) * k; hy = ay + (40 - 90 * lift) * k
        _l(d, [(ax, ay), (hx, hy)], fill=OUT, width=int(20 * k * S)); _l(d, [(ax, ay), (hx, hy)], fill=FUR, width=int(13 * k * S))
        _e(d, hx, hy, 11 * k, 11 * k, fill=FACE, outline=OUT, width=ow)
    # head
    hx, hy = x + 4 * k * sx, y - 78 * k
    for side in (-1, 1):  # ears
        _e(d, hx + side * 66 * k, hy + 4 * k, 22 * k, 24 * k, fill=FUR, outline=OUT, width=ow)
        _e(d, hx + side * 66 * k, hy + 4 * k, 12 * k, 14 * k, fill=FACE)
    _e(d, hx, hy, 66 * k, 60 * k, fill=FUR, outline=OUT, width=ow)
    _e(d, hx - 18 * k, hy - 26 * k, 26 * k, 14 * k, fill=(176, 114, 70))  # sheen
    _e(d, hx + 4 * k * sx, hy + 12 * k, 50 * k, 42 * k, fill=FACE)
    _e(d, hx - 15 * k + 4 * k * sx, hy - 10 * k, 22 * k, 20 * k, fill=FACE); _e(d, hx + 15 * k + 4 * k * sx, hy - 10 * k, 22 * k, 20 * k, fill=FACE)
    ex = hx + 4 * k * sx
    if face == 'laugh':
        for side in (-1, 1): _a(d, ex + side * 17 * k, hy - 6 * k, 11 * k, 9 * k, 200, 340, fill=OUT, width=int(5 * k * S))
        _p(d, [(ex - 26 * k, hy + 14 * k), (ex + 26 * k, hy + 14 * k), (ex + 14 * k, hy + 40 * k), (ex - 14 * k, hy + 40 * k)], fill=(120, 30, 40), outline=OUT, width=ow)
        _e(d, ex, hy + 34 * k, 10 * k, 6 * k, fill=(236, 110, 120))
    else:
        er = {'shock': 17, 'happy': 14, 'clever': 14, 'think': 14}[face]
        for side in (-1, 1):
            _e(d, ex + side * 17 * k, hy - 8 * k, er * k * 0.85, er * k, fill='white', outline=OUT, width=int(4 * k * S))
            pr = 4 if face == 'shock' else 7
            px = {'clever': 4 * sx, 'think': -3 * sx}.get(face, 1 * sx) * k
            py = -6 * k if face == 'think' else 0
            _e(d, ex + side * 17 * k + px, hy - 7 * k + py, pr * k, pr * k, fill=OUT)
            if face == 'clever':  # half-lidded
                _p(d, [(ex + side * 17 * k - 14 * k, hy - 22 * k), (ex + side * 17 * k + 14 * k, hy - 22 * k), (ex + side * 17 * k + 14 * k, hy - 9 * k), (ex + side * 17 * k - 14 * k, hy - 6 * k)], fill=FACE)
                _l(d, [(ex + side * 17 * k - 14 * k, hy - 7 * k), (ex + side * 17 * k + 14 * k, hy - 10 * k)], fill=OUT, width=int(4 * k * S))
        _e(d, ex - 6 * k, hy + 12 * k, 3 * k, 3 * k, fill=OUT); _e(d, ex + 6 * k, hy + 12 * k, 3 * k, 3 * k, fill=OUT)
        if face == 'happy': _a(d, ex, hy + 18 * k, 18 * k, 12 * k, 20, 160, fill=OUT, width=int(5 * k * S))
        elif face == 'shock': _e(d, ex, hy + 30 * k, 9 * k, 12 * k, fill=(120, 30, 40), outline=OUT, width=ow)
        elif face == 'clever': _a(d, ex + 6 * k * sx, hy + 18 * k, 16 * k, 10 * k, 10, 120 if sx > 0 else 170, fill=OUT, width=int(5 * k * S))
        elif face == 'think': _l(d, [(ex - 10 * k, hy + 28 * k), (ex + 12 * k, hy + 26 * k)], fill=OUT, width=int(5 * k * S))

CR, CR_D, CR_L, BELLY = (92, 140, 64), (62, 104, 46), (128, 172, 84), (206, 214, 150)

def croc(d, x, y, k=1.0, face='grin', t=0.0, flip=False, jaw=0.0):
    """Crocodile, head toward +x (or -x if flip). (x,y) = back centre at waterline."""
    sx = -1 if flip else 1
    ow = int(5 * k * S)
    # tail
    tp = [(x - sx * (120 + i * 22) * k, y + 6 * k - math.sin(t * 4 + i * 0.6) * 6 * k * (i / 8)) for i in range(9)]
    for i in range(len(tp) - 1):
        wdt = (34 - i * 3.6) * k
        _l(d, [tp[i], tp[i + 1]], fill=OUT, width=int((wdt + 8 * k) * S))
    for i in range(len(tp) - 1):
        wdt = (34 - i * 3.6) * k
        _l(d, [tp[i], tp[i + 1]], fill=CR, width=int(wdt * S))
    # body
    _e(d, x, y, 150 * k, 46 * k, fill=CR, outline=OUT, width=ow)
    _e(d, x - sx * 10 * k, y - 16 * k, 110 * k, 18 * k, fill=CR_L)
    for i in range(7):  # back ridge scutes
        bx = x - sx * (110 - i * 34) * k
        _p(d, [(bx - 12 * k, y - 38 * k), (bx, y - 60 * k), (bx + 12 * k, y - 38 * k)], fill=CR_D, outline=OUT, width=int(3 * k * S))
    # head + snout
    hx = x + sx * 150 * k; hy = y - 34 * k
    jaw_off = jaw * 34 * k
    # lower jaw
    _p(d, [(hx - sx * 30 * k, hy + 14 * k), (hx + sx * 190 * k, hy + 22 * k + jaw_off), (hx + sx * 190 * k, hy + 40 * k + jaw_off), (hx - sx * 20 * k, hy + 46 * k)], fill=BELLY, outline=OUT, width=ow)
    # upper snout
    _p(d, [(hx - sx * 40 * k, hy - 40 * k), (hx + sx * 120 * k, hy - 26 * k), (hx + sx * 200 * k, hy - 8 * k), (hx + sx * 204 * k, hy + 16 * k), (hx - sx * 30 * k, hy + 18 * k)], fill=CR, outline=OUT, width=ow)
    _p(d, [(hx - sx * 20 * k, hy - 30 * k), (hx + sx * 150 * k, hy - 16 * k), (hx + sx * 120 * k, hy - 8 * k), (hx - sx * 20 * k, hy - 14 * k)], fill=CR_L)
    _e(d, hx + sx * 186 * k, hy - 8 * k, 6 * k, 4 * k, fill=OUT)  # nostril
    # teeth along the grin
    nt = 9
    for i in range(nt):
        u = i / (nt - 1)
        tx = hx + sx * (0 + u * 180) * k; ty = hy + 16 * k + u * 4 * k
        big = 1.5 if face == 'evil' else 1.0
        _p(d, [(tx - 7 * k, ty), (tx + 7 * k, ty), (tx, ty + 15 * k * big)], fill='white', outline=OUT, width=int(2 * k * S))
    if jaw > 0.05:  # mouth interior
        _p(d, [(hx, hy + 18 * k), (hx + sx * 180 * k, hy + 22 * k), (hx + sx * 180 * k, hy + 22 * k + jaw_off * 0.9)], fill=(140, 40, 50))
    # grin line upturn
    _a(d, hx - sx * 30 * k, hy + 4 * k, 24 * k, 16 * k, 20 if sx > 0 else 100, 120 if sx > 0 else 160, fill=OUT, width=int(5 * k * S))
    # eye bump
    ex, ey = hx - sx * 10 * k, hy - 50 * k
    _e(d, ex, ey, 30 * k, 26 * k, fill=CR, outline=OUT, width=ow)
    _e(d, ex, ey - 2 * k, 20 * k, 18 * k, fill=(250, 232, 120), outline=OUT, width=int(3 * k * S))
    if face == 'dumb':
        _e(d, ex, ey, 4 * k, 4 * k, fill=OUT)
    else:
        _e(d, ex + sx * 3 * k, ey, 4 * k, 13 * k, fill=OUT)  # slit pupil
    if face in ('evil', 'grin'):
        lid = 0.55 if face == 'evil' else 0.25
        _p(d, [(ex - 24 * k, ey - 24 * k), (ex + 24 * k, ey - 24 * k), (ex + 24 * k, ey - 20 * k + 40 * lid * k * (1 if sx > 0 else 0.6)), (ex - 24 * k, ey - 20 * k + 40 * lid * k * (0.6 if sx > 0 else 1))], fill=CR)
        _l(d, [(ex - 22 * k, ey - 20 * k + 40 * lid * k * (0.6 if sx > 0 else 1)), (ex + 22 * k, ey - 20 * k + 40 * lid * k * (1 if sx > 0 else 0.6))], fill=OUT, width=int(5 * k * S))
    if face == 'evil':  # angry brow
        _l(d, [(ex - sx * 28 * k, ey - 34 * k), (ex + sx * 26 * k, ey - 22 * k)], fill=OUT, width=int(7 * k * S))

def water_over(img, yline, t, x0=0, x1=None, alpha=0.62):
    """Overlay translucent water below yline on an RGBA/RGB numpy image region (characters half-submerged)."""
    h, w, _ = img.shape
    x1 = w if x1 is None else x1
    xs = np.arange(w)
    wl = yline + 5 * np.sin(xs * 0.03 + t * 5)
    yy = np.arange(h)[:, None]
    m = (yy >= wl[None]) & (xs[None] >= x0) & (xs[None] < x1)
    deep = np.clip((yy - wl[None]) / 90, 0, 1)
    col = np.array([60, 140, 160]) * (1 - deep[..., None]) + np.array([24, 92, 118]) * deep[..., None]
    a = (alpha + 0.3 * deep)[..., None] * m[..., None]
    img[..., :3] = img[..., :3] * (1 - a) + col * a
    # foam line
    fm = (np.abs(yy - wl[None]) < 3) & (xs[None] >= x0) & (xs[None] < x1)
    img[..., :3] = np.where(fm[..., None], np.array([236, 248, 250]), img[..., :3])
    return img

def river_shimmer(img, river_top, t, speed=0.0, seed=11):
    """Animated light streaks on the river. speed = scroll px/s (for swimming shots)."""
    r = np.random.default_rng(seed)
    pil = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(pil)
    h = img.shape[0]; w = img.shape[1]
    for i in range(70):
        y = r.uniform(river_top + 10, h); depth = (y - river_top) / (h - river_top)
        L = 14 + 50 * depth
        x = (r.uniform(0, w + 200) - speed * t * (0.4 + depth) + 20 * math.sin(t * 1.3 + i)) % (w + 200) - 100
        a = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
        c = mix((80, 160, 180), (220, 245, 250), a * (1 - depth * 0.5))
        d.line([(x, y), (x + L, y)], fill=c, width=max(2, int(2 + 3 * depth)))
    return np.asarray(pil, np.float32)
