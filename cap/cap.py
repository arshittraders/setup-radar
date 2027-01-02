#!/usr/bin/env python3
"""Kiwtech Caption Studio renderer (free): own video -> word-timed captions in one of 20 styles.
usage: cap.py SRC OUT THUMB OPTS_JSON [WORDS_JSON]
  OPTS: {style:1-20, pos:top|middle|bottom, behind:bool, fx:none|zoom|pop|vintage|bw|bar, script:auto|roman, words:1-4}
  WORDS_JSON (optional, for tests): [{"w":"text","s":0.0,"e":0.4}, ...]  otherwise faster-whisper makes them.
Prints one JSON line {dur, words} on success. Fonts from cap/fonts (fetched by the workflow)."""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("CAP_FONTS", os.path.join(HERE, "fonts"))
DEV = re.compile(r"[\u0900-\u097F]")

def sh(*a, **k):
    r = subprocess.run(list(a), capture_output=True, text=True, **k)
    if r.returncode: raise RuntimeError(" ".join(a[:3]) + " -> " + r.stderr[-600:])
    return r.stdout

def probe(p):
    j = json.loads(sh("ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", p))
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = any(s["codec_type"] == "audio" for s in j["streams"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd: rot = abs(int(sd["rotation"]))
    rot = rot or abs(int((v.get("tags") or {}).get("rotate", 0) or 0))
    w, h = int(v["width"]), int(v["height"])
    if rot in (90, 270): w, h = h, w
    num, den = (v.get("avg_frame_rate") or "30/1").split("/"); fps = float(num) / float(den or 1) if float(den or 1) else 30
    return w, h, min(30, max(15, round(fps or 30))), float(j["format"].get("duration") or v.get("duration") or 0), a

# ---------- 20 styles (ASS colours are &HAABBGGRR) ----------
def C(rgb, a=0):  # "#RRGGBB" -> ASS
    rgb = rgb.lstrip("#"); return "&H%02X%s%s%s" % (a, rgb[4:6], rgb[2:4], rgb[0:2])
S = [
  # name, latin font, dev font, size%, text, highlight, outline, bord, shadow, box(None|colour), upper, mode
  ("Classic", "Poppins ExtraBold", "Mukta ExtraBold", 6.0, "#FFFFFF", "#FFFFFF", "#000000", 4, 0, None, False, "plain"),
  ("Yellow Pop", "Poppins ExtraBold", "Mukta ExtraBold", 6.4, "#FFFFFF", "#FFE600", "#000000", 5, 0, None, False, "hl"),
  ("Hormozi", "Anton", "Mukta ExtraBold", 7.6, "#FFFFFF", "#35F06A", "#000000", 6, 0, None, True, "hl"),
  ("Beast", "Bangers", "Kalam", 8.2, "#FFFFFF", "#FF2E2E", "#000000", 7, 3, None, True, "pop"),
  ("Black Box", "Poppins SemiBold", "Hind", 5.6, "#FFFFFF", "#FFE600", "#000000", 14, 0, "#000000", False, "hl"),
  ("White Box", "Poppins ExtraBold", "Mukta ExtraBold", 5.6, "#111111", "#E0245E", "#FFFFFF", 14, 0, "#FFFFFF", False, "hl"),
  ("Neon Pink", "Poppins ExtraBold", "Mukta ExtraBold", 6.4, "#FFFFFF", "#FF3FD8", "#B0007A", 4, 6, None, False, "hl"),
  ("Neon Cyan", "Bebas Neue", "Mukta ExtraBold", 8.0, "#E8FFFF", "#00F0FF", "#006B8F", 4, 6, None, True, "hl"),
  ("Karaoke", "Poppins ExtraBold", "Mukta ExtraBold", 6.2, "#FFFFFF", "#FFB000", "#000000", 4, 0, None, False, "kara"),
  ("One Word", "Anton", "Mukta ExtraBold", 11.0, "#FFFFFF", "#FFE600", "#000000", 7, 0, None, True, "one"),
  ("Subtle", "Poppins SemiBold", "Hind", 4.4, "#FFFFFF", "#FFFFFF", "#000000", 10, 0, "#000000@120", False, "plain"),
  ("Fire", "Archivo Black", "Mukta ExtraBold", 6.6, "#FFD23F", "#FF6A00", "#8A0000", 6, 2, None, True, "hl"),
  ("Comic", "Bangers", "Kalam", 7.6, "#FFE600", "#FFFFFF", "#000000", 6, 4, None, True, "pop"),
  ("Minimal", "Poppins SemiBold", "Hind", 5.0, "#FFFFFF", "#9BE7FF", "#000000", 2, 2, None, False, "lower"),
  ("Typewriter", "Poppins ExtraBold", "Mukta ExtraBold", 6.0, "#FFFFFF", "#FFFFFF", "#000000", 4, 0, None, False, "type"),
  ("Bounce", "Archivo Black", "Mukta ExtraBold", 6.6, "#FFFFFF", "#FFE600", "#000000", 6, 0, None, True, "bounce"),
  ("Red Word", "Poppins ExtraBold", "Mukta ExtraBold", 6.4, "#FFFFFF", "#FF3B3B", "#000000", 5, 0, None, False, "hl"),
  ("Green Bold", "Anton", "Mukta ExtraBold", 7.4, "#35F06A", "#FFFFFF", "#003B12", 6, 0, None, True, "hl"),
  ("Shadow", "Archivo Black", "Mukta ExtraBold", 6.6, "#FFFFFF", "#FFE600", "#000000", 0, 7, None, True, "hl"),
  ("Elegant", "DM Serif Display", "Rozha One", 7.0, "#FFF4D6", "#F5C451", "#3A2A00", 3, 2, None, False, "hl"),
]

def tc(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return "%d:%02d:%05.2f" % (h, m, s)

def roman(word):
    try:
        from indic_transliteration import sanscript
        from indic_transliteration.sanscript import transliterate
    except Exception:
        return word
    if not DEV.search(word): return word
    r = transliterate(word, sanscript.DEVANAGARI, sanscript.ITRANS)
    r = r.replace("~N", "n").replace(".N", "n").replace(".n", "n").replace("M", "n").replace("N", "n").replace(".h", "").replace("^", "").replace("~", "")
    r = r.lower().replace("aa", "a").replace("ii", "i").replace("uu", "u").replace("ee", "e").replace("oo", "o").replace("x", "ksh").replace("w", "v")
    if len(r) > 3 and r.endswith("a") and r[-2] not in "aeiou": r = r[:-1]
    return r

def chunks(words, n):
    out, cur = [], []
    for i, w in enumerate(words):
        gap = (w["s"] - words[i - 1]["e"]) if i else 0
        if cur and (len(cur) >= n or gap > 0.6): out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!।,]$", w["w"]) and len(cur) >= 1 and n > 1: out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def build_ass(words, W, H, dur, o):
    st = S[o["style"] - 1]; name, lat, dev, size, col, hl, oc, bord, shd, box, up, mode = st
    text_all = " ".join(w["w"] for w in words); is_dev = bool(DEV.search(text_all))
    font = dev if is_dev else lat; fs = round(min(W, H * 0.5625) * size / 100 * 2.3)   # size% of a 1080-wide frame
    al = {"top": 8, "middle": 5, "bottom": 2}[o["pos"]]; mv = round(H * (0.13 if o["pos"] == "top" else 0.2 if o["pos"] == "bottom" else 0))
    if o.get("behind"): al, mv = 8, round(H * 0.16)   # big text behind the head area
    if o.get("behind"): fs = round(fs * 1.5)
    bs, back = 1, C("#000000", 0x80)
    if box:
        bs = 3; bc, _, ba = box.partition("@"); back = C(bc, int(ba) if ba else 0); oc_ass = back
    else:
        oc_ass = C(oc)
    bold = -1 if font in ("Hind", "Kalam") else 0
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,{font},{fs},{C(col)},{C(hl)},{oc_ass},{back},{bold},0,0,0,100,100,0,0,{bs},{bord},{shd},{al},{round(W*0.07)},{round(W*0.07)},{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    def fmt(w): t = w["w"]; return t.upper() if up and not is_dev else (t.lower() if mode == "lower" and not is_dev else t)
    def esc(t): return t.replace("{", "(").replace("}", ")").replace("\\", "/")
    H_ = C(hl)
    n = 1 if mode == "one" else o["words"]
    cs = chunks(words, n)
    for ci, ch in enumerate(cs):
        end_ch = cs[ci + 1][0]["s"] if ci + 1 < len(cs) else min(dur, ch[-1]["e"] + 0.5)
        end_ch = max(end_ch, ch[-1]["e"] + 0.05) if ci + 1 >= len(cs) else end_ch
        if mode in ("plain", "lower"):
            ev.append((ch[0]["s"], end_ch, r"{\fad(60,40)}" + " ".join(esc(fmt(w)) for w in ch))); continue
        if mode == "kara":
            parts = []
            for i, w in enumerate(ch):
                k = max(1, round(((ch[i + 1]["s"] if i + 1 < len(ch) else w["e"]) - w["s"]) * 100)); parts.append(r"{\kf%d}" % k + esc(fmt(w)))
            ev.append((ch[0]["s"], end_ch, r"{\1c" + H_ + r"\2c" + C(col) + "}" + " ".join(parts)))   # \kf fills 2c -> 1c
            continue
        for i, w in enumerate(ch):
            s = w["s"]; e = ch[i + 1]["s"] if i + 1 < len(ch) else end_ch
            if e - s < 0.04: continue
            seg = []
            for j, x in enumerate(ch):
                t = esc(fmt(x))
                if mode == "type" and j > i: continue
                if j == i and mode != "type":
                    if mode in ("pop", "one"): seg.append(r"{\c" + H_ + r"\fscx70\fscy70\t(0,90,\fscx112\fscy112)\t(90,160,\fscx100\fscy100)}" + t + r"{\r}")
                    elif mode == "bounce": seg.append(r"{\c" + H_ + r"\fscx125\fscy125}" + t + r"{\r}")
                    else: seg.append(r"{\c" + H_ + "}" + t + r"{\r}")
                else: seg.append(t)
            lead = r"{\fad(50,0)}" if i == 0 else ""
            if mode == "one": lead = ""
            ev.append((s, e, lead + " ".join(seg)))
    lines = [head] + [f"Dialogue: 0,{tc(a)},{tc(b)},C,,0,0,0,,{t}" for a, b, t in ev]
    return "\n".join(lines) + "\n"

def transcribe(wav, script):
    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get("CAP_MODEL", "small"), device="cpu", compute_type="int8")
    segs, info = m.transcribe(wav, vad_filter=True, word_timestamps=True, beam_size=5,
                              initial_prompt="नमस्ते दोस्तों, आज हम बात करेंगे।" if os.environ.get("CAP_HI_HINT", "1") == "1" else None)
    out = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if not t: continue
            out.append({"w": roman(t) if script == "roman" else t, "s": round(w.start, 2), "e": round(w.end, 2)})
    return out, info.language

FX = {
    "none": "", "pop": "eq=contrast=1.10:saturation=1.35:brightness=0.02,unsharp=5:5:0.6",
    "vintage": "curves=preset=vintage,vignette=PI/5,noise=alls=7:allf=t", "bw": "hue=s=0,eq=contrast=1.15",
}

def main():
    src, out, thumb, opts = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
    o = {"style": 1, "pos": "bottom", "behind": False, "fx": "none", "script": "auto", "words": 3}; o.update(opts or {})
    o["style"] = min(20, max(1, int(o["style"]))); o["words"] = min(4, max(1, int(o["words"])))
    w0, h0, fps, dur, has_a = probe(src); dur = min(dur, 90.0)
    W = min(1080, w0 - w0 % 2) if w0 <= h0 else min(1920, w0 - w0 % 2); H = round(h0 * W / w0 / 2) * 2
    td = tempfile.mkdtemp(prefix="cap"); pre = os.path.join(td, "pre.mp4")
    vf = [f"scale={W}:{H}:flags=lanczos", f"fps={fps}"]
    if o["fx"] == "zoom": vf += [f"scale=w='trunc({W}*(1+0.12*t/{dur:.2f})/2)*2':h=-2:eval=frame", f"crop={W}:{H}"]
    if FX.get(o["fx"]): vf.append(FX[o["fx"]])
    sh("ffmpeg", "-v", "error", "-y", "-t", f"{dur:.2f}", "-i", src, "-vf", ",".join(vf), "-an", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", pre)
    if len(sys.argv) > 5: words, lang = json.load(open(sys.argv[5])), "test"
    elif has_a:
        wav = os.path.join(td, "a.wav"); sh("ffmpeg", "-v", "error", "-y", "-t", f"{dur:.2f}", "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav)
        words, lang = transcribe(wav, o["script"])
    else: words, lang = [], "none"
    assf = os.path.join(td, "c.ass"); open(assf, "w", encoding="utf-8").write(build_ass(words, W, H, dur, o) if words else build_ass([{"w": " ", "s": 0, "e": 0.1}], W, H, dur, o))
    fd = FONTS.replace("\\", "/").replace(":", "\\:"); af = assf.replace(":", "\\:")
    bar = f",drawbox=x=0:y=0:w='iw*t/{dur:.2f}':h={max(8, H // 160)}:color=0xFFD400@1:t=fill" if o["fx"] == "bar" else ""
    ain = ["-t", f"{dur:.2f}", "-i", src] if has_a else []
    amap = ["-map", "1:a:0?", "-c:a", "aac", "-b:a", "160k"] if has_a else []
    enc = ["-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest"]
    if not o.get("behind"):
        sh("ffmpeg", "-v", "error", "-y", "-i", pre, *ain, "-filter_complex", f"[0:v]ass='{af}':fontsdir='{fd}':shaping=complex{bar}[v]", "-map", "[v]", *amap, *enc, out)
    else:
        caps = os.path.join(td, "caps.mov")
        sh("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black@0.0:s={W}x{H}:r={fps}:d={dur:.2f},format=rgba",
           "-vf", f"ass='{af}':fontsdir='{fd}':alpha=1:shaping=complex", "-c:v", "qtrle", caps)
        mdir = os.path.join(td, "m"); os.makedirs(mdir); fdir = os.path.join(td, "f"); os.makedirs(fdir)
        mw = 384; mh = round(H * mw / W / 2) * 2
        sh("ffmpeg", "-v", "error", "-y", "-i", pre, "-vf", f"scale={mw}:{mh}", os.path.join(fdir, "%05d.png"))
        from rembg import new_session, remove
        from PIL import Image, ImageFilter
        sess = new_session("u2net_human_seg"); fl = sorted(os.listdir(fdir)); last = None
        for i, f in enumerate(fl):
            if i % 2 == 0 or last is None:
                last = remove(Image.open(os.path.join(fdir, f)).convert("RGB"), session=sess, only_mask=True).filter(ImageFilter.GaussianBlur(1.2))
            last.save(os.path.join(mdir, f))
        mask = os.path.join(td, "mask.mp4")
        sh("ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(mdir, "%05d.png"), "-vf", f"scale={W}:{H},format=gray", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", mask)
        fc = f"[0:v]split[b0][b1];[b0][1:v]overlay=format=auto[t];[2:v]format=gray,gblur=sigma=2[mk];[b1][mk]alphamerge[p];[t][p]overlay=format=auto{bar}[v]"
        ain2 = ["-t", f"{dur:.2f}", "-i", src] if has_a else []
        amap2 = ["-map", "3:a:0?", "-c:a", "aac", "-b:a", "160k"] if has_a else []
        sh("ffmpeg", "-v", "error", "-y", "-i", pre, "-i", caps, "-i", mask, *ain2, "-filter_complex", fc, "-map", "[v]", *amap2, *enc, out)
    t = min(1.2, max(0.0, dur / 3)); sh("ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", thumb)
    print(json.dumps({"dur": round(dur, 2), "lang": lang, "n": len(words), "words": words[:400]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
