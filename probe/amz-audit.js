// Kiwtech Amazon free audit worker (GitHub Actions, public repo — no secrets, no seller data in the repo).
// Claims queued rows from Studio (OIDC aud studio-worker), reads the public amazon.in product + search pages with
// Playwright, builds the 2-page Kiwtech PDF and uploads it (w_amz_done). wa-webhook then sends it on WhatsApp.
let chromium; try { ({ chromium } = require('playwright')); } catch { /* peek step runs before install */ }
const FN = process.env.STUDIO_FN || 'https://ceoehwleopykotddcxxk.supabase.co/functions/v1/studio';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function oidc() {
  const u = process.env.ACTIONS_ID_TOKEN_REQUEST_URL, t = process.env.ACTIONS_ID_TOKEN_REQUEST_TOKEN; if (!u || !t) throw new Error('no OIDC');
  const r = await fetch(u + '&audience=studio-worker', { headers: { Authorization: 'bearer ' + t } }); return (await r.json()).value;
}
async function sup(body) {
  const r = await fetch(FN, { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + await oidc() }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({ error: 'bad json ' + r.status })); if (j.error) throw new Error(j.error); return j;
}
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const num = (s) => { const m = String(s || '').replace(/,/g, '').match(/[\d.]+/); return m ? parseFloat(m[0]) : 0; };
const rs = (v) => '₹' + Math.round(v || 0).toLocaleString('en-IN');
const STOP = new Set('for and with the pack pcs piece pieces set of in on to a an by from your all new best combo free size ml gm g kg l ltr inch cm men women kids'.split(' '));

