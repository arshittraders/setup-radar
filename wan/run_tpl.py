# Kaggle GPU kernel: Wan2.2 TI2V-5B (diffusers) text→video. Params are filled in by wan.yml (JSON below).
import json, os, subprocess, sys, time
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
P = json.loads(r'''__PARAMS__''')
t0 = time.time()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-U', 'diffusers>=0.35', 'transformers', 'accelerate', 'ftfy', 'imageio', 'imageio-ffmpeg', 'sentencepiece'], check=True)
import torch
from diffusers import WanPipeline, AutoencoderKLWan
from diffusers.utils import export_to_video
print('gpu', torch.cuda.get_device_name(0), torch.cuda.device_count(), 'install', int(time.time() - t0), 's', flush=True)
mid = 'Wan-AI/Wan2.2-TI2V-5B-Diffusers'
dt = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
vae = AutoencoderKLWan.from_pretrained(mid, subfolder='vae', torch_dtype=torch.float32, cache_dir='/tmp/hf')
pipe = WanPipeline.from_pretrained(mid, vae=vae, torch_dtype=dt, cache_dir='/tmp/hf')
pipe.enable_model_cpu_offload()
# T4 (16 GB, no flash-attn): avoid the O(n^2) math attention — force memory-efficient SDPA
try: torch.backends.cuda.enable_math_sdp(False); torch.backends.cuda.enable_flash_sdp(False); torch.backends.cuda.enable_mem_efficient_sdp(True)
except Exception as e: print('sdp', e)
try: pipe.transformer.set_attention_backend('_native_efficient')
except Exception as e: print('backend', e)
try: pipe.vae.enable_tiling()
except Exception: pass
print('loaded', int(time.time() - t0), 's dtype', dt, flush=True)
neg = P.get('neg') or 'blurry, low quality, distorted, deformed, extra limbs, watermark, text, logo, static, worst quality, jpeg artifacts'
os.makedirs('/kaggle/working', exist_ok=True)
for i, pr in enumerate(P['prompts']):
    t1 = time.time()
    g = torch.Generator('cpu').manual_seed(int(P.get('seed', 42)) + i)
    fr = pipe(prompt=pr, negative_prompt=neg, height=P.get('h', 832), width=P.get('w', 480), num_frames=P.get('frames', 73),
              guidance_scale=P.get('cfg', 5.0), num_inference_steps=P.get('steps', 30), generator=g).frames[0]
    export_to_video(fr, f'/kaggle/working/wan_{i}.mp4', fps=24)
    print('clip', i, int(time.time() - t1), 's', flush=True)
print('total', int(time.time() - t0), 's', flush=True)
