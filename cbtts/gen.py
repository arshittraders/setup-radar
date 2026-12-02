"""Free voice clone TTS with Chatterbox Multilingual (Resemble AI, MIT licence — commercial OK).
python3 cbtts/gen.py ref.wav lines.json out.mp3 segs.json   (lines.json = ["line 1", "line 2", ...], Hindi Devanagari)"""
import sys, json, subprocess, torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
ref, LJ, OUT, SEGS = sys.argv[1:5]
lines = json.load(open(LJ))
torch.manual_seed(7)
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
gap = torch.zeros(1, int(m.sr * 0.45)); parts = []; segs = []; t = 0.0
for i, txt in enumerate(lines):
    w = m.generate(txt, language_id="hi", audio_prompt_path=ref, exaggeration=0.6, cfg_weight=0.4, temperature=0.8)
    if w.dim() == 1: w = w.unsqueeze(0)
    d = w.shape[-1] / m.sr; segs.append([round(t, 2), round(t + d, 2)]); t += d + 0.45
    parts += [w, gap]; print(i, round(d, 2), 's', flush=True)
ta.save("cb.wav", torch.cat(parts, dim=-1), m.sr)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "cb.wav", "-af", "loudnorm=I=-16:TP=-1.5", "-b:a", "160k", OUT], check=True)
json.dump(segs, open(SEGS, "w")); print("segs", segs)
