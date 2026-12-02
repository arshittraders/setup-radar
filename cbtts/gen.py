"""Free voice clone TTS with Chatterbox Multilingual (Resemble AI, MIT licence — commercial OK).
python3 cbtts/gen.py ref.wav lines.json out.mp3 segs.json   (lines.json = ["line 1", "line 2", ...], Hindi Devanagari)
env VARIANTS="exag:cfg:temp,..." -> one mp3 per variant (out-v1.mp3 ...). Higher exag + lower cfg = more emotion/drama."""
import sys, json, subprocess, torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
ref, LJ, OUT, SEGS = sys.argv[1:5]
lines = json.load(open(LJ))
torch.manual_seed(7)
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
import os
VS = [tuple(float(x) for x in v.split(":")) for v in os.environ.get("VARIANTS", "0.6:0.4:0.8").split(",") if v.strip()]
gap = torch.zeros(1, int(m.sr * 0.45))
for k, (ex, cfg, tmp) in enumerate(VS):
    torch.manual_seed(7); parts = []; segs = []; t = 0.0
    for i, txt in enumerate(lines):
        w = m.generate(txt, language_id="hi", audio_prompt_path=ref, exaggeration=ex, cfg_weight=cfg, temperature=tmp)
        if w.dim() == 1: w = w.unsqueeze(0)
        d = w.shape[-1] / m.sr; segs.append([round(t, 2), round(t + d, 2)]); t += d + 0.45
        parts += [w, gap]; print(k, i, round(d, 2), 's', flush=True)
    o = OUT if len(VS) == 1 else OUT.replace(".mp3", f"-v{k+1}.mp3"); sj = SEGS if len(VS) == 1 else SEGS.replace(".json", f"-v{k+1}.json")
    ta.save("cb.wav", torch.cat(parts, dim=-1), m.sr)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "cb.wav", "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "160k", o], check=True)
    json.dump(segs, open(sj, "w")); print(o, ex, cfg, tmp, "segs", segs)
