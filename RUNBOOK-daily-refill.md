# Daily Studio refill — keep EVERY channel 2 days ahead

Goal: no active channel may ever miss a slot. Each run: check coverage, refill any channel that has
fewer videos than its slots for the next 48 h, verify, report to Himanshu (Hinglish, short).

## 0. Setup in a fresh session
- Repos: `/home/claude/setup-radar` (arshittraders/setup-radar, renderers + builders) and
  `/home/claude/leadswala` (leadswalakiwtech/leadswala, Supabase edge fn + diag SQL). Clone if missing.
- Run SQL against Supabase: write `leadswala/supabase/diag-<name>.sql` whose last statement is
  `select ... as diag`, commit + push to leadswala main, then `bash setup-radar/tools/rd.sh supabase/diag-<name>.sql`
  (prints the result). NEVER put passwords/tokens in diag SQL (repo + Actions logs are public).
- Never print or ask for tokens. Commits end with the Co-Authored-By / Claude-Session lines.

## 1. Coverage check
`supabase/diag-cov.sql` (exists) → per channel: post_times, status counts of future jobs, last scheduled.
Autopilot channels (BHOOT HOTE HE, Golu Bunty Show, Physics Royale Arena) refill themselves — only
check they have ≥1 day; if not, look at studio_jobs errors.
Manual channels you must refill: History Ek Min Mein (09:30,18:00), Gupt Gyaan (13:00,19:30),
Tingu Ki Pathshala (13:00,19:30), Clipzeno Gaming (ramp to 6/day, ≤6/day incl. Dom clips).

## 2. Making videos (manual channels)
History / Gupt Gyan (`builders/ggw`): copy builders/ggw to a work dir, add 8 Hindi lines per new
episode to `heb/eps.json` (History, energetic, facts must be accurate) or `ggb/eps.json` (Gupt Gyan,
mysterious tone) and write the same new episodes alone into `<dir>/lines.json`; push; dispatch
`edge-tts.yml` (dir=heb|ggb, tag, voice hi-IN-MadhurNeural) → download zip from release studio-debug
into `<work>/v/`. Write `ep_<id>.js` (8 scene fns, see ep_he04..07.js / ep_gg05..08.js), make `<id>/`
with `s.html` = tpl_head_he.html(+History) or tpl_head.html(Gupt) + tpl_tail.html, `ep.js`, fonts.
Add id→output name in build.js OUT map. Test frames: `node build.js <id> 3,9,15,21,27,33,40`
(check no text overlaps the title card / badges / captions), then `node build.js <id>`.
Sound effects come from `sfx/` automatically (CC0 library).
Tingu (`builders/tgw` + `tgb/eps.json`): teacher vs naughty student desi comedy for teens+adults
(channel is NOT made for kids now — keep humour adult-relatable, clean).
Clipzeno: `kick-clipdl.yml` (Dom: popular Kick clips of dasgasd3m GTA 6 streams after 18 Nov) or
`kreek-clips.yml`; render with `clip/streamer_short.py`; credit badge + #dasgasdom3 for Dom;
schedule with `tools/clipzeno_sql.py rows.tsv out.sql dom|kreek`.

## 3. Upload + schedule
Copy mp4 (<45 MB, crf 22 maxrate 4500k) to `setup-radar/ship/`, push, dispatch leadswala
`media-upload.yml` with input urls=`videos/<name>.mp4=https://raw.githubusercontent.com/arshittraders/setup-radar/main/ship/<file>`.
Insert studio_jobs (kind 'own', status 'ready', post_at = next empty slot, video_path public URL
https://ceoehwleopykotddcxxk.supabase.co/storage/v1/object/public/studio/site/videos/<name>.mp4,
plan caption/yt_title like earlier rows of that channel). Re-run diag-cov to confirm.

## 4. Report
Send Himanshu a short Hinglish summary: which channels were refilled, till when each is covered,
anything that failed. If something could not be fixed, say so plainly.

## Clipzeno clip pool notes (updated 22 Nov)
- KreekCraft VOD 2932147800 scanned ranges (kreek-raw*.zip in release studio-debug): 1800-10500 (raw7, pre-release
  countdown), 10800-14000 (raw4), 17000-26000 (raw/raw5), 26200-31800 (raw8), 32000-42000 (raw6), 42200-46000 (raw9),
  46000-74000 (raw3). Used so far: almost all good ones. Unused but weak/risky: raw3 kc7 (pills talk), raw3 kc10/11/12
  (sleep / campaign %), giveaways (raw3 kc5, raw4 kc5, raw5 kc3, raw7 kc1/kc4), raw8 kc2/kc3 + raw9 kc2 (NSFW/crude).
