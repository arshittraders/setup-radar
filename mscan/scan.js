// Meesho affiliate scan: popular searches + top products with commission %
const fs = require('fs');
const H = { 'content-type': 'application/json', accept: 'application/json', 'user-agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36', origin: 'https://www.meesho.com', referer: 'https://www.meesho.com/' };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function search(q, cursor, page) {
  const r = await fetch('https://www.meesho.com/api/v1/products/search', { method: 'POST', headers: H, body: JSON.stringify({ query: q, type: 'text_search', page, offset: (page - 1) * 20, limit: 20, cursor, isDevicePhone: true }) });
  if (!r.ok) throw new Error('search ' + r.status + ' ' + (await r.text()).slice(0, 120)); return r.json();
}
(async () => {
  const out = { at: new Date().toISOString(), terms: [], products: [], errors: [] };
  let terms = [];
  try { const r = await fetch('https://www.meesho.com/api/v1/search/popular', { headers: H }); out.popular_status = r.status; const j = await r.json(); terms = (j.popular_searches || []).map((x) => x.term); } catch (e) { out.errors.push('popular ' + e.message); }
  const extra = (process.env.TERMS || '').split(',').map((s) => s.trim()).filter(Boolean);
  terms = [...new Set([...terms, ...extra])].slice(0, 40); out.terms = terms;
  for (const q of terms) {
    let cursor = null;
    for (let p = 1; p <= 2; p++) {
      try { const j = await search(q, cursor, p); cursor = j.cursor;
        for (const c of j.catalogs || []) { const rv = c.catalog_reviews_summary || {}; const m = String(c.affiliate_commission_text || '').match(/([\d.]+)\s*%/);
          out.products.push({ q, id: c.id, pid: c.product_id, title: c.hero_product_name || c.name, cat: c.sub_sub_category_name, price: c.min_product_price, comm_pct: m ? +m[1] : null, comm_text: c.affiliate_commission_text || '', lc: c.lc_commission_text || '', ratings: rv.rating_count || 0, rating: rv.average_rating || 0, img: c.image, url: c.slug ? `https://www.meesho.com/${c.slug}/p/${c.product_id}` : '' }); }
        if (!cursor) break; } catch (e) { out.errors.push(q + ' p' + p + ' ' + e.message); break; }
      await sleep(400);
    }
  }
  fs.mkdirSync('mscan/out', { recursive: true }); fs.writeFileSync('mscan/out/scan.json', JSON.stringify(out));
  console.log('terms', terms.length, 'products', out.products.length, 'errors', out.errors.slice(0, 5));
})();
