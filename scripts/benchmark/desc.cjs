const { chromium } = require(process.env.PW_CORE);
(async () => {
  const b = await chromium.launch({ executablePath: process.env.PW_CHROME });
  const p = await b.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'zh-CN' });
  for (const id of process.argv.slice(2)) {
    await p.goto('https://www.youtube.com/watch?v=' + id, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await p.waitForTimeout(4000);
    const r = await p.evaluate(() => {
      const pr = window.ytInitialPlayerResponse || {};
      const vd = pr.videoDetails || {}, mf = (pr.microformat || {}).playerMicroformatRenderer || {};
      return { title: vd.title, date: mf.publishDate, len: vd.lengthSeconds, views: vd.viewCount, desc: (vd.shortDescription || '').slice(0, 2500),
               chapters: [...document.querySelectorAll('ytd-macro-markers-list-item-renderer h4')].map(e => e.textContent.trim()).slice(0, 30) };
    });
    console.log('=====', id, JSON.stringify(r, null, 1));
  }
  await b.close();
})();
