# OrthoZing reel renderer (free)
node oz/render.js oz/scenes_<x>.js <voice dir with tn-l1..N.mp3 from lines-tts> <atempo> out.mp4 [test times]
Voice: lines-tts.yml + cbtts/oz-<x>.json (Gemini, Devanagari). person() in base.html draws characters; card() shows product crops.
v2 (6 Dec, Claude-2): node oz/reel.js oz/spec-<id>.json out.mp4 [test secs] — page.html scenes (dadaji/boy, stairs, park, product spot/family/habit), audio.py numpy music ducked; voice files <prefix>NN.mp3 (edge-tts fallback via edge-tts.yml dir=oz when Gemini 402).
