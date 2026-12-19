# Tiklu free storyboards (when Gemini credits are out, boards go to status draft with "402")
1. Write 8 short panel prompts per board (imggen/tk-*.json pattern: 896x512, < 60 words, same look words each time) → run imggen.yml (4 files in parallel, ~35 min).
2. Compose a 2x4 grid with 24 px black borders → ship/tiklu-boards/<date>-<id>.png; check with studio/crop.py (8 panels) and LOOK at every panel (extra people, caricatures, anything unsafe → replace).
3. SQL: update studio_boards set image_path='<raw github url>', check_res='{"ok":true,"issues":[]}', tries=0, status='auto', post_at=<slot>. gmAuto turns one board into a job per cron run.
