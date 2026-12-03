"""Code-drawn animated news scenes (no photos, ₹0). Each story gets a scene picked from its tag/headline/text
(fire, rain, fog, police, road accident, farm, power, money, school, health, election, water, body/crime, default),
plus keyword "pops": when a key word is spoken, its icon bounces in. All drawing on a 1080x1250 RGBA layer."""
import math, random
from PIL import ImageDraw

W, H = 1080, 1250
KEYS = [  # (scene, words) — first match on tag+headline+text wins for the scene
    ('fire', ['आग', 'जला', 'जलक', 'धुआँ', 'धुआं', 'दमकल', 'झुलस', 'fire']),
    ('rain', ['बारिश', 'वर्षा', 'बूंदाबांदी', 'आंधी', 'ओले', 'rain']),
    ('fog', ['कोहरा', 'कोहरे', 'धुंध', 'ठंड', 'सर्दी', 'शीत', 'fog', 'cold']),
    ('road', ['हादसा', 'हादसे', 'दुर्घटना', 'टक्कर', 'सड़क', 'बस', 'ट्रक', 'कार', 'बाइक', 'accident']),
    ('police', ['पुलिस', 'गिरफ्तार', 'चोरी', 'लूट', 'मामला', 'केस', 'नशा', 'नशे', 'तस्कर', 'शव', 'हत्या', 'अपराध', 'police']),
    ('power', ['बिजली', 'सोलर', 'सौर', 'ट्रांसफार्मर', 'कट', 'power']),
    ('farm', ['किसान', 'खेत', 'फसल', 'गेहूं', 'धान', 'मंडी', 'पराली', 'कृषि', 'खाद']),
    ('money', ['रुपये', 'रुपए', 'करोड़', 'लाख', 'कमाई', 'मुनाफा', 'बजट', 'दाम', 'कीमत', 'बैंक', 'पैसे']),
    ('school', ['स्कूल', 'कॉलेज', 'छात्र', 'परीक्षा', 'शिक्षा', 'यूनिवर्सिटी', 'पढ़ाई']),
    ('health', ['अस्पताल', 'डॉक्टर', 'इलाज', 'स्वास्थ्य', 'मरीज', 'दवा', 'कैंप']),
    ('vote', ['चुनाव', 'वोट', 'मतदाता', 'वोटर', 'पार्षद', 'विधायक', 'सरकार', 'मंत्री']),
    ('water', ['पानी', 'नहर', 'बाढ़', 'सप्लाई', 'सीवर', 'water']),
]
POP = {w: s for s, ws in KEYS for w in ws}


def _toks(txt): return [x.strip('.,!?।:;"\'()-') for x in txt.split()]
def _hit(tok, w): return tok == w or (len(w) >= 3 and tok.startswith(w))   # whole word / word-start only (no "सरकार" → "कार")


def detect(it):
    for field in ('headline', 'text', 'tag'):   # headline decides first, then spoken text, then tag
        toks = _toks(it.get(field, ''))
        for s, ws in KEYS:
            if any(_hit(tk, w) for tk in toks for w in ws): return s
    return 'none'


def pop_for(word):
    tk = _toks(word)[0] if word.strip() else ''
    for w, s in POP.items():
        if _hit(tk, w): return s
    return None


def _house(o, x, y, s, col=(30, 30, 45, 255), win=(255, 190, 60, 255)):
    o.rectangle([x - 150 * s, y - 160 * s, x + 150 * s, y], fill=col)
    o.polygon([(x - 185 * s, y - 155 * s), (x, y - 300 * s), (x + 185 * s, y - 155 * s)], fill=col)
    o.rectangle([x - 40 * s, y - 100 * s, x + 40 * s, y], fill=(15, 15, 20, 255))
    for wx in (-100, 70): o.rectangle([x + wx * s, y - 130 * s, x + (wx + 35) * s, y - 95 * s], fill=win)


