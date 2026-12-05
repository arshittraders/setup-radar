# Jointed paper puppets: each body part is its own piece of cut paper, joined with brass brads.
import math, numpy as np
from PIL import Image, ImageDraw
from paper import paper, mask_from, deckle, stack, ell, rot, tr, P, gblur, shift

FUR, FUR_D, FACE, CREAM = (150, 92, 52), (112, 66, 38), (240, 206, 160), (250, 230, 196)
BRASS = (214, 170, 70)
CR, CR_D, CR_L, BELLY = (92, 140, 70), (60, 104, 50), (130, 174, 92), (214, 212, 150)

def _piece(pts_list, color, w, h, seed, edge=1.0):
    def dr(d, k):
        for pts in pts_list: P(d, pts, k)
    return paper(mask_from(dr, w, h), color, seed, edge=edge)

def brad(x, y, w, h, seed):
    m = mask_from(lambda d, k: P(d, ell(x, y, 5, 5, 16), k), w, h)
    p = paper(m, BRASS, seed, grain=0.3)
    hl = mask_from(lambda d, k: P(d, ell(x - 1.5, y - 1.5, 2, 2, 10), k), w, h)
    p[..., :3] = p[..., :3] * (1 - hl[..., None]) + 255 * hl[..., None]
    return p

def limb(x0, y0, ang, L, wd):
    """rounded paper strip from (x0,y0) at angle ang (0 = down)"""
    pts = [(x0 - wd / 2, y0), (x0 + wd / 2, y0), (x0 + wd / 2, y0 + L), (x0 - wd / 2, y0 + L)]
    pts = rot(pts + ell(x0, y0 + L, wd / 2, wd / 2, 16)[:9][::-1], ang, x0, y0)
    return pts

