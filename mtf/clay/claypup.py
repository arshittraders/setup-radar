# Plasticine monkey + crocodile, same pose vocabulary as the paper puppets.
import math, numpy as np
from clay import Sculpt, shade, E, POLY, TUBE, MANY

FUR, FUR_D, FACE, BELLYC = (150, 88, 48), (118, 66, 36), (236, 196, 150), (244, 214, 170)
WHITE, BLACK, PINK = (246, 244, 236), (26, 22, 22), (150, 50, 60)
GREEN, GREEN_D, GREEN_L, CBELLY = (84, 146, 64), (60, 112, 48), (118, 176, 82), (212, 206, 138)
YEL = (246, 214, 70)

def _arm(x0, y0, ang, L):
    x1 = x0 - math.sin(ang) * L * 0.55; y1 = y0 + math.cos(ang) * L * 0.55
    x2 = x0 - math.sin(ang) * L; y2 = y0 + math.cos(ang) * L
    return [(x0, y0), (x1, y1), (x2, y2)], (x2, y2)

def monkey(pose, boil=0):
    w, h = 360, 440; cx, cy = 180, 300
    g = pose.get; sq = g('squash', 1.0)
    S = Sculpt(w, h)
    # tail
    tw = g('tail', 0.0); pts = []
    for i in range(16):
        u = i / 15; a = math.pi * (0.2 + 1.5 * u) + tw * 0.4 * math.sin(u * 3)
        r = 70 * (1 - 0.5 * u); pts.append((cx - 40 - 40 * u + math.cos(a) * r * 0.7, cy - 10 - 70 * u + math.sin(a) * r * 0.6))
    S.add(TUBE(pts, 14), FUR_D, 7, z=0, seed=1)
    # back limbs
    arm_b, hb = _arm(cx - 34, cy - 70 * sq, g('arm_b', 0.3), 70)
    S.add(TUBE(arm_b, 22), FUR_D, 11, z=2, seed=2); S.add(E(hb[0], hb[1], 12, 11), FACE, 10, z=4, seed=3)
    leg_b, fb = _arm(cx - 24, cy + 6, g('leg_b', 0.2), 62)
    S.add(TUBE(leg_b, 24), FUR_D, 12, z=2, seed=4); S.add(E(fb[0] + 8, fb[1], 20, 10), FACE, 9, z=4, seed=5)
    # body + belly
    S.add(E(cx, cy - 40 * sq, 52, 66 * sq), FUR, 46, z=8, seed=6)
    S.add(E(cx + 6, cy - 30 * sq, 33, 45 * sq), BELLYC, 16, z=60, seed=7, flat=8)
    # front leg
    leg_f, ff = _arm(cx + 20, cy + 8, g('leg_f', -0.2), 62)
    S.add(TUBE(leg_f, 24), FUR, 12, z=16, seed=8); S.add(E(ff[0] + 8, ff[1], 20, 10), FACE, 9, z=20, seed=9)
    # head
    hx, hy = cx + 4 + 30 * math.sin(g('head', 0.0)), cy - 132 * sq
    for s_ in (-1, 1):
        S.add(E(hx + s_ * 60, hy + 4, 23, 25), FUR, 16, z=40, seed=10)
        S.add(E(hx + s_ * 60, hy + 4, 12, 14), FACE, 8, z=52, seed=11, flat=4)
    S.add(E(hx, hy, 58, 56), FUR, 52, z=42, seed=12)
    S.add(MANY([E(hx - 18, hy - 6, 23, 21), E(hx + 18, hy - 6, 23, 21), E(hx, hy + 18, 38, 26)]), FACE, 20, z=78, seed=13, flat=16)
    lx = g('look', 2)
    if g('blink', False):
        for s_ in (-1, 1): S.carve(E(hx + s_ * 18, hy - 5, 10, 2.5), BLACK, depth=3)
    else:
        for s_ in (-1, 1):
            S.add(E(hx + s_ * 18, hy - 6, 11, 12), WHITE, 10, z=88, seed=14, lump=0.3)
            S.add(E(hx + s_ * 18 + lx, hy - 4, 5.5, 6), BLACK, 5, z=98, seed=15, lump=0.1)
    for s_ in (-1, 1): S.carve(E(hx + s_ * 5, hy + 10, 2.5, 2), (60, 36, 26), depth=3)
    mo = g('mouth', 0.0)
    if mo > 0.05: S.carve(E(hx, hy + 26, 14, 5 + 10 * mo), PINK, depth=7)
    else: S.carve(MANY([TUBE([(hx - 14, hy + 22), (hx, hy + 28), (hx + 14, hy + 22)], 4)]), (90, 44, 36), depth=4)
    # front arm on top
    arm_f, hf = _arm(cx + 36, cy - 74 * sq, g('arm_f', -0.3), 72)
    S.add(TUBE(arm_f, 22), FUR, 11, z=58, seed=16); S.add(E(hf[0], hf[1], 13, 12), FACE, 10, z=62, seed=17)
    if g('fruit', False): S.add(E(hf[0], hf[1] - 15, 9, 11), (84, 30, 96), 9, z=70, seed=18, gloss=0.8, lump=0.2)
    return shade(S, boil_seed=boil), (cx, cy + 66)

