// usage: node grab.cjs <id> <tag> <t1,t2,...|auto:N> [shorts]
const { chromium } = require(process.env.PW_CORE);
const fs = require('fs');
const [id, tag, spec, kind] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ executablePath: process.env.PW_CHROME, args: ['--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, locale: 'zh-CN' });
  const url = kind === 'shorts' ? `https://www.youtube.com/shorts/${id}` : `https://www.youtube.com/watch?v=${id}`;
  await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p.waitForSelector('video', { timeout: 30000 });
  const title = await p.title(); console.log('title', title);
  // let any pre-roll pass
  for (let i = 0; i < 40; i++) {
    const ad = await p.evaluate(() => !!document.querySelector('.ad-showing'));
    if (!ad) break;
    await p.evaluate(() => { const s = document.querySelector('.ytp-ad-skip-button, .ytp-skip-ad-button, .ytp-ad-skip-button-modern'); if (s) s.click(); const v = document.querySelector('video'); if (v && v.duration) v.currentTime = v.duration; });
    await p.waitForTimeout(1500);
  }
  await p.evaluate(() => { const v = document.querySelector('video'); v.muted = true; v.play(); });
  await p.waitForTimeout(2500);
  const dur = await p.evaluate(() => document.querySelector('video').duration);
  console.log('duration', dur);
  let ts = spec.startsWith('auto:') ? Array.from({ length: +spec.slice(5) }, (_, i) => Math.round(dur * (i + 0.5) / +spec.slice(5))) : spec.split(',').map(Number);
  await p.evaluate(() => { document.querySelectorAll('.ytp-chrome-bottom,.ytp-chrome-top,.ytp-gradient-bottom,.ytp-gradient-top,.ytp-ce-element,.ytp-paid-content-overlay,.ytp-watermark').forEach(e => e.style.display = 'none'); });
  fs.mkdirSync(tag, { recursive: true });
  for (const t of ts) {
    await p.evaluate(async (t) => { const v = document.querySelector('video'); v.pause(); v.currentTime = t; await Promise.race([new Promise(r => v.addEventListener('seeked', r, { once: true })), new Promise(r => setTimeout(r, 8000))]); for (let i = 0; i < 40 && v.readyState < 3; i++) await new Promise(r => setTimeout(r, 250)); }, t);
    await p.waitForTimeout(900);
    const el = await p.$('video');
    await el.screenshot({ path: `${tag}/t${String(t).padStart(5, '0')}.png` });
  }
  console.log('shots', ts.join(','));
  await b.close();
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