def monkey(pose):
    """pose: dict(arm_f, arm_b, leg_f, leg_b, head, mouth, blink, tail, squash). Returns RGBA (w=360,h=440), anchor at (180, 330) = hips."""
    w, h = 360, 440; cx, cy = 180, 300
    g = pose.get
    sq = g('squash', 1.0)
    pcs = []
    # tail (behind)
    tw = g('tail', 0.0)
    pts = []
    for i in range(22):
        u = i / 21; a = math.pi * (0.2 + 1.5 * u) + tw * 0.4 * math.sin(u * 3)
        r = 70 * (1 - 0.5 * u)
        pts.append((cx - 40 - 40 * u + math.cos(a) * r * 0.7, cy - 10 - 70 * u + math.sin(a) * r * 0.6))
    outer = [(x + 6, y) for x, y in pts]; inner = [(x - 6, y + 2) for x, y in pts[::-1]]
    pcs.append(_piece([outer + inner], FUR_D, w, h, 301))
    # back arm + back leg (darker)
    pcs.append(_piece([limb(cx - 30, cy - 70 * sq, g('arm_b', 0.3), 66, 22)], FUR_D, w, h, 302))
    pcs.append(_piece([limb(cx - 22, cy + 10, g('leg_b', 0.2), 60, 24)], FUR_D, w, h, 303))
    # body + belly
    pcs.append(_piece([deckle(ell(cx, cy - 40 * sq, 52, 66 * sq, 44), 0.8, 1)], FUR, w, h, 304))
    pcs.append(_piece([deckle(ell(cx + 6, cy - 30 * sq, 32, 44 * sq, 36), 0.6, 2)], CREAM, w, h, 305))
    # front leg + foot
    fl = limb(cx + 20, cy + 10, g('leg_f', -0.2), 60, 24)
    pcs.append(_piece([fl], FUR, w, h, 306))
    for (lx0, ang) in ((cx + 20, g('leg_f', -0.2)), (cx - 22, g('leg_b', 0.2))):
        fx = lx0 - math.sin(ang) * 62; fy = cy + 10 + math.cos(ang) * 62
        pcs.append(_piece([ell(fx + 8, fy, 20, 10, 20)], FACE, w, h, 321))
    # head group
    hx, hy = cx + 4, cy - 132 * sq
    ha = g('head', 0.0)
    R_ = lambda pts: rot(pts, ha, hx, hy + 40)
    pcs.append(_piece([R_(ell(hx - 60, hy + 4, 22, 24, 24)), R_(ell(hx + 60, hy + 4, 22, 24, 24))], FUR, w, h, 307))
    pcs.append(_piece([R_(ell(hx - 60, hy + 4, 12, 14, 18)), R_(ell(hx + 60, hy + 4, 12, 14, 18))], FACE, w, h, 308))
    pcs.append(_piece([R_(deckle(ell(hx, hy, 58, 56, 48), 0.7, 3))], FUR, w, h, 309))
    pcs.append(_piece([R_(ell(hx - 18, hy - 6, 22, 20, 24)), R_(ell(hx + 18, hy - 6, 22, 20, 24)), R_(ell(hx, hy + 18, 38, 26, 30))], FACE, w, h, 310))
    # eyes
    if g('blink', False):
        pcs.append(_piece([R_([(hx - 30, hy - 6), (hx - 8, hy - 6), (hx - 8, hy - 2), (hx - 30, hy - 2)]), R_([(hx + 8, hy - 6), (hx + 30, hy - 6), (hx + 30, hy - 2), (hx + 8, hy - 2)])], (40, 26, 20), w, h, 311, edge=0.3))
    else:
        pcs.append(_piece([R_(ell(hx - 18, hy - 6, 11, 12, 20)), R_(ell(hx + 18, hy - 6, 11, 12, 20))], (252, 250, 244), w, h, 312))
        lx = g('look', 2)
        pcs.append(_piece([R_(ell(hx - 18 + lx, hy - 4, 5.5, 6, 14)), R_(ell(hx + 18 + lx, hy - 4, 5.5, 6, 14))], (30, 20, 16), w, h, 313, edge=0.3))
    pcs.append(_piece([R_(ell(hx - 5, hy + 10, 2.5, 2, 8)), R_(ell(hx + 5, hy + 10, 2.5, 2, 8))], (60, 36, 26), w, h, 314, edge=0.2))
    mo = g('mouth', 0.0)
    if mo > 0.05:
        pcs.append(_piece([R_(ell(hx, hy + 26, 14, 5 + 10 * mo, 24))], (110, 36, 40), w, h, 315, edge=0.4))
    else:
        pcs.append(_piece([R_([(hx - 14, hy + 22), (hx, hy + 30), (hx + 14, hy + 22), (hx, hy + 26)])], (90, 44, 36), w, h, 316, edge=0.3))
    # front arm (on top) + hand
    fa = limb(cx + 34, cy - 74 * sq, g('arm_f', -0.3), 70, 22)
    pcs.append(_piece([fa], FUR, w, h, 317))
    hand_x = cx + 34 - math.sin(g('arm_f', -0.3)) * 70; hand_y = cy - 74 * sq + math.cos(g('arm_f', -0.3)) * 70
    pcs.append(_piece([ell(hand_x, hand_y, 12, 11, 18)], FACE, w, h, 318))
    if g('fruit', False): pcs.append(_piece([ell(hand_x, hand_y - 14, 9, 11, 16)], (82, 34, 92), w, h, 319))
    # brass brads at the joints
    for (bx, by) in [(cx + 34, cy - 74 * sq), (cx - 30, cy - 70 * sq), (cx + 20, cy + 10), (cx - 22, cy + 10), (hx, hy + 44)]:
        pcs.append(brad(bx, by, w, h, 320))
    return stack(pcs, w, h, sh=(3, 4), shr=2.5, sha=0.45), (cx, cy + 66)

