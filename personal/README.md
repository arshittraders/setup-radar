# personal — client "personal channel" videos (C = AI voice + SDXL photos, E = animated infographic), same script
Voice: FREE Chatterbox clone (cb-tts.yml, ref_release=dfg06-Charon.mp3, variants 0.7:0.35:0.8) — Gemini TTS skipped (daily cap). Speed 1.07.
Music: lib/moodmusic.py sections.json (mood per line: tension/thoughtful/playful/proud/upbeat/warm; seed changes key+patterns → never same bed).
SFX: sfx/ CC0 library (whoosh on line change, ding on rule badge, pop/coin on keyword stickers). Render: node r.js C|E → python3 mix.py C|E.
First job: 17 Dec "3 money rules" (client PDF, rewritten in own words).
