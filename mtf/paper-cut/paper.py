# Paper-cut diorama renderer — real layered cut paper: per-layer fibre texture, deckled edges, lit/dark cut edges,
# depth-dependent cast shadows, parallax camera, jointed paper puppets with brass brads, 12 fps stop-motion acting.
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
SS = 2                                   # supersample for masks

# ---------------- noise / textures ----------------
_T = {}
def noise(w, h, scale, seed):
    k = (w, h, scale, seed)
    if k not in _T:
        r = np.random.default_rng(seed)
        sm = r.random((h // scale + 3, w // scale + 3)).astype(np.float32)
        _T[k] = np.asarray(Image.fromarray((sm * 255).astype(np.uint8)).resize((w + 3 * scale, h + 3 * scale), Image.BICUBIC), np.float32)[:h, :w] / 255
    return _T[k]

def fibres(w, h, seed, n=None):
    k = ('fib', w, h, seed)
    if k not in _T:
        r = np.random.default_rng(seed); im = Image.new('L', (w, h), 0); d = ImageDraw.Draw(im)
        for _ in range(n or (w * h) // 900):
            x, y = r.uniform(0, w), r.uniform(0, h); a = r.uniform(0, 6.28); L = r.uniform(4, 16)
            pts = [(x, y)]
            for s in range(3):
                a += r.uniform(-0.6, 0.6); x += math.cos(a) * L / 3; y += math.sin(a) * L / 3; pts.append((x, y))
            d.line(pts, fill=int(r.uniform(40, 110)), width=1)
        _T[k] = np.asarray(im, np.float32) / 255
    return _T[k]

def shift(a, dx, dy):
    out = np.zeros_like(a); dx, dy = int(round(dx)), int(round(dy))
    h, w = a.shape[:2]
    xs0, xs1 = max(0, -dx), min(w, w - dx); ys0, ys1 = max(0, -dy), min(h, h - dy)
    out[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx] = a[ys0:ys1, xs0:xs1]
    return out

def gblur(a, r):
    if r <= 0: return a
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255

# ---------------- paper material ----------------
def paper(mask, color, seed=0, grain=1.0, edge=1.0):
    """mask: float HxW 0..1 -> RGBA float (0..255). Cut paper with fibres + lit top-left edge + darker bottom-right edge."""
    h, w = mask.shape
    t = 0.93 + 0.05 * noise(w, h, 2, seed) * grain + 0.05 * noise(w, h, 40, seed + 1) + 0.06 * fibres(w, h, seed + 2) * grain
    rgb = np.array(color, np.float32)[None, None] * t[..., None]
    lit = np.clip(mask - shift(mask, 2, 2), 0, 1) * edge
    dark = np.clip(mask - shift(mask, -2, -2), 0, 1) * edge
    rgb = rgb + 70 * lit[..., None]
    rgb = rgb * (1 - 0.28 * dark[..., None])
    return np.dstack([np.clip(rgb, 0, 255), mask * 255])

def deckle(pts, amp=1.6, seed=0):
    """roughen a polyline (hand-cut look)"""
    r = np.random.default_rng(seed); out = []
    for i in range(len(pts)):
        x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % len(pts)]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 9))
        for k in range(n):
            u = k / n; out.append((x0 + (x1 - x0) * u + r.normal(0, amp), y0 + (y1 - y0) * u + r.normal(0, amp)))
    return out

def mask_from(draw_fn, w, h):
    im = Image.new('L', (w * SS, h * SS), 0); d = ImageDraw.Draw(im)
    draw_fn(d, SS)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255

def stack(pieces, w, h, sh=(4, 6), shr=3.0, sha=0.42):
    """pieces back->front as RGBA; each casts a soft shadow on what is already there."""
    out = np.zeros((h, w, 4), np.float32)
    for p in pieces:
        a = p[..., 3] / 255
        s = shift(gblur(a, shr), *sh) * sha
        out[..., :3] *= (1 - s[..., None] * (out[..., 3:4] / 255))
        out[..., 3] = np.maximum(out[..., 3], np.maximum(p[..., 3], s * 255 * 0.0))
        out[..., :3] = out[..., :3] * (1 - a[..., None]) + p[..., :3] * a[..., None]
        # a shadow may fall outside earlier pieces too -> keep as separate shadow alpha (handled by layer shadow)
    return out

# ---------------- affine helpers ----------------
def rot(pts, ang, cx, cy):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]
def ell(cx, cy, rx, ry, n=40):
    return [(cx + rx * math.cos(i / n * 6.283), cy + ry * math.sin(i / n * 6.283)) for i in range(n)]
def tr(pts, dx, dy, s=1.0): return [(x * s + dx, y * s + dy) for x, y in pts]
def P(d, pts, k, fill=255): d.polygon([(x * k, y * k) for x, y in pts], fill=fill)

# ---------------- layer object ----------------
class Layer:
    def __init__(self, rgba, p, shadow=(8, 12), shr=6.0, sha=0.45, blur=0.0, y0=0, x0=0):
        if blur > 0:
            rgba = np.dstack([np.asarray(Image.fromarray(np.clip(rgba[..., c], 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur)), np.float32) for c in range(4)])
        self.im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA')
        a = rgba[..., 3] / 255
        self.sh = Image.fromarray(np.clip(gblur(a, shr) * 255 * sha, 0, 255).astype(np.uint8), 'L')
        self.p, self.shadow, self.x0, self.y0 = p, shadow, x0, y0

def place(layer_img, sh_img, p, camx, zoom, x0=0, y0=0, shadow=(0, 0)):
    """affine-transform a layer canvas to screen: parallax by p, zoom about screen centre scaled by p."""
    s = 1 + (zoom - 1) * min(1.0, p)
    ox = -camx * p + x0
    # screen = (canvas + (ox,y0) - C) * s + C  ->  canvas = (screen - C)/s + C - (ox,y0)
    cx, cy = W / 2, H / 2
    a = 1 / s; c = cx - cx / s - ox; f = cy - cy / s - y0
    im = layer_img.transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f), resample=Image.BILINEAR)
    sh = None
    if sh_img is not None:
        sh = sh_img.transform((W, H), Image.AFFINE, (a, 0, c - shadow[0] / s, 0, a, f - shadow[1] / s), resample=Image.BILINEAR)
    return im, sh

def composite(base, im, sh):
    if sh is not None:
        s = np.asarray(sh, np.float32)[..., None] / 255
        base = base * (1 - s)
    a = np.asarray(im, np.float32)
    al = a[..., 3:4] / 255
    return base * (1 - al) + a[..., :3] * al
