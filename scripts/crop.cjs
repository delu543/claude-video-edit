const { chromium, devices } = require(process.env.PW_CORE);
const fs = require('fs');
const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
(async () => {
  // behind a proxy the bundled Chromium does not read HTTPS_PROXY on its own (2026-11-03)
  const px = process.env.HTTPS_PROXY || process.env.https_proxy || process.env.HTTP_PROXY || process.env.http_proxy;
  const b = await chromium.launch({ executablePath: process.env.PW_CHROME, ...(px ? { proxy: { server: px, bypass: process.env.NO_PROXY || '' } } : {}) });
  const ctx = await b.newContext({ ...devices['iPhone 13'], viewport: { width: 420, height: 900 }, deviceScaleFactor: 3, locale: 'zh-CN' });
  const out = {};
  for (const c of cfg) {
    const p = await ctx.newPage();
    try {
      await p.goto(c.url, { waitUntil: 'domcontentloaded', timeout: 40000 });
      await p.waitForTimeout(3000);
      await p.evaluate(async () => { for (let y = 0; y < 6000; y += 400) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } window.scrollTo(0, 0); });
      await p.waitForTimeout(2500);
      const measure = (c) => {
        // strip overlays, sticky bars, ads
        for (const el of document.querySelectorAll('*')) {
          const s = getComputedStyle(el);
          if (s.position === 'fixed' || s.position === 'sticky') el.remove();
        }
        for (const sel of (c.remove || [])) document.querySelectorAll(sel).forEach(e => e.remove());
        // mobile Wikipedia folds every section after the lead: open them so their text can be found and shot
        document.querySelectorAll('[hidden]').forEach(e => e.removeAttribute('hidden'));
        document.querySelectorAll('.collapsible-block, .mf-section-1, [class*="mf-section-"]').forEach(e => { e.style.display = 'block'; e.classList.add('open-block'); });
        if (document.body) { document.documentElement.style.overflow = 'visible'; document.body.style.overflow = 'visible'; }
        const findRange = (phrase) => {
          const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
          let n; while ((n = w.nextNode())) {
            const i = n.data.indexOf(phrase);
            if (i >= 0 && n.parentElement.offsetParent !== null) { const rg = document.createRange(); rg.setStart(n, i); rg.setEnd(n, i + phrase.length); return rg; }
          }
          return null;
        };
        const tr = findRange(c.title);
        if (!tr) return { err: 'title not found' };
        const sy = window.scrollY;
        const tTop = tr.getBoundingClientRect().top + sy;
        const hl = [];
        let bottom = tTop + (c.minH || 520);
        for (const ph of (c.hl || [])) {
          const rg = findRange(ph);
          if (!rg) { hl.push({ phrase: ph, missing: true }); continue; }
          const rects = [...rg.getClientRects()].map(q => ({ x: q.left, y: q.top + sy, w: q.width, h: q.height }));
          hl.push({ phrase: ph, rects });
          // room below the last highlight, so the card can scroll it to ~42% of the window instead of the top edge
          for (const q of rects) bottom = Math.max(bottom, q.y + q.h + (c.padBottom || 220));
        }
        return { tTop, bottom, hl, sy, docW: document.documentElement.clientWidth };
      };
      const r = await p.evaluate(measure, c);
      if (r.err) { console.log('ERR', c.id, r.err); continue; }
      const top0 = Math.max(0, r.tTop - (c.padTop || 70));
      const top = Math.max(0, r.tTop - (c.padTop || 70));
      const h = Math.min(r.bottom - top, 2500);
      fs.mkdirSync('hf/assets/news', { recursive: true }); await p.screenshot({ path: `hf/assets/news/${c.id}.png`, fullPage: true, clip: { x: 0, y: top, width: r.docW, height: h } });
      const r2 = await p.evaluate(measure, { ...c, remove: [] });
      const d0 = r.hl[0] && r.hl[0].rects ? r.hl[0].rects[0].y : 0, d1 = r2.hl && r2.hl[0] && r2.hl[0].rects ? r2.hl[0].rects[0].y : 0;
      console.log('drift', c.id, Math.round(r2.tTop - r.tTop), Math.round(d1 - d0));
      out[c.id] = { url: c.url, source: c.source, date: c.date, w: r.docW, h, hl: r.hl.map(x => ({ phrase: x.phrase, missing: !!x.missing, rects: (x.rects || []).map(q => ({ x: q.x, y: q.y - top, w: q.w, h: q.h })) })) };
      console.log('OK', c.id, Math.round(h), JSON.stringify(r.hl.map(x => x.missing ? 'MISSING ' + x.phrase : x.rects.length)));
    } catch (e) { console.log('FAIL', c.id, e.message.split('\n')[0]); }
    await p.close();
  }
  fs.mkdirSync('hf/assets/news', { recursive: true }); const prev = fs.existsSync('hf/assets/news/news.json') ? JSON.parse(fs.readFileSync('hf/assets/news/news.json','utf8')) : {}; Object.assign(prev, out); fs.writeFileSync('hf/assets/news/news.json', JSON.stringify(prev, null, 1));
  await b.close();
})();
