# FREE image engine (default for all Studio images): SDXL-Turbo on CPU (GitHub Actions). ~75 s / image, model load ~60 s.
# usage: python imggen/sdxl.py jobs.json      jobs = [{prompt, out, aspect?('9:16'|'16:9'|'1:1'|'4:5'), w?, h?, steps?, seed?}] or one object
# Gemini (w_img) only for SPECIAL images: storyboard grids, edits of an existing image, same-character consistency, photo-real ads.
import json, sys, time, random, torch
from diffusers import AutoPipelineForText2Image
torch.set_num_threads(4)
SIZES = {"9:16": (576, 1024), "16:9": (1024, 576), "1:1": (768, 768), "4:5": (704, 880), "3:4": (672, 896), "4:3": (896, 672)}
jobs = json.load(open(sys.argv[1]))
if isinstance(jobs, dict): jobs = [jobs]
jobs = [j for j in jobs if j.get("prompt")]
if not jobs: sys.exit(0)
t0 = time.time()
pipe = AutoPipelineForText2Image.from_pretrained("stabilityai/sdxl-turbo", torch_dtype=torch.float32)
pipe.set_progress_bar_config(disable=True)
print("sdxl load", round(time.time() - t0), "s", flush=True)
NEG = " , high quality, sharp focus, no text, no letters, no watermark, no signature"
for j in jobs:
    t = time.time()
    w, h = SIZES.get(j.get("aspect", "9:16"), SIZES["9:16"])
    w, h = j.get("w", w), j.get("h", h)
    try:
        img = pipe(prompt=j["prompt"][:600] + NEG, num_inference_steps=j.get("steps", 4), guidance_scale=0.0, width=w, height=h,
                   generator=torch.Generator().manual_seed(j.get("seed", random.randint(1, 10**6)))).images[0]
        img.save(j["out"])
        print(j["out"], round(time.time() - t), "s", flush=True)
    except Exception as e:
        print("FAIL", j.get("out"), e, flush=True)
