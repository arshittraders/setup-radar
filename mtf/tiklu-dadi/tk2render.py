# Tiklu "Dadi ka gym" — v2 look: painted village room, one wide stage, family reacting. Same VO, beats and SFX as tkrender.py.
import sys, os, math, subprocess, wave, numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0], 'unused'] + sys.argv[1:] if __name__ != '__main__' else sys.argv
import tkrender as R
from tkrender import WORDS, KEY, STARTS, DUR, END, NF, FPS, talk, T_FLEX, T_POP, T_POINT, T_FALL, T_LIFT, T_WALK, T_CU, burst, speedlines
from draw import W, H, S, ease
from tk import cylinder, tiklu, dadi, lift_hands, F
from bg2 import room2, papa, sister

OUTF = os.environ.get('OUT', 'tiklu-dadi-v2.mp4')
ROOM = room2()
def layer(): im = Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def comp(b, im):
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32); al = a[..., 3:4] / 255; return b * (1 - al) + a[..., :3] * al
def zoom(fr, z, cx, cy, dx=0, dy=0):
    if z <= 1.001 and dx == 0 and dy == 0: return fr
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); w, h = W / z, H / z
    x0 = min(max(cx - w / 2 + dx, 0), W - w); y0 = min(max(cy - h / 2 + dy, 0), H - h)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)

K = 0.62; FY = 1085            # character scale / feet line on the carpet
TX0, CX, DX0 = 190, 350, 540   # Tiklu start, cylinder, Dadi start
T_GO = STARTS[2] - 0.6         # Tiklu walks to the cylinder

def stage(t):
    fr = ROOM.copy(); L, d = layer()
    # --- papa on the sofa (background layer)
    if t < STARTS[2] + 1.5: ps = 'read'
    elif t < T_FALL + 0.15: ps = 'peek'
    elif t < T_LIFT - 0.1: ps = 'laugh'
    elif t < STARTS[4]: ps = 'peek'
    else: ps = 'laugh'
    papa(d, 470, 690, ps, t, k=0.62)
    # --- Dadi: stands, points, walks to cylinder, lifts, walks out through the door (into depth)
    dk, dx, dy, dpose, dmood = K, DX0, FY, 'stand', 'flat'
    if t >= T_POINT: dpose = 'point'
    if t >= STARTS[2]: dpose = 'hip'
    cyl_in_hand = False
    if t >= T_FALL + 0.4:  # walks to the cylinder
        u = ease((t - (T_FALL + 0.4)) / 0.45); dx = DX0 + (CX + 110 - DX0) * u; dpose = 'stand'
    if t >= T_LIFT:
        cyl_in_hand = True; dpose = 'carry'; dmood = 'smug' if talk(3, t) < 0.15 else 'flat'
        dx = CX + 110
    if t >= T_WALK:
        u = ease((t - T_WALK) / 2.6)
        dx = CX + 110 + (668 - CX - 110) * u; dy = FY + (735 - FY) * u; dk = K * (1 - 0.42 * u)
    bob = 5 * abs(math.sin(t * 7)) * (T_WALK <= t < T_WALK + 2.6)
    exited = t > T_WALK + 2.6
    # --- cylinder on the floor (until Dadi lifts it)
    if not cyl_in_hand:
        wob = 0.03 * math.sin(t * 40) * (STARTS[2] <= t < T_FALL)
        top = cylinder(d, CX, FY + 8, k=0.52, ang=wob)
    # --- Tiklu
    if t < T_GO:
        jump = -24 * math.sin(min(1, max(0, (t - T_FLEX) / 0.25)) * math.pi) if t >= T_FLEX else 0
        pump = 0.0 if t < T_POP else min(1, (t - T_POP) / 0.15)
        tiklu(d, TX0, FY - 6 + jump, mood='smug', pose='flex' if t >= T_FLEX else 'stand', k=K, talk=talk(0, t), red=0.25 * pump, t=t)
        burst(d, TX0 - 93, FY - 6 - K * 290, T_POP, t, r=36); burst(d, TX0 + 93, FY - 6 - K * 290, T_POP + 0.05, t, r=36)
    elif t < STARTS[2]:
        u = ease((t - T_GO) / 0.55)
        tiklu(d, TX0 + (CX - TX0) * u, FY - 6 - 10 * abs(math.sin(u * 9)), mood='smug', pose='stand', k=K, t=t)
    elif t < T_FALL:
        effort = min(1, (t - STARTS[2]) / 3.5); sh = 3 * math.sin(t * 55) * (0.4 + effort)
        tiklu(d, CX + sh, FY - 6, mood='strain', pose='lift', k=K, red=0.15 + 0.7 * effort, t=t)
        top = cylinder(d, CX, FY + 8, k=0.52, ang=0.03 * math.sin(t * 40) * effort)
        lift_hands(d, CX + sh, top[1] + 8, k=K)
    else:
        mood = 'sheep' if t >= T_CU else 'shock'; pose = 'sheep' if t >= T_CU else 'sitshock'
        tiklu(d, CX - 90, FY - 6, mood=mood, pose=pose, k=K, sit=True, t=t, talk=talk(4, t))
        burst(d, CX - 90, FY - 30, T_FALL + 0.12, t, r=48, col=(255, 255, 255, 255))
    # --- Dadi drawn after Tiklu (she is further right / walks past)
    if not exited:
        hand = dadi(d, dx, dy - bob, mood=dmood, pose=dpose, k=dk, talk=talk(1, t) + talk(3, t), flip=True if t < T_LIFT else False)
        if cyl_in_hand:
            lift = ease((t - T_LIFT) / 0.25); ck = 0.52 * dk / K
            cy0 = FY + 8; cy1 = hand[1] + 14 * dk / K
            cylinder(d, hand[0], cy0 + (cy1 - cy0) * lift, k=ck)
            speedlines(d, hand[0], hand[1], T_LIFT, t)
            burst(d, hand[0], hand[1] - 120 * ck / 0.52, T_LIFT + 0.2, t, r=56)
    # --- little sister in front
    if t < T_FALL: ss = 'watch'
    elif t < T_LIFT: ss = 'giggle'
    elif t < T_LIFT + 1.2: ss = 'gasp'
    elif t < STARTS[4]: ss = 'watch'
    else: ss = 'giggle'
    sister(d, 112, 1200, ss, t, k=0.6)
    fr = comp(fr, L)
    # gentle camera: still wide most of the time; small push during the strain, settle on Tiklu at the end
    if STARTS[2] <= t < T_FALL:
        e = min(1, (t - STARTS[2]) / 3.5); fr = zoom(fr, 1 + 0.16 * e, CX + 20, 900, dx=2 * math.sin(t * 47) * e)
    elif T_FALL <= t < T_FALL + 0.35:
        fr = zoom(fr, 1.16, CX + 20, 900, dx=8 * math.sin(t * 80) * (1 - (t - T_FALL) / 0.35))
    elif T_FALL + 0.35 <= t < T_FALL + 0.85:
        fr = zoom(fr, 1.16 - 0.16 * ease((t - T_FALL - 0.35) / 0.5), CX + 20, 900)
    elif t >= T_CU:
        fr = zoom(fr, 1 + 0.42 * ease((t - T_CU) / 0.7), CX - 90, 900)
    return fr

