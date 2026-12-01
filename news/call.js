// node news/call.js <action> <body.json> → prints the Studio function's JSON reply (GitHub OIDC auth, same as the worker)
const fs = require('fs'), FN = process.env.STUDIO_FN || 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
(async () => {
  const u = process.env.ACTIONS_ID_TOKEN_REQUEST_URL, t = process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN;
  const tok = (await (await fetch(u + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + t } })).json()).value;
  const body = { action: process.argv[2], ...JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) };
  const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + tok }, body: JSON.stringify(body) });
  const j = await r.json(); if (j.error) { console.error(j.error); process.exit(1); } process.stdout.write(JSON.stringify(j));
})();