def _flame(o, x, y, s, t, ph=0):
    for layer, (col, sc) in enumerate([((255, 80, 20, 230), 1.0), ((255, 160, 30, 235), 0.7), ((255, 235, 120, 240), 0.42)]):
        h = 230 * s * sc * (1 + 0.18 * math.sin(t * 11 + ph + layer)); w = 90 * s * sc
        sway = 22 * s * math.sin(t * 7 + ph)
        o.polygon([(x - w, y), (x - w * 0.7, y - h * 0.45), (x + sway, y - h), (x + w * 0.7, y - h * 0.5), (x + w, y)], fill=col)


def _cloud(o, x, y, s, col):
    for dx, dy, r in [(-90, 10, 70), (-20, -30, 95), (70, 0, 75), (130, 25, 55), (-150, 30, 50)]:
        o.ellipse([x + (dx - r) * s, y + (dy - r) * s, x + (dx + r) * s, y + (dy + r) * s], fill=col)


def _bolt(o, x, y, s, col=(255, 230, 60, 255)):
    o.polygon([(x, y), (x - 60 * s, y + 140 * s), (x - 5 * s, y + 140 * s), (x - 40 * s, y + 280 * s), (x + 70 * s, y + 100 * s), (x + 15 * s, y + 100 * s), (x + 45 * s, y)], fill=col)


def _coin(o, x, y, s, a=255):
    o.ellipse([x - 45 * s, y - 45 * s, x + 45 * s, y + 45 * s], fill=(255, 196, 40, a), outline=(190, 130, 0, a), width=max(1, int(6 * s)))
    o.text((x - 16 * s, y - 32 * s), '₹', fill=(150, 95, 0, a))


def _car(o, x, y, s, col):
    o.rounded_rectangle([x - 110 * s, y - 50 * s, x + 110 * s, y], radius=int(18 * s), fill=col)
    o.polygon([(x - 65 * s, y - 50 * s), (x - 35 * s, y - 95 * s), (x + 45 * s, y - 95 * s), (x + 75 * s, y - 50 * s)], fill=col)
    for wx in (-65, 65): o.ellipse([x + (wx - 26) * s, y - 26 * s, x + (wx + 26) * s, y + 26 * s], fill=(20, 20, 25, 255))


def icon(o, kind, x, y, s, t):
    """Small badge icon for keyword pops."""
    o.ellipse([x - 120 * s, y - 120 * s, x + 120 * s, y + 120 * s], fill=(255, 255, 255, 235))
    if kind == 'fire': _flame(o, x, y + 75 * s, s * 0.6, t)
    elif kind == 'rain':
        _cloud(o, x, y - 20 * s, s * 0.55, (120, 140, 170, 255))
        for i in range(5): o.line([(x - 60 * s + i * 30 * s, y + 30 * s), (x - 70 * s + i * 30 * s, y + 80 * s)], fill=(40, 120, 230, 255), width=max(1, int(8 * s)))
    elif kind == 'fog': [o.rounded_rectangle([x - 90 * s, y + (i * 40 - 60) * s, x + 90 * s, y + (i * 40 - 40) * s], radius=int(10 * s), fill=(150, 160, 175, 255)) for i in range(4)]
    elif kind == 'road': _car(o, x, y + 40 * s, s * 0.7, (220, 40, 40, 255))
    elif kind == 'police':
        o.rounded_rectangle([x - 40 * s, y - 70 * s, x + 40 * s, y - 20 * s], radius=int(12 * s), fill=(220, 30, 40, 255) if int(t * 6) % 2 else (30, 90, 230, 255))
        o.polygon([(x - 80 * s, y + 70 * s), (x, y - 20 * s), (x + 80 * s, y + 70 * s)], fill=(20, 40, 110, 255))
    elif kind == 'power': _bolt(o, x + 5 * s, y - 100 * s, s * 0.7)
    elif kind == 'farm':
        for i in range(5): o.line([(x - 70 * s + i * 35 * s, y + 80 * s), (x - 70 * s + i * 35 * s + 10 * s * math.sin(t * 3 + i), y - 40 * s)], fill=(60, 150, 40, 255), width=max(1, int(9 * s)))
        for i in range(5): o.ellipse([x - 82 * s + i * 35 * s, y - 75 * s, x - 58 * s + i * 35 * s, y - 35 * s], fill=(230, 180, 40, 255))
    elif kind == 'money': _coin(o, x, y, s * 1.4)
    elif kind == 'school':
        o.polygon([(x - 90 * s, y - 20 * s), (x, y - 80 * s), (x + 90 * s, y - 20 * s), (x, y + 40 * s)], fill=(20, 40, 110, 255))
        o.rectangle([x - 50 * s, y + 10 * s, x + 50 * s, y + 70 * s], fill=(20, 40, 110, 255))
    elif kind == 'health':
        o.rectangle([x - 25 * s, y - 80 * s, x + 25 * s, y + 80 * s], fill=(220, 30, 40, 255)); o.rectangle([x - 80 * s, y - 25 * s, x + 80 * s, y + 25 * s], fill=(220, 30, 40, 255))
    elif kind == 'vote':
        o.rectangle([x - 80 * s, y - 10 * s, x + 80 * s, y + 80 * s], fill=(20, 40, 110, 255)); o.rectangle([x - 40 * s, y - 80 * s, x + 40 * s, y - 20 * s], fill=(255, 255, 255, 255), outline=(20, 40, 110, 255), width=max(1, int(5 * s)))
        o.line([(x - 25 * s, y - 50 * s), (x - 5 * s, y - 30 * s), (x + 30 * s, y - 70 * s)], fill=(0, 150, 70, 255), width=max(1, int(9 * s)))
    elif kind == 'water':
        o.polygon([(x, y - 90 * s), (x - 60 * s, y + 10 * s), (x + 60 * s, y + 10 * s)], fill=(40, 130, 230, 255)); o.ellipse([x - 60 * s, y - 40 * s, x + 60 * s, y + 80 * s], fill=(40, 130, 230, 255))