def croc(pose, boil=0):
    w, h = 760, 320; cx, cy = 330, 200
    g = pose.get
    S = Sculpt(w, h)
    ta = g('tail', 0.0); tp = []
    for i in range(12):
        u = i / 11; tp.append((cx - 140 - u * 190, cy - 4 + math.sin(u * 3 + ta) * 16 * u))
    S.add(TUBE(tp[:6], 44), GREEN_D, 20, z=0, seed=21); S.add(TUBE(tp[5:], 24), GREEN_D, 12, z=0, seed=22)
    S.add(E(cx + 10, cy - 6, 185, 44), GREEN, 40, z=6, seed=23)
    for i in range(10):   # ridge bumps
        x = cx - 140 + i * 30; S.add(E(x, cy - 44, 10, 9), GREEN_D, 9, z=34, seed=24 + i)
    r = np.random.default_rng(4)
    for i in range(12):   # scale bumps
        S.add(E(cx - 130 + i * 25 + r.uniform(-4, 4), cy - 16 + r.uniform(-8, 8), 8, 6), GREEN_L, 6, z=38, seed=40 + i)
    jaw = g('jaw', 0.0); hx, hy = cx + 160, cy - 20
    ja = jaw * 0.3
    lj = [(hx - 10, hy + 18), (hx + 90 * math.cos(ja), hy + 18 + 90 * math.sin(ja)), (hx + 185 * math.cos(ja), hy + 18 + 185 * math.sin(ja))]
    S.add(TUBE(lj, 26), CBELLY, 13, z=10, seed=50)
    for i in range(7):
        u = 0.15 + i * 0.12; x = hx + 185 * u * math.cos(ja); y = hy + 18 + 185 * u * math.sin(ja) - 13
        S.add(POLY([(x - 6, y + 4), (x, y - 9), (x + 6, y + 4)]), WHITE, 5, z=24, seed=51, lump=0.1)
    if jaw > 0.1: S.carve(POLY([(hx, hy + 10), (hx + 180, hy + 8), (hx + 180 * math.cos(ja), hy + 14 + 180 * math.sin(ja))]), PINK, depth=6)
    S.add(TUBE([(hx - 30, hy - 14), (hx + 90, hy - 6), (hx + 196, hy + 2)], 38), GREEN, 19, z=22, seed=52)
    for i in range(7):
        x = hx + 20 + i * 25; S.add(POLY([(x - 6, hy + 10), (x, hy + 23), (x + 6, hy + 10)]), WHITE, 5, z=30, seed=53, lump=0.1)
    for s_ in (0, 1): S.carve(E(hx + 186, hy - 4 + s_ * 6, 3, 2), (30, 40, 26), depth=3)
    ex, ey = hx - 16, hy - 40
    S.add(E(ex, ey, 26, 22), GREEN, 20, z=40, seed=54)
    S.add(E(ex, ey - 2, 15, 13), YEL, 12, z=56, seed=55, gloss=0.6, lump=0.2)
    S.add(E(ex + g('look', 3), ey - 1, 3.5, 10), BLACK, 4, z=66, seed=56, lump=0.1, gloss=0.8)
    lid = g('lid', 0.35)
    if lid > 0: S.add(POLY([(ex - 22, ey - 24), (ex + 22, ey - 24), (ex + 22, ey - 16 + 26 * lid), (ex - 22, ey - 16 + 22 * lid)]), GREEN, 10, z=62, seed=57)
    img = shade(S, boil_seed=boil)
    if g('flip', False): img = img[:, ::-1].copy(); cx = w - cx
    return img, (cx, cy)
