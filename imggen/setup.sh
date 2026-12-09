#!/bin/bash
# install CPU torch + diffusers once per run (pip cache via actions/cache on ~/.cache)
python3 -c "import diffusers, torch" 2>/dev/null && exit 0
pip install -q torch --index-url https://download.pytorch.org/whl/cpu && pip install -q diffusers transformers accelerate safetensors