def scene(o, kind, t, p, rnd_seed=1):
    """Full animated scene on the story background (layer o = ImageDraw on RGBA 1080x1250)."""
    R = random.Random(rnd_seed)
    gy = 980  # ground line
    if kind == 'fire':
        o.rectangle([0, gy, W, H], fill=(25, 20, 30, 255)); _house(o, 540, gy, 1.5, win=(255, 120, 30, 255))
        for i, x in enumerate([330, 470, 600, 730]): _flame(o, x, gy - 180 + (i % 2) * 40, 1.1 + 0.2 * (i % 2), t, i * 1.7)
        for i in range(40):   # sparks + smoke
            k = (t * 0.6 + i / 40) % 1; x = 540 + R.uniform(-260, 260) + 40 * math.sin(t * 2 + i); y = gy - 300 - k * 700
            o.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 200 - int(120 * k), 60, int(255 * (1 - k))))
        for i in range(6):
            k = (t * 0.25 + i / 6) % 1; r = 90 + 160 * k; x = 540 + 120 * math.sin(i); y = gy - 420 - k * 600
            o.ellipse([x - r, y - r, x + r, y + r], fill=(60, 60, 70, int(110 * (1 - k))))
    elif kind == 'rain':
        if int(t * 1.3) % 5 == 0 and (t * 1.3) % 1 < 0.12: o.rectangle([0, 0, W, H], fill=(255, 255, 255, 70)); _bolt(o, 700, 160, 1.4)
        for i, (x, y) in enumerate([(250, 200), (650, 150), (900, 260), (450, 300)]): _cloud(o, x + 25 * math.sin(t * 0.5 + i), y, 1.6, (70, 85, 110, 245))
        for i in range(120):
            x = R.uniform(0, W); sp = R.uniform(900, 1300); y = (R.uniform(0, H) + t * sp) % (H - 250) + 250
            o.line([(x, y), (x - 12, y + 45)], fill=(180, 210, 255, 170), width=4)
        o.rectangle([0, gy + 80, W, H], fill=(40, 55, 80, 255))
        for i in range(6):
            k = (t * 0.8 + i / 6) % 1; x = 120 + i * 170; r = 10 + 70 * k
            o.ellipse([x - r, gy + 140 - r * 0.25, x + r, gy + 140 + r * 0.25], outline=(200, 220, 255, int(200 * (1 - k))), width=3)
    elif kind == 'fog':
        for i in range(7): x = 80 + i * 160; o.polygon([(x, gy), (x - 40, gy - 200 - (i % 3) * 60), (x + 40, gy)], fill=(60, 75, 90, 200))
        o.rectangle([0, gy, W, H], fill=(70, 80, 95, 255))
        for i in range(9):
            y = 250 + i * 95; off = (t * (25 + i * 7)) % 1400 - 300
            o.rounded_rectangle([off - 700, y, off + 400, y + 70], radius=35, fill=(225, 230, 240, 70))
        o.ellipse([800, 150, 960, 310], fill=(255, 250, 230, 90))
    elif kind == 'road':
        o.polygon([(380, 330), (700, 330), (W + 300, H), (-300, H)], fill=(45, 45, 55, 255))
        for i in range(8):
            k = (t * 0.9 + i / 8) % 1; y = 340 + (H - 340) * k ** 2; w = 6 + 30 * k; h = 20 + 120 * k
            o.rectangle([540 - w / 2, y, 540 + w / 2, y + h], fill=(255, 220, 60, 255))
        _car(o, 360 + 10 * math.sin(t * 9), 980, 1.6, (200, 40, 40, 255)); _car(o, 760, 900, 1.3, (40, 90, 200, 255))
        if int(t * 3) % 2: o.polygon([(540, 470), (470, 590), (610, 590)], fill=(255, 200, 0, 255))
    elif kind == 'police':
        for i, (x, w, h) in enumerate([(120, 200, 420), (360, 240, 560), (640, 220, 480), (880, 220, 380)]):
            o.rectangle([x - w / 2, gy - h, x + w / 2, gy], fill=(22, 28, 50, 255))
            for wy in range(int(gy - h + 40), int(gy - 40), 70):
                for wx in (x - w / 4, x + w / 4): o.rectangle([wx - 20, wy, wx + 20, wy + 35], fill=(255, 210, 90, 200) if (int(wx + wy) // 7) % 3 else (40, 50, 80, 255))
        o.rectangle([0, gy, W, H], fill=(20, 24, 40, 255))
        a = int(t * 4) % 2; o.polygon([(540, 820), (0, 300), (0, 700)], fill=(255, 30, 40, 70) if a else (30, 90, 255, 70)); o.polygon([(540, 820), (W, 300), (W, 700)], fill=(30, 90, 255, 70) if a else (255, 30, 40, 70))
        o.rounded_rectangle([470, 800, 610, 850], radius=14, fill=(255, 40, 40, 255) if a else (40, 100, 255, 255))
        for i in range(3): o.line([(0, gy + 40 + i * 70), (W, gy + 10 + i * 70)], fill=(255, 210, 0, 255), width=22)
    elif kind == 'power':
        for x in (250, 830):
            o.polygon([(x - 70, gy), (x, 330), (x + 70, gy)], outline=(200, 210, 230, 255), width=10); o.line([(x - 120, 420), (x + 120, 420)], fill=(200, 210, 230, 255), width=10)
        for i in range(3): o.line([(130, 420 + i * 6), (950, 420 + i * 6)], fill=(170, 180, 200, 255), width=4)
        if (t * 2) % 1 < 0.25: _bolt(o, 560, 450, 1.2)
        o.rectangle([0, gy, W, H], fill=(30, 35, 60, 255))
        for i in range(5): o.rectangle([150 + i * 170, gy + 60, 290 + i * 170, gy + 160], fill=(30, 70, 160, 255), outline=(150, 190, 255, 255), width=4)
        o.ellipse([860, 130, 1010, 280], fill=(255, 220, 80, 230))
    elif kind == 'farm':
        o.ellipse([780, 130, 960, 310], fill=(255, 210, 70, 240))
        for i in range(12):
            a = t * 0.3 + i * math.pi / 6; o.line([(870 + 110 * math.cos(a), 220 + 110 * math.sin(a)), (870 + 150 * math.cos(a), 220 + 150 * math.sin(a))], fill=(255, 210, 70, 200), width=6)
        o.rectangle([0, 760, W, H], fill=(120, 150, 50, 255))
        for row in range(6):
            y = 780 + row * 75
            for i in range(14):
                x = i * 80 + (row % 2) * 40; sw = 14 * math.sin(t * 2.2 + i * 0.6 + row)
                o.line([(x, y + 60), (x + sw, y)], fill=(90, 120, 30, 255), width=6); o.ellipse([x + sw - 10, y - 26, x + sw + 10, y + 4], fill=(230, 190, 60, 255))
    elif kind == 'money':
        for i, h in enumerate([200, 300, 260, 420, 520]):
            hh = h * min(1, p / 2 + i * 0.05); o.rectangle([160 + i * 160, gy - hh, 260 + i * 160, gy], fill=(40, 180, 100, 230))
        o.line([(160, gy - 240), (420, gy - 330), (580, gy - 300), (900, gy - 560)], fill=(255, 220, 60, 255), width=10)
        for i in range(16):
            k = (t * 0.5 + i / 16) % 1; _coin(o, 80 + (i * 67) % 920, 120 + k * 900, 0.8, int(255 * (1 - k * 0.6)))
        o.rectangle([0, gy, W, H], fill=(25, 40, 70, 255))
    elif kind == 'school':
        o.rectangle([200, 560, 880, gy], fill=(200, 120, 80, 255)); o.polygon([(160, 570), (540, 380), (920, 570)], fill=(150, 60, 50, 255))
        for r in range(2):
            for c in range(5): o.rectangle([250 + c * 125, 640 + r * 150, 320 + c * 125, 720 + r * 150], fill=(255, 230, 150, 255))
        o.rectangle([0, gy, W, H], fill=(90, 140, 70, 255))
        a = 20 * math.sin(t * 2); o.line([(540, 380), (540, 260)], fill=(80, 80, 80, 255), width=6); o.polygon([(540, 260), (640 + a, 285), (540, 310)], fill=(255, 140, 0, 255))
    elif kind == 'health':
        o.rectangle([260, 480, 820, gy], fill=(235, 240, 248, 255)); o.rectangle([500, 380, 580, 560], fill=(220, 30, 40, 255)); o.rectangle([450, 430, 630, 510], fill=(220, 30, 40, 255))
        o.rectangle([0, gy, W, H], fill=(40, 60, 100, 255)); pts = []
        for x in range(0, W, 12):
            ph = ((x / W) * 3 - t * 0.8) % 1; y = 1120 - (110 if 0.45 < ph < 0.5 else -50 if 0.5 < ph < 0.55 else 0)
            pts.append((x, y))
        o.line(pts, fill=(80, 255, 140, 255), width=8)
    elif kind == 'vote':
        o.rectangle([340, 640, 740, gy], fill=(20, 40, 110, 255)); o.rectangle([470, 620, 610, 650], fill=(10, 20, 60, 255))
        k = (t * 0.7) % 1; y = 300 + 340 * min(1, k * 1.4)
        if k < 0.75: o.rectangle([470, y - 120, 610, y], fill=(255, 255, 255, 255)); o.line([(500, y - 60), (525, y - 35), (580, y - 95)], fill=(0, 150, 70, 255), width=12)
        o.rectangle([0, gy, W, H], fill=(30, 35, 60, 255))
    elif kind == 'water':
        for i in range(6):
            y = 700 + i * 90
            pts = [(x, y + 25 * math.sin(x / 90 + t * 2.5 + i)) for x in range(0, W + 30, 30)]
            o.polygon(pts + [(W, H), (0, H)], fill=(30 + i * 8, 110 + i * 10, 200 + i * 6, 120))
        for i in range(10):
            k = (t * 0.9 + i / 10) % 1; x = 100 + i * 95; y = 250 + k * 420
            o.ellipse([x - 12, y - 18, x + 12, y + 18], fill=(150, 200, 255, int(255 * (1 - k))))