- 2932147800 ends at ~74080 s (fully used). Newer VODs (list with `kreek-vods.yml` → release asset
  vods-kreekcraft.txt): 2933758895 DAY 2 (41835 s), 2934981732 DAY 3 (42198 s), 2936183180 final mission (35316 s),
  2937360376 best ending (12497 s; ending = spoilers, avoid).
- DAY 2 scanned (23 Nov): 2000-12000 (kreek-d2a) and 15000-26000 (kreek-d2b). Used: d2a kc2/kc3/kc4/kc5, d2b kc1/kc2.
  Unused/skip: d2a kc1/kc8 + d2b kc7/kc8 (crude/NSFW), d2a kc6/kc7, d2b kc3-kc6 (weak menus/sleep).
- DAY 2 scanned (24 Nov): 26000-34000 (kreek-d2c), 34000-41800 (kreek-d2d) → DAY 2 fully scanned. Used: d2c kc1/kc2/kc6/kc8,
  d2d kc2/kc7. Skip: d2c kc3/kc4/kc7 + d2d kc6 (crude/NSFW). Unused OK-ish: d2c kc5, d2d kc1 (tower climb, pairs with kc2), kc3/kc4/kc5, kc8 (outro).
  Next: DAY 3 (2934981732) from 2000. Don't run >3 streamer_short.py renders in parallel (OOM kill).
- streamer_short.py: caption pages are now half-open intervals (no 1-frame double captions).
- Dom clips: dom-crying + dom-details still held ("ruckus clip limit") — ask Himanshu before scheduling them.
- DAY 3 scanned (25 Nov): 2000-12000 (kreek-d3a), 12000-22000 (kreek-d3b). Used: d3a kc3/kc4/kc6/kc8, d3b kc4/kc6.
  Skip: d3a kc5/kc7 + d3b kc8 (crude/NSFW), d3b kc3/kc7 (giveaway). Unused OK-ish: d3a kc1/kc2, d3b kc1/kc2/kc5. Next: DAY 3 from 22000.
- DAY 3 scanned (26 Nov): 22000-32000 (kreek-d3c, quiet range, low loud scores) + 32000-42100 (kreek-d3d) → DAY 3 fully
  scanned. Used: d3c kc1 (brianscar) kc2 (brokegame) kc5 (steroids) kc6 (savings), d3d kc4 (ransom) kc6 (moneytruck).
  Skip: d3c kc3 + d3d kc2/kc7/kc8 (NSFW/crude/bikini pool), d3c kc4/kc7 (giveaway). Unused weak: d3c kc8 (car + menus),
  d3d kc1 (76% / chat), kc3 (coffee), kc5 (lawyer/passports cutscene, starts with "shit"). Still unused OK-ish: d3a kc1/kc2,
  d3b kc1/kc2/kc5. Next: final-mission VOD 2936183180 from ~2000 (watch for ending spoilers), or chat-mode rescan of DAY 3.
- Hook text: no emoji (Anton font shows tofu). edge-tts flaky (NoAudioReceived): ggb/tts.py now retries per line.
- 25 Nov: Gemini prepaid credits depleted (HTTP 402) → BHOOT / Golu Bunty / Tiklu autopilot stop making new videos
  (errors are only logged, ap_note stays old). Check with diag-gm1.sql + diag-gm2.sql (key stays server-side).
- 27 Nov: final-mission VOD 2936183180 scanned 2000-12000 (kreek-fm1). Used: fm1 kc3 (proteinbar), kc7 (87percent); also used d3a kc1 (squarebutton),
  d3b kc1 (goodending). Skip fm1: kc1/kc2 (crude/NSFW), kc4/kc5 (Captain America/Marvel talk), kc6 (slurs), kc8 (giveaway). Next: 2936183180 from 12000.
- 27 Nov: Supabase project hit egress quota → 402 on storage + edge functions (no posting, media-upload fails). Until fixed, schedule jobs with
  video_path = https://raw.githubusercontent.com/arshittraders/setup-radar/main/ship/<file> (studio pub() accepts full URLs) — skip media-upload.
  Check restriction: diag-rf22.sql (net._http_response 402 count, stuck ready jobs).
