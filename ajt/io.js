// node ajt/io.js claim → job json (kind mkt) | node ajt/io.js plan <job_id> <plan.json>  (replaces plan)
const fs = require('fs'); const FN = 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
async function oidc() { const u = process.env.ACTIONS_ID_TOKEN_REQUEST_URL, t = process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN; return (await (await fetch(u + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + t } })).json()).value; }
async function sup(b) { const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await oidc() }, body: JSON.stringify(b) }); const j = await r.json(); if (j.error) throw new Error(j.error); return j; }
(async () => { const [c, a, b] = process.argv.slice(2);
  if (c === 'claim') { const j = await sup({ action: 'w_claim', kind: 'mkt' }); console.log(JSON.stringify(j.job || null)); return; }
  if (c === 'plan') { await sup({ action: 'w_update', job_id: a, plan: JSON.parse(fs.readFileSync(b, 'utf8')) }); console.log('plan ok'); return; }
})().catch(e => { console.error(e); process.exit(1); });
