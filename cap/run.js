// Kiwtech Caption Studio worker (public repo: no secrets, user videos never committed — downloaded from a
// short-lived signed URL, rendered, uploaded back to private storage). Auth = GitHub OIDC (aud studio-worker).
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const FN = 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
async function oidc() {
  const u = process.env.ACTIONS_ID_TOKEN_REQUEST_URL, t = process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN; if (!u || !t) throw new Error('no OIDC');
  return (await (await fetch(u + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + t } })).json()).value;
}
async function sup(body) {
  const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await oidc() }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: 'bad json ' + r.status })); if (j.error) throw new Error(j.error); return j;
}
async function put(u, file, ct) {
  for (let i = 1; i <= 3; i++) {
    const fd = new FormData(); fd.append('cacheControl', '3600'); fd.append('', new Blob([fs.readFileSync(file)], { type: ct }), path.basename(file));
    const r = await fetch(u, { method: 'PUT', headers: { 'x-upsert': 'true' }, body: fd }); if (r.ok) return; console.log('upload retry', r.status);
    await new Promise((x) => setTimeout(x, 3000 * i));
  }
  throw new Error('upload failed');
}
if (process.argv[2] === 'peek') { sup({ action: 'w_cap_peek' }).then((p) => { console.log('queued', p.queued); fs.appendFileSync(process.env.GITHUB_OUTPUT, 'q=' + (p.queued || 0) + '\n'); }); return; }
(async () => {
  for (let n = 0; n < 8; n++) {
    const { job } = await sup({ action: 'w_cap_claim' }); if (!job) break;
    const d = fs.mkdtempSync('/tmp/cj-'), out = path.join(d, 'out.mp4'), th = path.join(d, 'th.jpg');
    try {
      console.log('job', job.id, JSON.stringify({ ...job.opts, media: (job.opts.media || []).length, edit: !!job.opts.edit }));
      const files = [];
      for (const [i, m] of (job.media || [{ url: job.src, ext: 'mp4' }]).entries()) {
        const f = path.join(d, `m${i}.` + String(m.ext || 'mp4').toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 5));
        const r = await fetch(m.url); if (!r.ok) throw new Error('media download ' + r.status); fs.writeFileSync(f, Buffer.from(await r.arrayBuffer())); files.push(f);
      }
      const { media, ...opts } = job.opts;
      const res = JSON.parse(execFileSync('python3', ['cap/cap.py', out, th, JSON.stringify(opts), ...files], { encoding: 'utf8', maxBuffer: 64e6, timeout: 30 * 60e3 }).trim().split('\n').pop());
      await put(job.up.video.url, out, 'video/mp4'); await put(job.up.thumb.url, th, 'image/jpeg');
      await sup({ action: 'w_cap_done', id: job.id, out_path: job.up.video.path, thumb_path: job.up.thumb.path, dur: res.dur, words: res.lines });
      console.log('done', job.id, res.dur, res.lang, res.n);
    } catch (e) {
      const m = String(e.stderr || e.message || e).slice(-300); console.log('fail', job.id, m);
      await sup({ action: 'w_cap_fail', id: job.id, err: /no video|Invalid data|moov atom/.test(m) ? 'Video file kharab hai — dusri video daalo' : 'Render nahi hua — dobara try karo' }).catch(() => {});
    } finally { fs.rmSync(d, { recursive: true, force: true }); }
  }
})().catch((e) => { console.error(e); process.exit(1); });
