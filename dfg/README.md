# Digital For Grow — daily reel recipe (free, code-made)

Channel **Digital For Grow** (studio_channels `dda34519…`, YT + FB + IG @digitalforgrow2025). 40–50 s vertical reels about
**free** Claude skills from GitHub and free Claude features. Goal: followers. Never mention paid plans/tools.

## Formats (rotate)
- **listicle** — "5 free Claude skills" (repo cards 01–05 + recap + end card) → `reels/dfg-01.json`
- **deep-dive** — one skill: what it does, 2–3 use cases, auto checks, how to add → `reels/dfg-02.json`
- **feature** — a free Claude feature/trick explained in steps (settings mock, upload, bonus) → `reels/dfg-03.json`

## Recipe
1. **Pick skills** not in `skills.json` (keyword must be new too). Verify each repo: `gh api -X GET search/repositories -f q='repo:OWNER/NAME'`
   (stars, license, description) + clone it and read README / SKILL.md. Describe only what the README says. Prefer MIT / Apache-2.0.
2. **Voice script** (Devanagari Hindi, English names in Devanagari, ~8–9 lines, CTA line last:
   "फॉलो करो, और कमेंट में <KEYWORD> लिखो — ये स्किल मैं आपको डी एम में भेज दूँगा!") → `cbtts/dfg-XX.json` (array of strings).
3. **Free clone voice**: dispatch `cb-vc.yml` with `lines=cbtts/dfg-XX.json voices=Charon tag=dfgXX out=dfg/assets` and ONE natural
   energetic style prompt (see below). It acts the lines with Gemini (Charon) → Chatterbox VC into Himanshu's Locker reference →
   commits `dfg/assets/<tag>-Charon.mp3` + `<tag>-Charon-segs.json` (one mp3, segs = [start,end] per line). Then `git pull`.
   Style used: *"Speak in natural, energetic Hindi like a friendly young Indian tech creator on Instagram Reels — upbeat and excited to share
   free tools, quick lively pace, a warm smile in the voice, punch on the key words, curious hook at the start. Not robotic, not a news reader. Say exactly:"*
4. **Spec** `reels/dfg-XX.json`: `voice`, `segs`, `keyword`, `seed` (changes music key/progression/melody), `accent`/`accent2` (new colours each day),
   `scenes[]` = one per voice line: `{line, type, cap, ...}`. `cap` = Roman Hinglish caption of that line, `*word*` = accent colour.
   Scene types: `hook` (tag, big[], sizes[], box, prompt?, badges?), `repo` (rank?, repo, stars, license, desc, tags, cmd, term, pr),
   `chat` (user, skill, steps, film?), `usecase` (num, icon rocket|title|reel|folder, title, sub), `checks` (items), `settings`
   (step, path, rows [[label,on]], active, menu?, note?), `upload` (step, file, skill), `recap` (items, foot), `end` (dm).
5. **Check stills** first: `python3 dfg/render.py dfg/reels/dfg-XX.json /tmp/x.mp4 --still 1,6,12,20,30,40` → look at the PNGs
   (overlaps, safe zones: content sits in y 222–1480, nothing in the bottom 420 px / right icon column).
6. **Render**: `python3 dfg/render.py dfg/reels/dfg-XX.json ship/dfg-XX-<slug>.mp4` (PIL + numpy + ffmpeg; fonts in `dfg/fonts`;
   voice atempo 1.12; 120 bpm own music, ducked under voice; crf 22, maxrate 4500k → ~10–20 MB).
7. Commit the mp4 to `ship/`, add a row to `skills.json`, insert the `studio_jobs` row (kind own, status ready,
   video_path raw.githubusercontent…/ship/<file>, plan {dur, kind, title, format:'reel', caption, hashtags, yt_title ≤90 + #shorts, keyword, skill_repo}).

Captions are word-timed by syllable weight inside each line (no forced alignment) — close enough at reel speed.