def caption(fr, t):
    cur = None
    for i, ws in enumerate(WORDS):
        if ws[0][0] - 0.05 <= t <= ws[-1][1] + 0.35:
            idx = max([k for k, w in enumerate(ws) if w[0] <= t] or [0]); cur = (i, ws, idx)
    if not cur: return fr
    i, ws, idx = cur; start = (idx // 3) * 3; chunk = ws[start:start + 3]
    im = Image.fromarray(np.clip(fr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    f0 = F(66); widths = [d.textlength(w[2] + ' ', font=f0) for w in chunk]
    x = (W - sum(widths)) / 2; y = 168
    for (a, b, w), wd in zip(chunk, widths):
        if a > t: x += wd; continue
        pop = 1 + 0.16 * max(0, 1 - (t - a) / 0.12); f = f0 if pop < 1.02 else F(int(66 * pop))
        d.text((x, y - (f.size - 66) / 2), w, font=f, fill=(255, 214, 40) if w in KEY[i] else (255, 255, 255), stroke_width=8, stroke_fill=(30, 16, 8))
        x += wd
    return np.asarray(im, np.float32)

def frame(n):
    t = n / FPS
    fr = caption(stage(t), t)
    if t > END - 0.3: fr = fr * max(0, (END - t) / 0.3)
    return np.clip(fr, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    if os.environ.get('ONLY'):
        for ts in os.environ['ONLY'].split(','): Image.fromarray(frame(int(float(ts) * FPS))).save(f'{HERE}/v_{ts}.png')
        sys.exit()
    mix = f'{HERE}/tkmix.wav'   # identical soundtrack to v1 (same VO + SFX beats)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', mix,
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
                           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUTF], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(2) as p:
        for k, fr in enumerate(p.imap(frame, range(NF), chunksize=4)): ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait(); print('done', OUTF, END)
