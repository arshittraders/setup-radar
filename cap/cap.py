#!/usr/bin/env python3
"""Kiwtech Caption Studio renderer v2 (free: ffmpeg + libass + faster-whisper + rembg + own music).
usage: cap.py OUT THUMB OPTS_JSON MEDIA1 [MEDIA2 ...]      (media = video or image files, in order)
OPTS: style 1-24 · pos top|middle|bottom · behind · fx none|zoom|punch|pop|vintage|bw|bar · words 1-4 · size s|m|l · color #hex|''
      lang auto|hi|en|gu|mr|pa|ta|te|bn · script original|devanagari|roman · clean (voice enhance + noise remove) · cut (remove silences)
      music none|lofi|upbeat|emotional|corporate|suspense|devotional · mvol low|mid|high · hook (top title first 3 s) · img_sec
      edit: [{"s":..,"e":..,"t":"corrected line"}]  -> skip speech-to-text, use these lines (re-render after the user fixes text)
Prints one JSON line {dur, lang, n, lines} on success."""
import json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.environ.get("CAP_FONTS", os.path.join(HERE, "fonts"))
RNN = os.environ.get("CAP_RNN", os.path.join(HERE, "fonts", "sh.rnnn"))
DEV, GUJ = re.compile(r"[\u0900-\u097F]"), re.compile(r"[\u0A80-\u0AFF]")
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".bmp")

def sh(*a, **k):
    r = subprocess.run(list(a), capture_output=True, text=True, **k)
    if r.returncode: raise RuntimeError(" ".join(a[:3]) + " -> " + r.stderr[-700:])
    return r.stdout

def probe(p):
    j = json.loads(sh("ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", p))
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None); a = any(s["codec_type"] == "audio" for s in j["streams"])
    if not v: raise RuntimeError("no video stream")
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd: rot = abs(int(sd["rotation"]))
    rot = rot or abs(int((v.get("tags") or {}).get("rotate", 0) or 0))
    w, h = int(v["width"]), int(v["height"])
    if rot in (90, 270): w, h = h, w
    try: num, den = (v.get("avg_frame_rate") or "30/1").split("/"); fps = float(num) / float(den) if float(den) else 30
    except Exception: fps = 30
    return w, h, fps or 30, float(j["format"].get("duration") or v.get("duration") or 0), a

def C(rgb, a=0):
    rgb = rgb.lstrip("#"); return "&H%02X%s%s%s" % (a, rgb[4:6], rgb[2:4], rgb[0:2])

# name, latin font, indic(dev) font, size%, text, highlight, outline, bord, shadow, box, upper, mode
S = [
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
  ("Purple Box", "Poppins ExtraBold", "Mukta ExtraBold", 5.8, "#FFFFFF", "#FFE600", "#6D3BFF", 14, 0, "#6D3BFF", False, "hl"),
  ("Pink Pop", "Archivo Black", "Mukta ExtraBold", 7.0, "#FFFFFF", "#FF2E93", "#2A0016", 6, 3, None, True, "pop"),
  ("Big Center", "Anton", "Mukta ExtraBold", 9.0, "#FFFFFF", "#FFB000", "#000000", 7, 0, None, True, "bounce"),
  ("Handwritten", "Kalam", "Kalam", 7.2, "#FFFFFF", "#FFE600", "#1A1A1A", 4, 2, None, False, "hl"),
]
NSTY = len(S)