async function scrape(ctx, asin) {
  const p = await ctx.newPage(); const out = { asin };
  // 29 Dec: datacenter IPs get a 'Continue shopping' interstitial / 'Page Not Found' on the first hit → warm up, click through, try other URLs
  if (!ctx._warm) { await p.goto('https://www.amazon.in/', { waitUntil: 'domcontentloaded', timeout: 60000 }).catch(() => {}); await sleep(1500); await p.click('button, input[type=submit]').catch(() => {}); await sleep(1500); ctx._warm = 1; }
  for (const u of ['/dp/' + asin + '?th=1&psc=1', '/gp/product/' + asin + '?psc=1', '/dp/' + asin]) {
    await p.goto('https://www.amazon.in' + u, { waitUntil: 'domcontentloaded', timeout: 60000 }).catch(() => {}); await sleep(2500);
    const tx = await p.evaluate(() => document.title + ' ' + document.body.innerText.slice(0, 400)).catch(() => '');
    if (/Continue shopping/i.test(tx) && !/productTitle/.test(await p.content())) { await p.click('button, input[type=submit]').catch(() => {}); await sleep(3000); }
    if (await p.$('#productTitle')) break; console.log('retry url', asin, u, tx.slice(0, 80).replace(/\s+/g, ' ')); }
  out.dp = await p.evaluate(() => {
    const T = (s) => (document.querySelector(s)?.textContent || '').replace(/\s+/g, ' ').trim(); const H = document.documentElement.innerHTML;
    const det = {}; document.querySelectorAll('#productDetails_techSpec_section_1 tr, #productDetails_detailBullets_sections1 tr, #detailBullets_feature_div li, #productOverview_feature_div tr').forEach((r) => {
      const t = r.innerText.replace(/[\u200e\u200f]/g, '').replace(/\s+/g, ' ').trim(); const i = t.indexOf(':'); const k = i > 0 ? t.slice(0, i) : t.split(' ').slice(0, 2).join(' '); const v = i > 0 ? t.slice(i + 1) : t.split(' ').slice(2).join(' ');
      if (k && v) det[k.trim().slice(0, 40)] = v.trim().slice(0, 160); });
    return { captcha: /Type the characters|captcha/i.test(document.body.innerText.slice(0, 2000)), notFound: /Page Not Found|looking for something\?/i.test(document.title + document.body.innerText.slice(0, 500)),
      title: T('#productTitle'), brand: T('#bylineInfo'), price: T('.priceToPay .a-offscreen') || T('#corePrice_feature_div .a-offscreen') || T('.a-price .a-offscreen'), mrp: T('.basisPrice .a-offscreen') || T('.a-price.a-text-price .a-offscreen'),
      rating: T('#acrPopover .a-icon-alt') || T('#acrPopover'), reviews: T('#acrCustomerReviewText'), bought: T('#social-proofing-faceout-title-tk_bought'), availability: T('#availability'),
      seller: T('#sellerProfileTriggerId') || T('#merchantInfoFeature_feature_div .offer-display-feature-text'), delivered: T('#fulfillerInfoFeature_feature_div'),
      bullets: [...document.querySelectorAll('#feature-bullets li span.a-list-item, #featurebullets_feature_div li span.a-list-item')].map((x) => x.textContent.trim()).filter(Boolean),
      images: (H.match(/"hiRes":"https/g) || []).length, aplus: !!document.querySelector('#aplus .aplus-module, .aplus-v2, #aplus_feature_div img'),
      bsr: (document.body.innerText.match(/Best Sellers Rank[^\n]*\n?[^\n]*/i) || [''])[0].replace(/\s+/g, ' ').slice(0, 240), details: det };
  });
  await p.close(); return out;
}
function keywords(dp) {
  const brand = (dp.brand || '').toLowerCase().replace(/visit the|store|brand:/g, '').trim().split(/\s+/)[0] || '';
  const w = (dp.title || '').toLowerCase().replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter((x) => x.length > 2 && !STOP.has(x) && x !== brand && !/^\d/.test(x));
  const out = []; const add = (k) => { k = k.trim(); if (k.split(' ').length >= 2 && !out.includes(k)) out.push(k); };
  const cat = (dp.bsr.match(/#[\d,]+ in ([^(#]+?)(?:\s*\(|$|#)/g) || []).map((x) => x.replace(/#[\d,]+ in /, '').replace(/[(#].*$/, '').trim().toLowerCase()).filter((x) => x && !/see top|home & kitchen|health & personal care|beauty$/i.test(x));
  if (w.length >= 3) add(w.slice(0, 3).join(' ')); if (w.length >= 2) add(w.slice(0, 2).join(' '));
  for (const c of cat.slice(0, 2)) add(c.replace(/&/g, ' ').replace(/\s+/g, ' '));
  for (let i = 1; i + 1 < Math.min(w.length, 8) && out.length < 6; i++) add(w[i] + ' ' + w[i + 1]);
  if (w.length >= 4) add([w[0], w[3]].join(' '));
  return out.slice(0, 6);
}
async function ranks(ctx, asin, kws) {
  const p = await ctx.newPage(); const res = [];
  for (const k of kws) {
    const r0 = { kw: k, rank: null, ad: false, total: '', top: [] };
    try {
      for (let pg = 1; pg <= 2; pg++) {
        await p.goto(`https://www.amazon.in/s?k=${encodeURIComponent(k)}&page=${pg}`, { waitUntil: 'domcontentloaded', timeout: 60000 }); await sleep(1500 + Math.random() * 800);
        const r = await p.evaluate((pg) => { const L = []; let org = 0; const tm = document.body.innerText.match(/of over ([\d,]+) results|([\d,]+) results for/i) || [];
          document.querySelectorAll('div[data-component-type="s-search-result"][data-asin]').forEach((d) => { const a = d.getAttribute('data-asin'); if (!a) return; const sp = /Sponsored/i.test(d.innerText.slice(0, 300)); if (!sp) org++;
            L.push({ a, sp, pos: sp ? null : org + (pg - 1) * 48, t: (d.querySelector('h2')?.textContent || '').trim().slice(0, 60), price: (d.querySelector('.a-price .a-offscreen')?.textContent || '').replace(/[^\d.]/g, ''), bought: ((d.innerText.match(/([\d.,]+K?\+?) bought in past month/i) || [])[1] || '') }); });
          return { L, total: tm[1] || tm[2] || '' }; }, pg);
        if (pg === 1) { r0.total = r.total; r0.top = r.L.filter((x) => !x.sp && x.a !== asin).slice(0, 10); }
        const me = r.L.filter((x) => x.a === asin); if (me.some((x) => x.sp)) r0.ad = true; const o = me.find((x) => !x.sp); if (o && !r0.rank) r0.rank = o.pos;
        if (r0.rank) break;
      }
    } catch (e) { r0.err = e.message.slice(0, 60); }
    res.push(r0);
  }
  await p.close(); return res;
}
function analyse(S) {
  const dp = S.dp; const price = num(dp.price), mrp = num(dp.mrp), rating = num(dp.rating), reviews = num(dp.reviews), tl = (dp.title || '').length, nb = dp.bullets.length;
  const off = mrp > price && price ? Math.round((1 - price / mrp) * 100) : 0;
  const allP = S.search.flatMap((s) => s.top.map((x) => +x.price).filter(Boolean)).sort((a, b) => a - b); const med = allP.length ? allP[Math.floor(allP.length / 2)] : 0;
  const bsrAll = [...dp.bsr.matchAll(/#([\d,]+) in ([^(#\n]+)/g)].map((m) => ({ n: +m[1].replace(/,/g, ''), t: `#${m[1]} in ${m[2].trim()}` })).sort((a, b) => a.n - b.n); const bsr = bsrAll.length ? bsrAll[0].t : '';
  const brand = (dp.brand || '').replace(/^Visit the |^Brand: | Store$/g, '').trim();
  const qty = Object.entries(dp.details).find(([k]) => /net quantity/i.test(k)); const qBad = qty && /^1(\.0)?\s*(gram|count)?s?$/i.test(qty[1].trim()) && /gram/i.test(qty[1]);
  const R = []; const add = (name, found, st, why, prob, fix) => R.push({ name, found, st, why, prob, fix });
  if (!reviews) add('Customer reviews', 'No reviews yet', 'bad', 'New products without reviews convert much less, and ads cost more per order.', 'No reviews yet, so shoppers hesitate to buy.', 'First reviews through Amazon Vine (no fake reviews) and a listing that sets the right expectation.');
  else if (rating && rating < 3.8) add('Customer rating', `${rating} ★ from ${reviews} reviews`, 'bad', 'Shoppers skip products under 4 ★. It also makes every ad click more costly.', `Low rating (${rating} ★) — buyers are not happy with what they get.`, 'Read every negative review, fix what the listing promises, then get fresh reviews through Amazon Vine (no fake reviews).');
  else if (reviews < 20) add('Customer reviews', `${rating || '—'} ★ from ${reviews} reviews`, 'warn', 'Few reviews make shoppers and ads convert less.', `Only ${reviews} reviews.`, 'More genuine reviews through Amazon Vine and better post-purchase experience.');
  else add('Customer rating', `${rating} ★ from ${reviews} reviews`, 'good', 'Good rating builds trust.', '', 'Keep the rating strong.');
  if (off >= 70) add('MRP vs price', `${rs(price)} against MRP ${rs(mrp)} (-${off}%)`, 'bad', 'An unreal discount looks fake to buyers and can trigger Amazon\'s reference-price checks.', `Fake-looking MRP (${rs(mrp)} → ${rs(price)}, -${off}%) reduces trust.`, 'Set a realistic MRP so the deal looks genuine.');
  else if (mrp) add('MRP vs price', `${rs(price)} against MRP ${rs(mrp)}${off ? ` (-${off}%)` : ''}`, 'good', 'Believable discount.', '', 'Keep MRP and offers realistic.');
  const tProb = []; if (tl > 75) tProb.push(`${tl} characters (over the 75 rule)`); if (tl < 40) tProb.push(`only ${tl} characters`); if (brand && !(dp.title || '').toLowerCase().includes(brand.toLowerCase().split(' ')[0])) tProb.push('no brand name');
  const kwMiss = S.search.filter((s) => !s.rank).map((s) => s.kw).slice(0, 2);
  add('Title', `${tl} characters${tProb.length ? ', ' + tProb.join(', ') : ''}`, tProb.length ? 'warn' : 'good', tProb.length ? 'A weak title loses ranking under the new Amazon title rule.' : 'Title follows the rule.', tProb.length ? `Title needs work: ${tProb.join(', ')}.` : '', 'Brand + main keyword in the first words, within 75 characters; extra keywords in Item Highlight and backend.');
  add('Bullet points', `${nb} bullets`, nb === 5 ? 'good' : 'warn', nb < 5 ? 'Missing bullets = missing keywords and reasons to buy.' : nb > 5 ? 'Buyers read the first 5 bullets; benefits must come first.' : 'All 5 bullets used.', nb !== 5 ? `${nb} bullets — should be 5 clear, benefit-first bullets.` : '', '5 benefit-first bullets with 1–2 real keywords each.');
  add('Images', `${dp.images} images`, dp.images >= 7 ? 'good' : dp.images >= 5 ? 'warn' : 'bad', dp.images >= 7 ? 'Enough images.' : 'Listings with fewer than 7 images convert less.', dp.images < 7 ? `Only ${dp.images} images (7 is best).` : '', '7 images: white main image, infographics, size/pack and lifestyle images.');
  add('A+ content', dp.aplus ? 'Present' : 'Not present', dp.aplus ? 'good' : 'bad', dp.aplus ? 'A+ content helps conversion.' : 'A+ usually lifts conversion; top competitors use it.', dp.aplus ? '' : 'No A+ content — nothing explains the product visually.', 'A+ content with banner, how-to-use steps and comparison (brand registry needed).');
  if (qBad) add('Product data', `Net Quantity shows "${qty[1].trim()}"`, 'bad', 'Wrong data confuses buyers and can cause listing errors.', `Wrong product data (Net Quantity "${qty[1].trim()}").`, 'Correct quantity, weight, item type and attributes.');
  if (med && price) add('Price vs market', `${rs(price)} vs category median ${rs(med)}`, price > med * 1.3 ? 'warn' : 'info', price > med * 1.3 ? 'Much costlier than similar products.' : 'Price is competitive.', price > med * 1.3 ? `Price ${rs(price)} is well above the market (${rs(med)}).` : '', 'Price check against competitors and fast price updates.');
  const avail = String(dp.availability || '').split(/[{<]/)[0].replace(/\s+/g, ' ').trim().slice(0, 40); const oos = /unavailable|out of stock/i.test(avail); add('Stock & delivery', oos ? 'Out of stock' : (avail || 'In stock') + (/amazon/i.test(dp.delivered) ? ' · Delivered by Amazon' : ''), oos ? 'bad' : 'good', oos ? 'Out-of-stock products lose rank.' : 'Available to buy.', oos ? 'Product is out of stock.' : '', 'Stock watch and quick updates.');
  add('Best Sellers Rank', bsr || 'No rank', bsr ? 'good' : 'warn', bsr ? 'The product has recent sales.' : 'No rank = no recent sales.', bsr ? '' : 'No sales rank — the product is not getting sales.', 'Exact-match ads for 14 days to get the first sales and rank.');
  const ranked = S.search.filter((s) => s.rank && s.rank <= 10).length, weak = S.search.filter((s) => !s.rank).length;
  add('Keyword visibility', `Page 1 top-10 on ${ranked}/${S.search.length} checked keywords`, ranked >= S.search.length / 2 ? 'good' : ranked ? 'warn' : 'bad', 'Shoppers rarely go past page 1.', weak ? `Not visible on ${weak} buyer keyword(s)${kwMiss.length ? ` like "${kwMiss.join('", "')}"` : ''}.` : '', 'Real-keyword research, backend search terms and daily rank tracking for every product.');
  add('Ads', S.search.some((s) => s.ad) ? 'Sponsored ad seen on: ' + S.search.filter((s) => s.ad).map((s) => s.kw).slice(0, 2).join(', ') : 'No sponsored ad seen', 'info', 'Spend and results need Ads console access.', S.search.some((s) => s.ad) ? 'Ads are running without a visible keyword plan.' : 'No ads seen on the main keywords.', 'Exact ads where it already ranks well, competitor brands as negatives, weekly cleanup of keywords with clicks but no orders.');
  const W = { good: 1, warn: 0.5, bad: 0 }; const sc = R.filter((r) => r.st !== 'info'); const score = Math.round(sc.reduce((a, r) => a + W[r.st], 0) / Math.max(1, sc.length) * 100);
  const probs = R.filter((r) => r.prob && (r.st === 'bad' || r.st === 'warn' || r.name === 'Ads'));
  return { R, score, price, mrp, off, rating, reviews, bsr, brand, med, probs };
}
function html(S, A) {
  const dp = S.dp; const chip = (st) => `<span class="chip ${st}">${{ good: 'Good', warn: 'Needs work', bad: 'Problem', info: 'Info' }[st]}</span>`;
  const col = A.score >= 75 ? '#16a34a' : A.score >= 50 ? '#d97706' : '#dc2626'; const today = new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata' });
  const rk = (s) => s.rank ? `<span class="rk ${s.rank <= 10 ? 'g' : 'm'}">#${s.rank}</span>${s.rank > 48 ? ' (page 2)' : ''}${s.ad ? ' + ad' : ''}` : `<span class="rk r">Not in top 2 pages</span>${s.ad ? ' + ad' : ''}`;
  const comp = (s) => s.top.slice(0, 3).map((x) => `${esc(x.t.split(' ').slice(0, 3).join(' '))}${x.price ? ' ₹' + Math.round(+x.price) : ''}${x.bought ? ` (${esc(x.bought)}/month)` : ''}`).join(', ');
  const top = `<div class="top"><div class="brand"><div class="mark">K</div><div class="bn">Kiw<span>tech</span></div></div><div class="tag">Amazon Account Management<br>Listing Audit Report · ${today}</div></div>`;
  const foot = (n) => `<div class="foot"><span>Kiwtech · Amazon Account Management · kiwtech.in</span><span>Data: live amazon.in product and search pages, ${today} · Page ${n} of 2</span></div>`;
  const good = S.search.filter((s) => s.rank && s.rank <= 10);
  const callout = good.length ? `<b>Good news:</b> the product already ranks in the top 10 for ${good.length} buyer keyword(s) (${good.slice(0, 3).map((s) => '"' + esc(s.kw) + '" #' + s.rank).join(', ')}). The traffic is there. Fixing the problems below turns more of these visitors into orders.` : `<b>The opportunity:</b> shoppers are searching for this product every day, but this listing is not on page 1 yet. Fixing the problems below and a keyword plan bring it in front of buyers.`;
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Amazon Listing Audit — ${esc(S.asin)} — Kiwtech</title><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=Poppins:wght@600;700;800&display=swap" rel="stylesheet"><style>
@page{size:A4;margin:0}*{box-sizing:border-box;margin:0;padding:0}body{font-family:Inter,sans-serif;color:#0f172a;font-size:9.8px;line-height:1.45;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:210mm;height:297mm;padding:11mm 12mm 10mm;position:relative;overflow:hidden;page-break-after:always;background:#fff}.page:last-child{page-break-after:auto}h1,h2,h3{font-family:Poppins,sans-serif}
.brand{display:flex;align-items:center;gap:8px}.mark{width:30px;height:30px;border-radius:9px;background:linear-gradient(135deg,#ff9900,#ff5f6d 55%,#8b5cf6);color:#fff;font:800 16px Poppins;display:flex;align-items:center;justify-content:center}
.bn{font:800 17px Poppins}.bn span{color:#ff5f6d}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:5mm}.tag{font-size:9.5px;color:#64748b;text-align:right}
.hero{border-radius:18px;padding:13px 18px;background:linear-gradient(120deg,#ff9900,#ff5f6d 55%,#8b5cf6);color:#fff;display:flex;justify-content:space-between;align-items:center;gap:14px}.hero h1{font-size:16px;line-height:1.25;margin:3px 0 5px}.hero .s{opacity:.92;font-size:10px}
.score{background:#fff;color:${col};border-radius:16px;padding:10px 16px;text-align:center;min-width:110px}.score b{font:800 30px Poppins;display:block;line-height:1}.score span{font-size:9px;color:#64748b}
.sec{margin-top:4.2mm}.sec h2{font-size:13px;margin-bottom:5px;display:flex;align-items:center;gap:6px}.sec h2:before{content:"";width:4px;height:15px;border-radius:3px;background:linear-gradient(#ff9900,#8b5cf6)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}.kpi{border-radius:12px;padding:7px 10px;background:linear-gradient(135deg,#fff7ed,#fdf2f8);border:1px solid #fde4d6}.kpi .l{font-size:9px;color:#64748b}.kpi .v{font:800 14px Poppins;margin-top:1px}.kpi .n{font-size:8.5px;color:#94a3b8}.kpi.bad .v{color:#dc2626}.kpi.ok .v{color:#16a34a}
table{width:100%;border-collapse:collapse;table-layout:fixed}td{word-break:break-word;overflow-wrap:anywhere}th{font:600 9px Inter;color:#64748b;text-align:left;padding:4px 6px;border-bottom:1.5px solid #e2e8f0;text-transform:uppercase;letter-spacing:.3px}td{padding:4px 6px;border-bottom:1px solid #f1f5f9;vertical-align:top}
.chip{display:inline-block;border-radius:99px;padding:1.5px 8px;font:700 8.5px Inter;white-space:nowrap}.good{background:#dcfce7;color:#166534}.warn{background:#fef3c7;color:#92400e}.bad{background:#fee2e2;color:#991b1b}.info{background:#e0e7ff;color:#3730a3}
.two{display:grid;grid-template-columns:1fr 1fr;gap:8px}.col{border-radius:14px;padding:8px 11px}.col.p{background:#fff1f2;border:1px solid #fecdd3}.col.f{background:#ecfdf5;border:1px solid #bbf7d0}.col h3{font-size:12px;margin-bottom:5px}.item{margin-bottom:4px}.item b{display:block}.item div{color:#334155}
.callout{border-radius:14px;padding:8px 12px;background:#f8fafc;border:1px dashed #cbd5e1}.callout b{color:#7c3aed}.foot{position:absolute;left:12mm;right:12mm;bottom:7mm;display:flex;justify-content:space-between;font-size:8.5px;color:#94a3b8;border-top:1px solid #f1f5f9;padding-top:5px}
.rk{font:800 11px Poppins}.rk.g{color:#16a34a}.rk.m{color:#d97706}.rk.r{color:#dc2626}.plan{border-radius:16px;padding:10px 14px;background:linear-gradient(135deg,#fff7ed,#f5f3ff);border:1px solid #e9d5ff}.plan ul{list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:3px 14px}.plan li:before{content:"✓ ";color:#16a34a;font-weight:800}
.price{display:flex;gap:8px;margin-top:6px}.pbox{flex:1;border-radius:12px;background:#fff;border:1px solid #e2e8f0;padding:6px 10px}.pbox b{font:800 15px Poppins}.pbox.best{border:2px solid #8b5cf6}
.cta{margin-top:3.5mm;border-radius:14px;padding:9px 14px;background:linear-gradient(120deg,#ff9900,#ff5f6d 55%,#8b5cf6);color:#fff;display:flex;justify-content:space-between;align-items:center}.cta b{font:800 13px Poppins}
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}.step{border-radius:12px;border:1px solid #e2e8f0;padding:6px 8px}.step .d{font:800 10px Poppins;color:#8b5cf6}.step b{display:block;margin:2px 0}
.trust{display:grid;grid-template-columns:repeat(3,1fr);gap:7px}.tbox{border-radius:12px;background:#f8fafc;border:1px solid #e2e8f0;padding:6px 9px}.tbox b{display:block;font:800 12px Poppins;color:#7c3aed}
</style></head><body>
<div class="page">${top}
<div class="hero"><div><div class="s">Amazon.in Listing Audit</div><h1>${esc((dp.title || S.asin).slice(0, 110))}</h1><div class="s">ASIN ${esc(S.asin)}${A.brand ? ' · Brand: ' + esc(A.brand.slice(0, 40)) : ''}${dp.seller ? ' · Seller: ' + esc(dp.seller.slice(0, 40)) : ''}</div></div><div class="score"><b>${A.score}</b><span>Listing score / 100</span></div></div>
<div class="sec"><h2>Snapshot (live on amazon.in)</h2><div class="kpis">
<div class="kpi"><div class="l">Selling price</div><div class="v">${A.price ? rs(A.price) : '—'}</div><div class="n">${A.mrp ? 'MRP ' + rs(A.mrp) + (A.off ? ` (-${A.off}%)` : '') : '&nbsp;'}</div></div>
<div class="kpi ${A.reviews && A.rating < 3.8 ? 'bad' : A.rating >= 4 ? 'ok' : ''}"><div class="l">Customer rating</div><div class="v">${A.rating ? A.rating + ' ★' : 'No rating'}</div><div class="n">${A.reviews ? A.reviews + ' reviews' : 'no reviews yet'}</div></div>
<div class="kpi ${dp.bought ? 'ok' : ''}"><div class="l">Bought in past month</div><div class="v">${esc((dp.bought.match(/[\d.,]+K?\+?/) || ['—'])[0])}</div><div class="n">${dp.bought ? 'product is selling' : 'not shown'}</div></div>
<div class="kpi ${A.bsr ? 'ok' : ''}"><div class="l">Best Sellers Rank</div><div class="v">${esc((A.bsr.match(/#[\d,]+/) || ['—'])[0])}</div><div class="n">${esc(A.bsr.replace(/#[\d,]+ in /, '').slice(0, 34) || 'no rank')}</div></div></div></div>
<div class="sec"><h2>Listing check</h2><table><tr><th style="width:22%">Parameter</th><th style="width:38%">What we found</th><th style="width:12%">Status</th><th>Why it matters</th></tr>
${A.R.map((r) => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.found)}</td><td>${chip(r.st)}</td><td>${esc(r.why)}</td></tr>`).join('')}</table></div>
<div class="sec"><h2>Where the product ranks today (organic, pages 1–2)</h2><table><tr><th style="width:26%">Keyword shoppers type</th><th style="width:13%">Total results</th><th style="width:17%">Your rank</th><th>Top competitors on page 1</th></tr>
${S.search.map((s) => `<tr><td><b>${esc(s.kw)}</b></td><td>${esc(s.total || '—')}</td><td>${s.err ? '—' : rk(s)}</td><td>${comp(s) || '—'}</td></tr>`).join('')}</table></div>
${foot(1)}</div>
<div class="page"><div class="top"><div class="brand"><div class="mark">K</div><div class="bn">Kiw<span>tech</span></div></div><div class="tag">ASIN ${esc(S.asin)} · Action plan</div></div>
<div class="callout">${callout}</div>
<div class="sec"><h2>Problems found vs what Kiwtech will do</h2><div class="two">
<div class="col p"><h3>❌ Problems found</h3>${A.probs.map((r, i) => `<div class="item"><b>${i + 1}. ${esc(r.name)}</b><div>${esc(r.prob)}</div></div>`).join('') || '<div class="item">No major problems found.</div>'}</div>
<div class="col f"><h3>✅ What Kiwtech will do</h3>${A.probs.map((r, i) => `<div class="item"><b>${i + 1}. ${esc(r.name)}</b><div>${esc(r.fix)}</div></div>`).join('') || '<div class="item">Grow with ads and keyword ranking.</div>'}</div></div></div>
<div class="sec"><h2>First 15 days with Kiwtech</h2><div class="steps">
<div class="step"><div class="d">DAY 1–2</div><b>Full account health check</b>Every listing, keyword and ad checked; 7-day action plan shared in your WhatsApp group.</div>
<div class="step"><div class="d">DAY 3–6</div><b>Listing fixes</b>New titles, bullets, backend keywords, correct data, realistic MRP.</div>
<div class="step"><div class="d">DAY 7–10</div><b>A+ &amp; ads</b>A+ content live, exact-match ads on winning keywords, negatives added.</div>
<div class="step"><div class="d">DAY 11–15</div><b>Track &amp; improve</b>Daily rank and orders report; cut waste, push what works.</div></div></div>
<div class="sec"><h2>What your Kiwtech Account Manager does every month</h2><div class="plan"><ul>
<li>Up to 100 new or optimised listings</li><li>20–30 A+ content listings</li><li>Real-keyword research for every product</li><li>Daily keyword rank tracking</li><li>Sponsored ads setup &amp; weekly management</li><li>Ad money only on keywords that bring orders</li><li>7 images per listing (infographics, lifestyle)</li><li>Daily report: views, visits, orders, sales</li><li>Price &amp; stock updates</li><li>Brand-style store and brand building</li><li>Keep current orders, add orders on new listings</li><li>Account safe — User Permissions, no password</li></ul>
<div class="price"><div class="pbox"><div style="color:#64748b">1 Month</div><b>₹4,999</b><div style="color:#64748b;font-size:9.5px">GST included</div></div><div class="pbox best"><div style="color:#7c3aed;font-weight:700">3 Months · Most chosen</div><b>₹12,999</b><div style="color:#64748b;font-size:9.5px">GST included · save ₹2,000</div></div></div></div></div>
<div class="sec"><h2>Why sellers trust Kiwtech</h2><div class="trust"><div class="tbox"><b>150+ sellers</b>Amazon, Flipkart and Meesho sellers already work with our team.</div><div class="tbox"><b>Your data stays private</b>We never share or copy one seller's listings, keywords or data for another seller.</div><div class="tbox"><b>Account safe</b>Work only through Amazon User Permissions. We never ask for your password.</div></div></div>
<div class="cta"><div><b>Start today: we begin work the same day</b><div style="font-size:10px;opacity:.95;margin-top:2px">Reply on WhatsApp → get the payment link → your Kiwtech group is created and work starts.</div></div><div style="font:800 13px Poppins">Kiwtech</div></div>
${foot(2)}</div></body></html>`;
}
const peek = async () => (await sup({ action: 'w_amz_peek' })).queued || 0;
if (require.main !== module) module.exports = { analyse, html, keywords, peek }; else (async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ locale: 'en-IN', userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36', viewport: { width: 1366, height: 900 } });
  for (let n = 0; n < 15; n++) {
    const { job } = await sup({ action: 'w_amz_claim' }); if (!job) break;
    console.log('audit', job.id, job.asin);
    try {
      let S = await scrape(ctx, job.asin); if (S.dp.captcha) { await sleep(8000); S = await scrape(ctx, job.asin); }
      if (S.dp.captcha || S.dp.notFound || !S.dp.title) throw new Error(S.dp.captcha ? 'captcha' : 'product page not found');
      S.search = await ranks(ctx, job.asin, keywords(S.dp)); const A = analyse(S);
      const pg = await ctx.newPage(); await pg.setContent(html(S, A), { waitUntil: 'networkidle', timeout: 30000 }).catch(() => {}); await sleep(600);
      const pdf = await pg.pdf({ format: 'A4', printBackground: true, preferCSSPageSize: true }); await pg.close();
      await sup({ action: 'w_amz_done', id: job.id, pdf_b64: Buffer.from(pdf).toString('base64'),
        data: { title: S.dp.title, score: A.score, price: A.price, rating: A.rating, reviews: A.reviews, problems: A.probs.map((r) => r.prob), fixes: A.probs.map((r) => r.fix), ranks: S.search.map((s) => ({ kw: s.kw, rank: s.rank, ad: s.ad })) } });
      console.log('done', job.asin, 'score', A.score, 'problems', A.probs.length);
    } catch (e) { console.log('fail', job.asin, e.message); await sup({ action: 'w_amz_fail', id: job.id, err: e.message }).catch(() => {}); }
  }
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