- 28 Nov: final-mission VOD 2936183180 scanned 12000-22000 (kreek-fm2) + 22000-32000 (kreek-fm3). Used: fm2 kc1 (alwaysbroke), kc2 (backdoor), kc3 (itsfine), kc6 (bestending); fm3 kc5 (libertycity, cut 5-27 s before swear), kc8 (moneyglitch).
  Skip: fm2 kc7/kc8 (story spoilers + swearing), fm3 kc1/kc3/kc6 (crude), fm3 kc4/kc7 (giveaway). Unused weak: fm2 kc4 (coffee/speedrun), kc5 (dogs), fm3 kc2 (workout). Next: 2936183180 from 32000 (spoiler risk high near end) or rescan older VODs in chat mode.
- 29 Nov: NEW GTA 6 VODs (kreek-vods): 2938831767 "STREAM ENDS WHEN I'M BANNED" (9425 s) + 2940796044 "GTA 6 JUPITER INCIDENT" (6011 s).
  Scanned kreek-jup (2940796044 600-6000) + kreek-ban (2938831767 900-9400; picker only found peaks 6500-9400 → 900-6500 still unscanned).
  These VODs have a DIFFERENT layout: facecam bottom-right → streamer_short.py FACE=420:273:860:350 (jup) / 420:273:850:360 (ban), GX=255-290.
  Used: jup kc2 (abducted; cut 28.3-31.2 + 17.95-20.8 of the clip — in-game subtitles "What the... f***"/"Oh sh*t"), jup kc1 (mysterysound, end 45.8 before "swear to god"),
  ban kc7 (mythnpc), ban kc2 (sniperhunt), d2d kc1 (towerjump), d2d kc5 (shoeheist, cut at 37.2 — game subtitle swear after). Skip: jup kc6/kc7 (crude), jup kc8 (giveaway),
  ban kc6 (music/copyright talk), ban kc8 (private dance), d3b kc5 (shower), d2c kc5/d2d kc3/kc4 (menus/dark). Unused weak: jup kc3/kc4 (sleep), ban kc1 (sniper shop), d3a kc2.
  TIP: game subtitles can swear even when whisper misses it → OCR the subtitle band: ffmpeg fps=2,crop=1080:110:0:1740,scale=2160:-1,format=gray,negate + tesseract --psm 6.
- 30 Nov (Claude-2): no new GTA 6 VODs (only Jupiter Incident/Roblox/Dandy). Scanned kreek-ban2 (2938831767 900-6500 → ban VOD fully scanned) + kreek-fm4 (2936183180 32000-35300).
  Used: fm4 kc1 (itworked 7.5-47), kc3 (lootrespawn 20-42), kc4 (longnight 24.5-47), kc5 (farmplan); ban2 kc7 (invincible 15-48; game subtitle "f***ing" at 11.5-14.5), kc8 (imdead 24.8-54; subtitle "Sh*t/damn" 21-24.5).
  Skip: ban2 kc1 (shower), kc3 (insulting "cousins" joke), kc4/kc5/kc6 (radio/music), fm4 kc6 + kc2 (narcotics menu / body on floor). Pool is nearly empty → next: chat-mode rescan of older VODs or ask Himanshu for new source.
- 1 Dec (Claude-2): new VODs: 2944924498 "GTA 6 JUPITER INCIDENT (PART 2)" (6801 s) — scanned 600-6700 (kreek-jup2). Layout: facecam BOTTOM-LEFT →
  FACE=462:300:10:380 GX=430. Game subtitles sit at y≈625-660 (crop 900:44:190:622 for checks). Used: jup2 kc1 (bunkercode 3.5-35.4, game "Damn it" at 36.5),
  kc3 (monitorcode), kc4 (jupitermoon), kc5 (darkpanel), kc6 (behinddoor); ban kc1 (sniperpick 21.3-53.2). Skip: jup2 kc2 (bed/clothes), kc7 (cutscene, swear + slur subtitle), kc8 (giveaway).
  2944542001 "JUPITER 2011 INCIDENT (MOVIE)" scanned 600-8600 (kreek-jmov) = ROBLOX games, not GTA 6 → unusable. 2945664633 (with wife) not scanned.
  GTA 6 pool is basically EMPTY again → next run: check kreek-vods for new GTA 6 VODs first, else tell Himanshu a new source is needed.