def tc(t):
    t = max(0, t); return "%d:%02d:%05.2f" % (int(t // 3600), int(t % 3600 // 60), t % 60)

def translit(word, script):
    if script not in ("roman", "devanagari"): return word
    try:
        from indic_transliteration import sanscript
        from indic_transliteration.sanscript import transliterate
    except Exception: return word
    if DEV.search(word): src = sanscript.DEVANAGARI
    elif GUJ.search(word): src = sanscript.GUJARATI
    else: return word
    if script == "devanagari": return word if src == sanscript.DEVANAGARI else transliterate(word, src, sanscript.DEVANAGARI)
    r = transliterate(word, src, sanscript.ITRANS)
    for a, b in (("~N", "n"), (".N", "n"), (".n", "n"), ("M", "n"), (".h", ""), ("^", ""), ("~", ""), (".a", ""), ("RRi", "ri"), ("R^i", "ri"),
                 ("Ch", "chh"), ("Sh", "sh"), ("A", "aa"), ("I", "ee"), ("U", "oo"), ("N", "n"), ("x", "ksh"), ("w", "v"), ("shh", "sh")): r = r.replace(a, b)
    r = r.lower()
    if len(r) >= 3 and r.endswith("a") and not r.endswith("aa") and r[-2] not in "aeiou": r = r[:-1]   # schwa: "aja" -> "aaj"? keep long ones
    r = r[:2] + r[2:].replace("aa", "a") if r.startswith("aa") else r.replace("aa", "a")
    r = re.sub(r"ee$", "i", r).replace("oo", "u") if len(r) > 2 else r
    return r

def chunks(words, n):
    out, cur = [], []
    for i, w in enumerate(words):
        gap = (w["s"] - words[i - 1]["e"]) if i else 0
        if cur and (len(cur) >= n or gap > 0.6): out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!।,]$", w["w"]) and n > 1: out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def build_ass(words, W, H, dur, o):
    name, lat, dev, size, col, hl, oc, bord, shd, box, up, mode = S[o["style"] - 1]
    if o.get("color"): hl = o["color"]
    text_all = " ".join(w["w"] for w in words); is_dev = bool(DEV.search(text_all)); is_guj = bool(GUJ.search(text_all))
    font = "Hind Vadodara" if is_guj else dev if is_dev else lat
    fs = round(min(W, H * 0.5625) * size / 100 * 2.3 * {"s": .8, "m": 1.0, "l": 1.22}.get(o.get("size", "m"), 1.0))
    al = {"top": 8, "middle": 5, "bottom": 2}[o["pos"]]; mv = round(H * (0.13 if o["pos"] == "top" else 0.2 if o["pos"] == "bottom" else 0))
    if o.get("behind"): al, mv, fs = 8, round(H * 0.16), round(fs * 1.5)
    bs, back = 1, C("#000000", 0x80)
    if box: bs = 3; bc, _, ba = box.partition("@"); back = C(bc, int(ba) if ba else 0); oc_ass = back
    else: oc_ass = C(oc)
    bold = -1 if font in ("Hind", "Kalam", "Hind Vadodara") else 0
    hook = (o.get("hook") or "").strip()[:60]; hook_fs = round(fs * 0.95)
    hfont = "Hind Vadodara" if GUJ.search(hook) else "Mukta ExtraBold" if DEV.search(hook) else "Anton"
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,{font},{fs},{C(col)},{C(hl)},{oc_ass},{back},{bold},0,0,0,100,100,0,0,{bs},{bord},{shd},{al},{round(W*0.07)},{round(W*0.07)},{mv},1
Style: K,{hfont},{hook_fs},&H00111111,&H00111111,&H0000E6FF,&H0000E6FF,0,0,0,0,100,100,0,0,3,{max(10, hook_fs // 5)},0,8,{round(W*0.06)},{round(W*0.06)},{round(H*0.07)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    def esc(t): return t.replace("{", "(").replace("}", ")").replace("\\", "/")
    def fmt(w):
        t = w["w"]; ind = is_dev or is_guj
        return t.upper() if up and not ind else (t.lower() if mode == "lower" and not ind else t)
    H_ = C(hl); n = 1 if mode == "one" else o["words"]
    cs = chunks(words, n) if words else []
    for ci, ch in enumerate(cs):
        end_ch = cs[ci + 1][0]["s"] if ci + 1 < len(cs) else min(dur, ch[-1]["e"] + 0.5)
        if ci + 1 >= len(cs): end_ch = max(end_ch, ch[-1]["e"] + 0.05)
        if mode in ("plain", "lower"): ev.append((0, ch[0]["s"], end_ch, "C", r"{\fad(60,40)}" + " ".join(esc(fmt(w)) for w in ch))); continue
        if mode == "kara":
            parts = [r"{\kf%d}" % max(1, round(((ch[i + 1]["s"] if i + 1 < len(ch) else w["e"]) - w["s"]) * 100)) + esc(fmt(w)) for i, w in enumerate(ch)]
            ev.append((0, ch[0]["s"], end_ch, "C", r"{\1c" + H_ + r"\2c" + C(col) + "}" + " ".join(parts))); continue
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
            ev.append((0, s, e, "C", (r"{\fad(50,0)}" if i == 0 and mode != "one" else "") + " ".join(seg)))
    if hook: ev.append((1, 0.0, min(3.2, dur), "K", r"{\fad(0,250)\fscx80\fscy80\t(0,160,\fscx100\fscy100)}" + esc(hook.upper() if hfont == "Anton" else hook)))
    return head + "\n".join(f"Dialogue: {l},{tc(a)},{tc(b)},{st},,0,0,0,,{t}" for l, a, b, st, t in ev) + "\n"

def transcribe(wav, lang):
    import numpy as np
    from faster_whisper import WhisperModel
    raw = wav + ".f32"; sh("ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-ar", "16000", "-f", "f32le", raw)
    a = np.fromfile(raw, dtype=np.float32)
    name = os.environ.get("CAP_MODEL", "large-v3-turbo")
    try: m = WhisperModel(name, device="cpu", compute_type="int8")
    except Exception as e: print("model fallback:", e, file=sys.stderr); m = WhisperModel("medium", device="cpu", compute_type="int8")
    kw = dict(vad_filter=True, word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    if lang and lang != "auto": kw["language"] = lang
    if lang == "hi": kw["initial_prompt"] = "नमस्ते दोस्तों, आज हम बात करेंगे।"
    if lang == "gu": kw["initial_prompt"] = "નમસ્તે મિત્રો, આજે આપણે વાત કરીશું."
    segs, info = m.transcribe(a, **kw)
    out = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if t: out.append({"w": t, "s": round(w.start, 2), "e": round(w.end, 2)})
    return out, info.language

def lines_of(words, n=7):   # sentences for the "fix text" editor
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or re.search(r"[.?!।]$", w["w"]): out.append(cur); cur = []
    if cur: out.append(cur)
    return [{"s": c[0]["s"], "e": c[-1]["e"], "t": " ".join(x["w"] for x in c)} for c in out]

def words_from_lines(lines):
    out = []
    for l in lines:
        ws = [w for w in str(l.get("t", "")).split() if w]; s = float(l["s"]); e = max(float(l["e"]), s + 0.2)
        if not ws: continue
        tot = sum(len(w) + 2 for w in ws); t = s
        for w in ws:
            d = (e - s) * (len(w) + 2) / tot; out.append({"w": w, "s": round(t, 2), "e": round(t + d * 0.92, 2)}); t += d
    return out

FX = {"none": "", "pop": "eq=contrast=1.10:saturation=1.35:brightness=0.02,unsharp=5:5:0.6",
      "vintage": "curves=preset=vintage,vignette=PI/5,noise=alls=7:allf=t", "bw": "hue=s=0,eq=contrast=1.15"}

def main():
    out, thumb, opts, media = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), sys.argv[4:]
    o = {"style": 2, "pos": "bottom", "behind": False, "fx": "none", "words": 3, "size": "m", "color": "", "lang": "auto", "script": "original",
         "clean": True, "cut": False, "music": "none", "mvol": "mid", "hook": "", "img_sec": 2.5, "edit": None}
    o.update({k: v for k, v in (opts or {}).items() if v is not None})
    o["style"] = min(NSTY, max(1, int(o["style"]))); o["words"] = min(4, max(1, int(o["words"])))
    if o["pos"] not in ("top", "middle", "bottom"): o["pos"] = "bottom"
    td = tempfile.mkdtemp(prefix="cap")
    vids = [p for p in media if not p.lower().endswith(IMG_EXT)]
    W, H, fps = 1080, 1920, 30
    if vids:
        w0, h0, f0, _, _ = probe(vids[0]); fps = min(30, max(24, round(f0)))
        if w0 > h0: W, H = 1920, round(1920 * h0 / w0 / 2) * 2
        elif abs(w0 / h0 - 0.5625) < 0.02: W, H = 1080, 1920
        else: W, H = 1080, round(1080 * h0 / w0 / 2) * 2
    # 1) normalise every clip to W x H (blurred fill for other shapes), images = Ken Burns clips, silent audio where missing
    parts = []; TOT = 0.0
    fit = f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=24:2[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},format=yuv420p,setsar=1"
    for i, p in enumerate(media):
        q = os.path.join(td, f"p{i}.mp4")
        if p.lower().endswith(IMG_EXT):
            d = max(1.5, min(6.0, float(o["img_sec"] or 2.5)))
            kb = f",scale=w='trunc({W}*(1+0.10*t/{d})/2)*2':h=-2:eval=frame,crop={W}:{H}"
            sh("ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{d}", "-i", p, "-f", "lavfi", "-t", f"{d}", "-i", "anullsrc=r=48000:cl=stereo",
               "-filter_complex", f"[0:v]{fit}{kb}[v]", "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-shortest", q)
            TOT += d
        else:
            _, _, _, d, ha = probe(p); d = min(d, 90.0 - TOT)
            if d < 0.5: continue
            ain = [] if ha else ["-f", "lavfi", "-t", f"{d:.2f}", "-i", "anullsrc=r=48000:cl=stereo"]
            sh("ffmpeg", "-v", "error", "-y", "-t", f"{d:.2f}", "-i", p, *ain, "-filter_complex", f"[0:v]{fit}[v]", "-map", "[v]", "-map", "0:a:0" if ha else "1:a",
               "-ar", "48000", "-ac", "2", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-shortest", q)
            TOT += d
        parts.append(q)
        if TOT >= 90: break
    if not parts: raise RuntimeError("no usable media")
    lst = os.path.join(td, "l.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    tl = os.path.join(td, "tl.mp4"); sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", tl)
    _, _, _, dur, _ = probe(tl)
    # 2) remove silences (jump cuts)
    if o["cut"] and vids:   # deterministic, so fixed-text re-renders keep the same timeline
        log = subprocess.run(["ffmpeg", "-i", tl, "-af", "silencedetect=noise=-32dB:d=0.45", "-f", "null", "-"], capture_output=True, text=True).stderr
        ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]; se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
        keep, t = [], 0.0
        for a, b in zip(ss, se + [dur] * (len(ss) - len(se))):
            a2, b2 = a + 0.12, b - 0.12
            if a2 > t + 0.05: keep.append((t, a2))
            t = max(t, b2)
        if t < dur - 0.05: keep.append((t, dur))
        keep = [k for k in keep if k[1] - k[0] > 0.15][:80]
        if keep and sum(b - a for a, b in keep) < dur - 0.4:
            sel = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in keep)
            t2 = os.path.join(td, "cut.mp4")
            sh("ffmpeg", "-v", "error", "-y", "-i", tl, "-vf", f"select='{sel}',setpts=N/FRAME_RATE/TB", "-af", f"aselect='{sel}',asetpts=N/SR/TB",
               "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", t2)
            tl = t2; _, _, _, dur, _ = probe(tl)
    # 3) video effect
    vf = []
    if o["fx"] == "zoom": vf += [f"scale=w='trunc({W}*(1+0.12*t/{dur:.2f})/2)*2':h=-2:eval=frame", f"crop={W}:{H}"]
    if o["fx"] == "punch": vf += [f"scale=w='if(lt(mod(t\\,4.4)\\,2.2)\\,{W}\\,trunc({W}*1.09/2)*2)':h=-2:eval=frame", f"crop={W}:{H}"]
    if FX.get(o["fx"]): vf.append(FX[o["fx"]])
    pre = os.path.join(td, "pre.mp4")
    sh("ffmpeg", "-v", "error", "-y", "-i", tl, "-vf", ",".join(vf) if vf else "null", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", pre)
    # 4) audio: voice enhance + noise removal, own music under the voice (auto-ducked)
    va = os.path.join(td, "voice.wav"); af = "highpass=f=75,lowpass=f=14000"
    if o["clean"]:
        af += (f",arnndn=m='{RNN}'" if os.path.exists(RNN) else "") + ",afftdn=nf=-28,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,equalizer=f=3000:t=q:w=1.2:g=2.5,loudnorm=I=-15:TP=-1.5:LRA=9"
    sh("ffmpeg", "-v", "error", "-y", "-i", tl, "-vn", "-af", af, "-ar", "48000", "-ac", "2", va)
    fa = va
    if o["music"] and o["music"] != "none":
        mw = os.path.join(td, "music.wav"); sh("python3", os.path.join(HERE, "music.py"), mw, f"{dur:.2f}", o["music"], str(int.from_bytes(os.urandom(2), "big")))
        mv = {"low": 0.10, "mid": 0.18, "high": 0.30}.get(o["mvol"], 0.18); fa = os.path.join(td, "mix.wav")
        sh("ffmpeg", "-v", "error", "-y", "-i", va, "-i", mw, "-filter_complex",
           f"[0:a]asplit[v1][v2];[1:a]volume={mv}[m];[m][v2]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[md];[v1][md]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
           "-map", "[a]", "-ar", "48000", fa)
    # 5) words: user-fixed lines, or speech-to-text
    lang = o["lang"]
    if o.get("edit"): words = words_from_lines(o["edit"]); lang = "edit"
    elif vids: words, lang = transcribe(va, o["lang"])
    else: words = []
    words = [dict(w, w=translit(w["w"], o["script"])) for w in words]
    assf = os.path.join(td, "c.ass"); open(assf, "w", encoding="utf-8").write(build_ass(words, W, H, dur, o))
    fd = FONTS.replace("\\", "/").replace(":", "\\:"); afp = assf.replace(":", "\\:")
    bar = f",drawbox=x=0:y=0:w='iw*t/{dur:.2f}':h={max(8, H // 160)}:color=0xFFD400@1:t=fill" if o["fx"] == "bar" else ""
    enc = ["-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest"]
    if not o.get("behind"):
        sh("ffmpeg", "-v", "error", "-y", "-i", pre, "-i", fa, "-filter_complex", f"[0:v]ass='{afp}':fontsdir='{fd}':shaping=complex{bar}[v]", "-map", "[v]", "-map", "1:a", *enc, out)
    else:
        caps = os.path.join(td, "caps.mov")
        sh("ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black@0.0:s={W}x{H}:r={fps}:d={dur:.2f},format=rgba",
           "-vf", f"ass='{afp}':fontsdir='{fd}':alpha=1:shaping=complex", "-c:v", "qtrle", caps)
        mdir, fdir = os.path.join(td, "m"), os.path.join(td, "f"); os.makedirs(mdir); os.makedirs(fdir)
        mw_ = 384; mh = round(H * mw_ / W / 2) * 2
        sh("ffmpeg", "-v", "error", "-y", "-i", pre, "-vf", f"scale={mw_}:{mh}", os.path.join(fdir, "%05d.png"))
        from rembg import new_session, remove
        from PIL import Image, ImageFilter
        sess = new_session("u2net_human_seg"); last = None
        for i, f in enumerate(sorted(os.listdir(fdir))):
            if i % 2 == 0 or last is None: last = remove(Image.open(os.path.join(fdir, f)).convert("RGB"), session=sess, only_mask=True).filter(ImageFilter.GaussianBlur(1.2))
            last.save(os.path.join(mdir, f))
        mask = os.path.join(td, "mask.mp4")
        sh("ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", os.path.join(mdir, "%05d.png"), "-vf", f"scale={W}:{H},format=gray", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", mask)
        fc = f"[0:v]split[b0][b1];[b0][1:v]overlay=format=auto[t];[2:v]format=gray,gblur=sigma=2[mk];[b1][mk]alphamerge[p];[t][p]overlay=format=auto{bar}[v]"
        sh("ffmpeg", "-v", "error", "-y", "-i", pre, "-i", caps, "-i", mask, "-i", fa, "-filter_complex", fc, "-map", "[v]", "-map", "3:a", *enc, out)
    t = min(1.2, max(0.0, dur / 3)); sh("ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=360:-2", "-q:v", "4", thumb)
    print(json.dumps({"dur": round(dur, 2), "lang": lang, "n": len(words), "lines": o["edit"] if o.get("edit") else lines_of(words)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
