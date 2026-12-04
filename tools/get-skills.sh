#!/bin/bash
# Pull the free animation skill libraries we use (NOT stored in this public repo — their docs are CC BY-NC, only for making our own films).
#   bash tools/get-skills.sh   → /home/claude/skills/{lemo-opuscar,pixelfx}
# lemo-opuscar (LemoLab): 100 film styles made in code (canvas/WebGL → MP4), films we make are ours incl. commercial, no credit needed.
# pixelfx (Patch, MIT): 240+ pixel-art effects (fire, explosions, magic, weather, UI) as code + sprite sheets.
set -e; D=${1:-/home/claude/skills}; mkdir -p "$D"
for r in lemomo-ai/lemo-opuscar patch-gg/pixelfx; do n=${r#*/}
  if [ -d "$D/$n/.git" ]; then git -C "$D/$n" pull -q; else git clone -q --depth 1 https://github.com/$r "$D/$n"; fi; echo "ok $n"; done
