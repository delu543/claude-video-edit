// Real-time playback sampler: frames at ~fps + audio envelope/bands every 100 ms (nothing saved but stills + numbers).
// usage: node play.cjs <id> <tag> <start> <seconds> <fps> [shorts]
const { chromium } = require(process.env.PW_CORE);
const fs = require('fs');
const [id, tag, start, secs, fps, kind] = process.argv.slice(2);
(async () => {
  setTimeout(() => { console.error('ERR global timeout'); process.exit(2); }, (+process.argv[5] + 360) * 1000);
  const b = await chromium.launch({ executablePath: process.env.PW_CHROME, args: ['--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, locale: 'zh-CN' });
  await p.goto(kind === 'shorts' ? `https://www.youtube.com/shorts/${id}` : `https://www.youtube.com/watch?v=${id}&t=${Math.floor(+start)}s`, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p.waitForSelector('video', { state: 'attached', timeout: 45000 });
  for (let i = 0; i < 40; i++) {
    if (!(await p.evaluate(() => !!document.querySelector('.ad-showing')))) break;
    await p.evaluate(() => { const s = document.querySelector('.ytp-ad-skip-button, .ytp-skip-ad-button, .ytp-ad-skip-button-modern'); if (s) s.click(); const v = document.querySelector('video'); if (v && v.duration) v.currentTime = v.duration; });
    await p.waitForTimeout(1500);
  }
  await p.evaluate(() => document.querySelectorAll('.ytp-chrome-bottom,.ytp-chrome-top,.ytp-gradient-bottom,.ytp-gradient-top,.ytp-ce-element,.ytp-paid-content-overlay,.ytp-watermark').forEach(e => e.style.display = 'none'));
  await p.evaluate(async (start) => {
    const v = document.querySelector('video'); v.muted = false; v.volume = 1;
    // the URL already starts playback at `start` (in-page seeks far ahead stall headless YouTube); only nudge if it landed far off
    if (Math.abs(v.currentTime - start) > 5 && start < 30) { v.currentTime = start; await new Promise(r => setTimeout(r, 1500)); }
    for (let i = 0; i < 60 && v.readyState < 4; i++) await new Promise(r => setTimeout(r, 250));
    const ac = new AudioContext(); const src = ac.createMediaElementSource(v); const an = ac.createAnalyser(); an.fftSize = 2048;
    src.connect(an); an.connect(ac.destination);
    const td = new Float32Array(an.fftSize), fd = new Float32Array(an.frequencyBinCount); const hz = ac.sampleRate / an.fftSize;
    window.__aud = [];
    setInterval(() => {
      an.getFloatTimeDomainData(td); an.getFloatFrequencyData(fd);
      let s = 0; for (const x of td) s += x * x;
      const band = (a, b) => { let m = -200; for (let i = Math.floor(a / hz); i < Math.min(fd.length, b / hz); i++) m = Math.max(m, fd[i]); return Math.round(m); };
      window.__aud.push([+v.currentTime.toFixed(2), +(10 * Math.log10(s / td.length + 1e-12)).toFixed(1), band(30, 150), band(300, 3000), band(5000, 12000)]);
    }, 100);
    await Promise.race([ac.resume(), new Promise(r => setTimeout(r, 3000))]);
    await Promise.race([v.play().catch(() => { v.muted = true; return v.play(); }), new Promise(r => setTimeout(r, 5000))]);
  }, +start);
  for (let i = 0; i < 60; i++) {
    const [a, b2] = [await p.evaluate(() => document.querySelector('video').currentTime), (await p.waitForTimeout(500), await p.evaluate(() => document.querySelector('video').currentTime))];
    if (b2 - a > 0.2) break;
    await p.evaluate(() => { const v = document.querySelector('video'); v.play().catch(() => {}); });
  }
  fs.mkdirSync(tag, { recursive: true });
  const flush = setInterval(async () => { try { fs.writeFileSync(`${tag}/audio.json`, JSON.stringify(await p.evaluate(() => window.__aud))); } catch (e) {} }, 5000);
  const el = await p.$('video'); const step = 1000 / +fps; const t0 = Date.now(); let n = 0;
  while (Date.now() - t0 < +secs * 1000) {
    const ct = await p.evaluate(() => document.querySelector('video').currentTime);
    await el.screenshot({ path: `${tag}/f${String(n).padStart(4, '0')}_${ct.toFixed(2)}.jpg`, type: 'jpeg', quality: 70 });
    n++; const wait = t0 + n * step - Date.now(); if (wait > 0) await p.waitForTimeout(wait);
  }
  clearInterval(flush);
  const aud = await p.evaluate(() => window.__aud);
  fs.writeFileSync(`${tag}/audio.json`, JSON.stringify(aud));
  console.log('frames', n, 'audio samples', aud.length);
  process.exit(0);   // browser close can hang after long playback; outputs are already on disk
})().catch(e => { console.error('ERR', e.message); process.exit(1); });
