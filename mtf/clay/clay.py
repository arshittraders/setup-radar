# Claymation renderer: every object is a sculpted height field (distance-transform domes + thumb lumps + fingerprints),
# lit like a studio set (warm key, cool fill, soft sheen, crease occlusion), with stop-motion "boil".
import math, numpy as np, cv2
from PIL import Image, ImageDraw

W, H = 720, 1280
SS = 2
LIGHT = np.array([-0.55, -0.65, 0.52]); LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = LIGHT + np.array([0, 0, 1.0]); HALF = HALF / np.linalg.norm(HALF)
KEY = np.array([1.06, 0.98, 0.88]); FILL = np.array([0.55, 0.62, 0.78])

_N = {}
def noise(w, h, scale, seed):
    k = (w, h, scale, seed)
    if len(_N) > 400: _N.clear()
    if k not in _N:
        r = np.random.default_rng(seed)
        sm = r.random((h // scale + 3, w // scale + 3)).astype(np.float32)
        _N[k] = cv2.resize(sm, (w + 3 * scale, h + 3 * scale), interpolation=cv2.INTER_CUBIC)[:h, :w]
    return _N[k]

def fingerprints(w, h, seed):
    """faint concentric whorls pressed into the clay"""
    k = ('fp', w, h, seed)
    if k not in _N:
        r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        for _ in range(max(2, w * h // 26000)):
            cx, cy, s = r.uniform(0, w), r.uniform(0, h), r.uniform(14, 26)
            d = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.3) ** 2)
            ring = np.sin(d / 2.1) * np.clip(1 - d / s, 0, 1)
            out += ring
        _N[k] = out
    return _N[k]

def mask_from(draw_fn, w, h):
    im = Image.new('L', (w * SS, h * SS), 0); d = ImageDraw.Draw(im)
    draw_fn(d, SS)
    return cv2.resize(np.asarray(im, np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)

def dome(mask, R):
    m = (mask > 0.5).astype(np.uint8)
    if m.sum() == 0: return np.zeros_like(mask)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    d = cv2.GaussianBlur(d, (0, 0), max(1.0, R * 0.22)) * m
    u = np.clip(d / R, 0, 1)
    return R * np.sqrt(1 - (1 - u) ** 2) * mask

class Sculpt:
    """accumulates clay pieces into one height field + albedo."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.H = np.full((h, w), -1e4, np.float32); self.A = np.zeros((h, w, 3), np.float32); self.M = np.zeros((h, w), np.float32)
        self.gloss = np.zeros((h, w), np.float32)
    def add(self, draw_fn, color, R, z=0.0, gloss=0.15, lump=1.0, seed=0, flat=None):
        m = mask_from(draw_fn, self.w, self.h)
        if m.max() < 0.01: return
        hgt = dome(m, R)
        if flat is not None: hgt = np.minimum(hgt, flat)
        hgt = hgt + z + lump * (2.2 * noise(self.w, self.h, 18, seed) + 0.6 * noise(self.w, self.h, 5, seed + 1)) * (m > 0.5)
        sel = (m > 0.5) & (hgt > self.H)
        self.H = np.where(sel, hgt, self.H)
        self.A[sel] = color
        self.gloss[sel] = gloss
        self.M = np.maximum(self.M, m)
    def carve(self, draw_fn, color, depth=4.0):
        m = mask_from(draw_fn, self.w, self.h); sel = m > 0.5
        self.H = np.where(sel, self.H - depth * m, self.H); self.A[sel] = color; self.gloss[sel] = 0.05

def shade(S, boil_seed=0, fp=0.5, ao=1.0):
    h = np.where(S.M > 0.01, S.H, 0).astype(np.float32)
    h = h + fp * fingerprints(S.w, S.h, 7) * (S.M > 0.5) + 0.35 * noise(S.w, S.h, 9, 100 + boil_seed) * (S.M > 0.5)
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    ndl = n @ LIGHT
    diff = np.clip((ndl + 0.35) / 1.35, 0, 1)          # wrapped: soft clay falloff
    spec = np.clip(n @ HALF, 0, 1) ** 22 * (0.12 + S.gloss * 1.4)
    rim = (1 - np.clip(n[..., 2], 0, 1)) ** 2
    blurH = cv2.GaussianBlur(h, (0, 0), 7)
    cav = np.clip((blurH - h) / 6, 0, 1) * ao            # crease occlusion
    col = S.A * (diff[..., None] * KEY * 0.92 + (1 - diff[..., None]) * FILL * 0.42 + 0.08)
    col = col * (1 - 0.55 * cav[..., None]) + 255 * spec[..., None] * 0.45 + rim[..., None] * np.array([120, 140, 170]) * 0.18
    return np.dstack([np.clip(col, 0, 255), S.M * 255])

# -------- primitives (coordinates in canvas pixels, drawn at SS) --------
def E(cx, cy, rx, ry):
    return lambda d, k: d.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=255)
def POLY(pts):
    return lambda d, k: d.polygon([(x * k, y * k) for x, y in pts], fill=255)
def TUBE(pts, wd):
    def f(d, k):
        d.line([(x * k, y * k) for x, y in pts], fill=255, width=int(wd * k), joint='curve')
        for x, y in (pts[0], pts[-1]): d.ellipse([(x - wd / 2) * k, (y - wd / 2) * k, (x + wd / 2) * k, (y + wd / 2) * k], fill=255)
    return f
def MANY(fns):
    def f(d, k):
        for g in fns: g(d, k)
    return f