def croc(pose):
    """pose: tail, jaw, eye(look), lid, bob. Facing +x. RGBA w=760,h=320; anchor (330, 200) = waterline under the back."""
    w, h = 760, 320; cx, cy = 330, 200
    g = pose.get
    pcs = []
    flip = g('flip', False)
    # tail
    ta = g('tail', 0.0)
    tail = [(cx - 150, cy - 34), (cx - 150, cy + 20)]
    tp = []
    for i in range(12):
        u = i / 11; x = cx - 150 - u * 190; y = cy - 6 + math.sin(u * 3 + ta) * 18 * u
        tp.append((x, y - 26 * (1 - u) - 2, x, y + 20 * (1 - u) + 2))
    top = []
    for i, (a, b_, _, _) in enumerate(tp): top.append((a, b_ - (7 if i % 2 else 0)))
    top = [(cx - 120, cy - 40)] + top; bot = [(c, d) for _, _, c, d in tp][::-1] + [(cx - 120, cy + 24)]
    pcs.append(_piece([top + bot], CR_D, w, h, 401))
    # body with zigzag ridge
    body = []
    for i in range(30):
        u = i / 29; x = cx - 170 + u * 370
        body.append((x, cy - 46 * math.sin(math.pi * (0.1 + 0.8 * u)) - (8 if i % 2 else 0)))
    body += [(cx + 200, cy + 30), (cx - 170, cy + 30)]
    pcs.append(_piece([deckle(body, 0.6, 4)], CR, w, h, 402))
    # scale cut-outs (lighter discs)
    r = np.random.default_rng(6)
    pcs.append(_piece([ell(cx - 130 + i * 26 + r.uniform(-4, 4), cy - 14 + r.uniform(-8, 8), 8, 6, 12) for i in range(11)], CR_L, w, h, 403))
    # lower jaw (pivots)
    jaw = g('jaw', 0.0)
    hx, hy = cx + 150, cy - 18
    lower = rot([(hx - 20, hy + 6), (hx + 200, hy + 8), (hx + 204, hy + 26), (hx - 16, hy + 36)], jaw * 0.32, hx - 10, hy + 10)
    pcs.append(_piece([lower], BELLY, w, h, 404))
    lt = []
    for i in range(8):
        x0 = hx + 10 + i * 24
        lt.append(rot([(x0, hy + 8), (x0 + 10, hy - 4), (x0 + 20, hy + 8)], jaw * 0.32, hx - 10, hy + 10))
    pcs.append(_piece(lt, (252, 250, 240), w, h, 405))
    # upper snout + teeth
    up = [(hx - 40, hy - 46), (hx + 120, hy - 30), (hx + 206, hy - 12), (hx + 210, hy + 10), (hx - 30, hy + 12)]
    ut = [[(hx + i * 24, hy + 8), (hx + 10 + i * 24, hy + 22), (hx + 20 + i * 24, hy + 8)] for i in range(8)]
    pcs.append(_piece(ut, (252, 250, 240), w, h, 406))
    pcs.append(_piece([deckle(up, 0.6, 7)], CR, w, h, 407))
    pcs.append(_piece([[(hx - 20, hy - 34), (hx + 150, hy - 20), (hx + 120, hy - 12), (hx - 20, hy - 18)]], CR_L, w, h, 408))
    pcs.append(_piece([ell(hx + 190, hy - 10, 5, 3, 10)], (30, 40, 26), w, h, 409, edge=0.2))
    # eye bump
    ex, ey = hx - 10, hy - 56
    pcs.append(_piece([ell(ex, ey, 28, 24, 30)], CR, w, h, 410))
    pcs.append(_piece([ell(ex, ey - 2, 17, 15, 24)], (250, 226, 110), w, h, 411))
    pcs.append(_piece([ell(ex + g('look', 3), ey - 1, 4, 12, 16)], (24, 26, 20), w, h, 412, edge=0.2))
    lid = g('lid', 0.35)
    if lid > 0:
        pcs.append(_piece([[(ex - 22, ey - 22), (ex + 22, ey - 22), (ex + 22, ey - 18 + 34 * lid), (ex - 22, ey - 18 + 30 * lid)]], CR, w, h, 413))
    for (bx, by) in [(cx - 150, cy - 6), (hx - 10, hy + 10)]:
        pcs.append(brad(bx, by, w, h, 414))
    img = stack(pcs, w, h, sh=(3, 4), shr=2.5, sha=0.45)
    if flip: img = img[:, ::-1].copy(); cx = w - cx
    return img, (cx, cy)