- 2 Dec (Claude-2): no new GTA 6 VODs (newest: 2946582020 Roblox Mouse, 2945664633 "Jupiter Incident with my wife" = ROBLOX → scanned kreek-wife 600-6500, unusable).
  Chat-mode rescan of DAY 2 (kreek-d2chat 2000-22000) gave chat=0 → same loudness peaks as d2a/d2b (duplicates; only new = 13456 cutscene, weak).
  Used: fm2 kc5 (nodogs 10-46.5). Skip fm2 kc4 (speedrun: underwear NPC frames). GTA 6 KreekCraft pool EMPTY → Himanshu must give a new source / OK Dom clips.

## Tingu signature tune + trend formats (6 Dec, Himanshu's choice: "sirf signature tune", Tingu first)
- `builders/tgw/theme.js` = Tingu's own tune (code-made bansuri + dholak, copyright-safe). build.js plays it as the
  background bed in EVERY episode (0-0.9 s clean intro, ducked under speech) + outro card "टिंगू की पाठशाला / FOLLOW"
  with the cadence. Don't swap it for other music — same tune every video = channel identity.
- Tingu studio_jobs: add `"audio_name": "Tingu Ki Pathshala Theme"` in plan → studio.ts sends it as IG Reels audio_name
  (falls back to no name if IG rejects). Other channels can get their own tune the same way later.
- Write new Tingu scripts in TREND formats (rotate, keep teacher vs Tingu + 11 lines): (1) "POV: exam se ek raat pehle"
  style POV; (2) "X ke 5 stages" numbered progression; (3) Topper vs Tingu (same question, two answers);
  (4) fill-in-the-blank ("Madam: agar tum principal hote toh..."); (5) "Wait — sach mein?" surprising-claim hook.
  Own jokes only — never copy punchlines from other creators' reels.
- FYI: Instagram Audio API (`/ig_audio` + `audio_configuration`) can attach licensed library music to Reels via API
  (Business/Creator + FB Page). NOT enabled — Himanshu chose own tune only; ask him before using it.
- STYLE REFERENCE (6 Dec): table `style_refs` (filled daily 03:15 IST by studio `style_scan`, list in `style_watch`; first: aaryankelvin → Tingu).
  Before writing Tingu scripts: `select username, likes, comments, posted_at, left(caption,100) from style_refs where posted_at > now()-interval '10 days' order by likes desc limit 10`
  → copy only FORMAT/TOPIC/HOOK (e.g. "That one friend in every group", "Average X in a day", "X ❌ Y ✅", festival situation,
  twist ending "wait for the end", "Tag your friend" CTA). Never his jokes, characters, names or catchphrases.

## Images / release limit (21 Dec)
- Release `studio-debug` hit GitHub's hard limit of 1000 assets → every upload to it failed (HTTP 422). Run imggen.yml with input `out=imggen/out`
  → JPGs are committed to the repo instead (no release needed). Sessions may not create/edit/delete releases; clean-up of old assets needs Himanshu's OK.
- Krishna: images → `kb/aN/p1..p7.png` (1080x1920), then `python3 kb/build.py N` (audio + timeline) AND `node kb/render.js N` (video, ~8 min) → copy kb/out/kbN.mp4 to ship/.
- SDXL draws Lord Jagannath wrongly → show temple/light instead. LOOK at every silhouette panel (it once drew a hanging-like figure in a tree → never use).
- edge-tts.yml: pass `out=heb/v` / `ggb/v` / `tgb/v` → mp3s are committed there (copy to builders/ggw/v, builders/tgw/v). cb-vc.yml with `out` set skips the release upload.

## AI credits out (22 Dec)
- Gemini prepaid (402) + OpenAI (no credits) both empty → Agam News w_news fails. Fallback: dispatch news-daily.yml with
  `sample=1 fetch_only=1` (commits news/manual/req.json with today's picked headlines), write the script yourself into
  news/manual/agam-MMDD.json as {"script": {date_hi, intro, items[{city, tag, headline, text, src, img}], outro}} (same rules as
  w_news: only facts in headline/snippet, neutral, no names in crime, town once), requeue the error job, dispatch with `script=<path>`.
- Krishna/DFG/History voices: use edge source (kb-free `edge`, cb-vc edge) — works without Gemini.
