# mtf/ — films made with the make-the-film skill (.claude/skills/make-the-film)
- bandar-magar/: Panchatantra monkey & crocodile, 20 s 720x1280, numpy+PIL renderer (draw.py), timeline+sound (render.py).
  Voice: cbtts/bandar-magar.json → lines-tts.yml (tag bm-lines) → unzip tn-l*.mp3 into bandar-magar/vo/. Run: python3 render.py out.mp4
- tingu-viral/: Tingu Ki Pathshala 'Madam viral' 20 s (tg.py set+characters, tgrender.py timeline/sound). Voice: cbtts/tingu-mtf.json → lines-tts tag tg-mtf → unzip into tingu-viral/tgvo/.
- tiklu-dadi/: Tiklu Tashan 'Dadi ka gym' 20 s, new character Dadi. SFX from sfx/ library placed by PEAK on the action (place() in tkrender.py). Voice: cbtts/tiklu-dadi.json → lines-tts tag tk-dadi → tiklu-dadi/tkvo/.
