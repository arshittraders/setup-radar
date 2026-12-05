# mtf/ — films made with the make-the-film skill (.claude/skills/make-the-film)
- bandar-magar/: Panchatantra monkey & crocodile, 20 s 720x1280, numpy+PIL renderer (draw.py), timeline+sound (render.py).
  Voice: cbtts/bandar-magar.json → lines-tts.yml (tag bm-lines) → unzip tn-l*.mp3 into bandar-magar/vo/. Run: python3 render.py out.mp4
- tingu-viral/: Tingu Ki Pathshala 'Madam viral' 20 s (tg.py set+characters, tgrender.py timeline/sound). Voice: cbtts/tingu-mtf.json → lines-tts tag tg-mtf → unzip into tingu-viral/tgvo/.
- tiklu-dadi/: Tiklu Tashan 'Dadi ka gym' 20 s, new character Dadi. SFX from sfx/ library placed by PEAK on the action (place() in tkrender.py). Voice: cbtts/tiklu-dadi.json → lines-tts tag tk-dadi → tiklu-dadi/tkvo/.
- tiklu-dadi/ v2 (tk2render.py + bg2.py): same script/VO/SFX in a painted village room (bulb light, beams, brass shelf, floral sofa, carpet), one wide stage, Papa (newspaper) + little sister react. Run tkrender.py first (makes tkmix.wav), then tk2render.py.
- styles-reel/: 81 s showreel of 15 styles (picks.txt = file|start|Hindi name|English name), 96 bpm beat cuts, code music, a different whoosh per cut. Sources: site-samples/, ship/, studio-debug release, mtf films → put in styles-reel/src/.
- bandar-magar/styles.py + sreel.py: same story re-rendered in 15 art styles (flat, paper layers, clay, miniature, 3D shading, watercolor, pencil, ink, crayon, chalk, comic, pixel, neon, shadow puppet, old film) — styles.py captures each frame's layers (bg + characters) and restyles them; sreel.py = 81 s reel with name captions.
