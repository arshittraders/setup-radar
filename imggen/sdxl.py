import json, sys, time, torch
from diffusers import AutoPipelineForText2Image
torch.set_num_threads(4)
jobs = json.load(open(sys.argv[1]))
t0 = time.time()
pipe = AutoPipelineForText2Image.from_pretrained("stabilityai/sdxl-turbo", torch_dtype=torch.float32)
pipe.set_progress_bar_config(disable=True)
print("load", round(time.time() - t0), "s", flush=True)
for j in jobs:
    t = time.time()
    img = pipe(prompt=j["prompt"], num_inference_steps=j.get("steps", 4), guidance_scale=0.0,
               width=j.get("w", 576), height=j.get("h", 1024),
               generator=torch.Generator().manual_seed(j.get("seed", 7))).images[0]
    img.save(j["out"])
    print(j["out"], round(time.time() - t), "s", flush=True)
