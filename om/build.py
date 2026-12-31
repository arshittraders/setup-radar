"""OpenMontage-style test: real archival clips (NASA / Archive.org / Wikimedia via OpenMontage adapters)
+ Hindi edge-tts voice + Devanagari captions -> 1080x1920 reel. Usage: python om/build.py om/apollo OUTDIR"""
import asyncio, json, os, subprocess, sys, traceback
from pathlib import Path
sys.path.insert(0, os.environ.get("OM_DIR", "OpenMontage"))
from tools.video.stock_sources import get_source
from tools.video.stock_sources.base import SearchFilters
from PIL import Image, ImageDraw, ImageFont, features
import edge_tts

D, OUT = Path(sys.argv[1]), Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
P = json.loads((D / "plan.json").read_text()); W, H = 1080, 1920
FONT = os.environ.get("HFONT", "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf")
print("raqm:", features.check("raqm"))
log = {"scenes": []}

def sh(*a): subprocess.run(a, check=True, capture_output=True)
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]).decode().strip())

async def tts(t, p): await edge_tts.Communicate(t, P["voice"], rate=P.get("rate","+0%")).save(str(p))

def caption(text, p, title=None):
    im = Image.new("RGBA", (W, H), (0,0,0,0)); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, 84, layout_engine=ImageFont.Layout.RAQM)
    tw = d.textlength(text, font=f); x = (W-tw)/2; y = 1380
    d.rounded_rectangle((x-40, y-30, x+tw+40, y+120), 36, fill=(255,255,255,235))
    d.text((x, y), text, font=f, fill=(20,20,30))
    if title:
        ft = ImageFont.truetype(FONT, 58, layout_engine=ImageFont.Layout.RAQM); t2 = d.textlength(title, font=ft)
        d.rounded_rectangle(((W-t2)/2-30, 150, (W+t2)/2+30, 250), 30, fill=(255,196,0,240))
        d.text(((W-t2)/2, 158), title, font=ft, fill=(25,20,10))
    fb = ImageFont.truetype(FONT, 40, layout_engine=ImageFont.Layout.RAQM)
    d.text((W-330, H-110), "History Ek Min Mein", font=fb, fill=(255,255,255,200))
    im.save(p)

srcs = []
for n in ["nasa", "archive_org", "wikimedia"]:
    try: s = get_source(n); srcs.append(s); print(n, "available", s.is_available())
    except Exception as e: print("no source", n, e)
used = set(); parts = []
for i, sc in enumerate(P["scenes"]):
    a = OUT / f"v{i}.mp3"; asyncio.run(tts(sc["text"], a)); T = dur(a) + 0.25
    clip = None; info = {}
    for q in sc["q"]:
        for s in srcs:
            try: cands = s.search(q, SearchFilters(kind="video", per_page=10))
            except Exception as e: print("search err", s.name, q, e); continue
            for c in cands:
                if c.clip_id in used or (c.duration and c.duration < 3): continue
                fp = OUT / f"raw{i}{Path(c.download_url.split('?')[0]).suffix or '.mp4'}"
                try:
                    s.download(c, fp)
                    if fp.stat().st_size < 50_000 or dur(fp) < 2: continue
                    clip = fp; used.add(c.clip_id); info = {"src": s.name, "q": q, "url": c.source_url, "lic": c.license, "creator": c.creator}; break
                except Exception as e: print("dl err", c.download_url, e)
            if clip: break
        if clip: break
    print(i, info)
    cap = OUT / f"c{i}.png"; caption(sc["cap"], cap, P["title"] if i == 0 else None)
    seg = OUT / f"s{i}.mp4"
    if clip:
        D0 = dur(clip); ss = max(0.0, min(D0*0.25, D0 - T)) if D0 > T else 0
        vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30,"
              f"zoompan=z='min(zoom+0.0007,1.12)':d=1:s={W}x{H}:fps=30,eq=contrast=1.06:saturation=1.1[b];[b][1:v]overlay=0:0[v]")
        sh("ffmpeg","-y","-ss",f"{ss:.2f}","-stream_loop","-1","-i",str(clip),"-i",str(cap),"-i",str(a),"-filter_complex",vf,
           "-map","[v]","-map","2:a","-t",f"{T:.2f}","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","44100","-ac","2",str(seg))
    else:
        sh("ffmpeg","-y","-f","lavfi","-i",f"color=c=0x0b1b3a:s={W}x{H}:r=30","-i",str(cap),"-i",str(a),"-filter_complex","[0:v][1:v]overlay[v]",
           "-map","[v]","-map","2:a","-t",f"{T:.2f}","-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-c:a","aac","-ar","44100","-ac","2",str(seg))
    parts.append(seg); log["scenes"].append({**info, "text": sc["text"], "secs": round(T,2)})
(OUT/"list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
sh("ffmpeg","-y","-f","concat","-safe","0","-i",str(OUT/"list.txt"),"-c","copy",str(OUT/"joined.mp4"))
# soft ambient pad under the voice (generated, copyright-free)
TT = dur(OUT/"joined.mp4")
sh("ffmpeg","-y","-i",str(OUT/"joined.mp4"),"-f","lavfi","-i",f"sine=f=110:d={TT},volume=0.04","-f","lavfi","-i",f"sine=f=165:d={TT},volume=0.03",
   "-filter_complex","[1:a][2:a]amix=2,lowpass=800,afade=t=in:d=2,afade=t=out:st=%.1f:d=2[m];[0:a][m]amix=2:normalize=0,alimiter=limit=0.9[a]" % max(0, TT-2),
   "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(OUT/"final.mp4"))
log["secs"] = round(TT,1); (OUT/"log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1)); print(json.dumps(log, ensure_ascii=False))
