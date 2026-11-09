// layout_audit.cjs -- v2.8.1 automatic layout review of a built film (run before every render).
//
// Why: the user, 2026-11-07: "不要我说一个小点你才解决一个，要有举一反三的能力……你自己应该有一套审查机制全部解决掉".
// Looking at contact sheets catches what the eye happens to notice; this measures every visible text line and every
// drawn stroke in the real player, at every 0.2 s, so the same class of fault is found everywhere at once -- including
// mid-entrance, where stills never look.
//
// Four indicators (the user's final-check list) plus clearance:
//   clearance    text never touches a drawing / picture / other text: gap >= CLEAR px (strokes measured on the path,
//                not its box); captions included
//   consistency  a list's markers (01 / ① / 1 / = / + / ✓) sit in one column, its text starts in one column, and
//                rows in one list are evenly spaced
//   readability  reading text >= 28 px on the 1080-wide frame; no line of 1-2 glyphs (orphan); text inside the safe
//                area (x 150-930, y 300-1440)
//   hierarchy    a headline on screen is clearly larger than the caption (>= 1.2x); a list marker is not larger than
//                its own text
//   stability    while things enter, text never overlaps (sampled densely) and a text line never jumps > 60 px
//                between two samples while visible
// Exceptions are allowed by design: a short one-line conclusion may be centred (no list rule applies to it), complex
// lists are left-aligned; elements marked data-audit-ignore (texture: screenshot chrome, credits) are skipped.
//
// usage (inside the project, after `source env.sh` and `npx hyperframes preview --background`):
//   node $SKILL/scripts/layout_audit.cjs [--url http://localhost:3003/api/projects/hf/preview] [--step 0.2]
//        [--from 0] [--to <end>] [--json audit.json]
// prints a grouped report; exit code 1 when anything must be fixed.
const { chromium } = require(process.env.PW_CORE);
const fs = require('fs');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const URL = opt('url', 'http://localhost:3003/api/projects/hf/preview');
const STEP = parseFloat(opt('step', '0.2'));
const FROM = parseFloat(opt('from', '0'));
const TO = opt('to', null);
const OUT = opt('json', 'layout_audit.json');
const WIN = opt('windows', 'hf/audit_windows.json');
const DENSE = parseFloat(opt('dense', '0.05'));

const CLEAR = 14, FLOOR = 28, SAFE = { x0: 150, x1: 930, y0: 300, y1: 1440 };

// ---------------------------------------------------------------- measured in the page
function measure(cfg) {
  const root = document.querySelector('[data-composition-id="main"]') || document.body;
  const R = root.getBoundingClientRect();
  const k = R.width / 1080;
  const P = (x, y) => [(x - R.left) / k, (y - R.top) / k];
  const box = r => { const [x0, y0] = P(r.left, r.top); const [x1, y1] = P(r.right, r.bottom); return [x0, y0, x1, y1]; };
  const effOpacity = el => { let o = 1; for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const cs = getComputedStyle(e); if (cs.display === 'none' || cs.visibility === 'hidden') return 0; o *= parseFloat(cs.opacity); if (o < 0.05) return 0; } return o; };
  const ignored = el => !!el.closest('[data-audit-ignore], .nchrome, .bv-cr, .md-cr, .stg-cr, #bg, .gvig, .stg-gp, .pool, #dust, .nb-strip, .eb-xm');   // .eb-xm: the copy a strike-through slides away (the grey ghost stays and is measured)
  // what an element can actually show: its box cut by every overflow-hidden ancestor
  const insetOf = (a, cs) => { const mm = /inset\(([^)]*?)(?:\s+round[^)]*)?\)/.exec(cs.clipPath || ''); if (!mm) return null;
    const v = mm[1].trim().split(/\s+/).map(parseFloat); const [t, r, b2, l] = v.length === 1 ? [v[0], v[0], v[0], v[0]] : v.length === 2 ? [v[0], v[1], v[0], v[1]] : v.length === 3 ? [v[0], v[1], v[2], v[1]] : v;
    const bb = box(a.getBoundingClientRect()); const sx = (bb[2] - bb[0]) / (a.offsetWidth || (bb[2] - bb[0]) || 1), sy = (bb[3] - bb[1]) / (a.offsetHeight || (bb[3] - bb[1]) || 1);
    return [bb[0] + l * sx, bb[1] + t * sy, bb[2] - r * sx, bb[3] - b2 * sy]; };
  const clipRect = (el, withInset) => { let c = [-1e9, -1e9, 1e9, 1e9]; for (let a = withInset ? el : el.parentElement; a && a !== root; a = a.parentElement) { const cs = getComputedStyle(a);
      let b = null; if (/(hidden|clip)/.test(cs.overflow + cs.overflowX + cs.overflowY)) { const ab = box(a.getBoundingClientRect());
        if (withInset || (ab[3] - ab[1] < 300 && !a.matches('.kw-m, .eb-w, .eb-x, .eb-xm, .kw'))) b = ab; }   // keyword / strike reveal masks are designed   // text: only a line-level container cuts a line (a zone / card edge is layout, not clipping)
      if (withInset) { const ins = insetOf(a, cs); if (ins) b = b ? [Math.max(b[0], ins[0]), Math.max(b[1], ins[1]), Math.min(b[2], ins[2]), Math.min(b[3], ins[3])] : ins; }
      if (b) c = [Math.max(c[0], b[0]), Math.max(c[1], b[1]), Math.min(c[2], b[2]), Math.min(c[3], b[3])]; } return c; };
  const isCaption = el => !!el.closest('[data-composition-id="captions"], .cap, .caption, .cw');
  const out = { texts: [], strokes: [], pics: [], lists: [], clipped: [] };
  // a "host" is the row a piece of text lives in; a stroke drawn inside the same host is that text's own decoration
  // (keyword underline, hand-drawn circle, strike-through, the arrow of a conclusion row, a check mark) -- designed
  const HOST = '.eb-row, .eb-con, .eb-big, .eb-ck, .hd-l, .hd-set, .hd-kick, .rc-l, .rc-pl, .rc-h, .rc-k, .rc-q, .stg-t, .tc-in, .q2, .vi, .nb-rm span, .nb-pr, .bv-lb, .clbl, .nf, [data-audit-host]';
  const hostIds = new Map(); const hostOf = el => { const h = el.closest(HOST); if (!h) return null; if (!hostIds.has(h)) hostIds.set(h, hostIds.size + 1); return hostIds.get(h); };
  // ---- text: one entry per rendered line of each text-bearing element
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const seen = new Map();
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const s = n.textContent.replace(/\s+/g, '');
    if (!s) continue;
    const el = n.parentElement;
    if (!el || ignored(el) || el.closest('svg')) continue;
    const op = effOpacity(el);
    if (op < 0.3) continue;
    // group by the nearest block-level ancestor so a line made of several spans is one line
    let blk = el; while (blk && blk !== root && ['inline', 'inline-block', 'contents'].includes(getComputedStyle(blk).display) && blk.parentElement) blk = blk.parentElement;
    const rng = document.createRange();
    // per-glyph rects -> lines
    for (let i = 0; i < n.textContent.length; i++) {
      const ch = n.textContent[i]; if (/\s/.test(ch)) continue;
      rng.setStart(n, i); rng.setEnd(n, i + 1);
      const r = rng.getBoundingClientRect(); if (!r.width || !r.height) continue;
      const rb = box(r);
      const em = /[\u3000-\u9fff\uff00-\uffef]/.test(ch) ? (rb[2] - rb[0]) : (rb[3] - rb[1]) / 1.3;
      const cyy = (rb[1] + rb[3]) / 2;
      const b = [rb[0], cyy - em * 0.45, rb[2], cyy + em * 0.45];
      if (b[2] < -50 || b[0] > 1130 || b[3] < -50 || b[1] > 1970) continue;
      const cr = el.__clip || clipRect(el); el.__clip = cr;
      if (b[2] <= cr[0] || b[0] >= cr[2] || b[3] <= cr[1] || b[1] >= cr[3]) continue;   // fully hidden by its container
      const key = blk;
      if (!seen.has(key)) seen.set(key, { el: blk, host: hostOf(el), op, cap: isCaption(el), glyphs: [], fs: parseFloat(getComputedStyle(el).fontSize) / 1, serif: /Serif/i.test(getComputedStyle(el).fontFamily) });
      const g = seen.get(key); g.glyphs.push(b); g.op = Math.max(g.op, op);
      // effective font size on the frame: the glyph box height relative to the css size tells the scale
      g.em = Math.max(g.em || 0, em); g.clip = cr;
    }
  }
  const idOf = el => { const parts = []; for (let e = el; e && e !== root && parts.length < 4; e = e.parentElement) { if (e.id) { parts.unshift('#' + e.id); break; } parts.unshift(e.tagName.toLowerCase() + (e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : '')); } return parts.join('>'); };
  for (const [blk, g] of seen) {
    if (g.clip) { const cb = g.clip; const vis = b => Math.max(0, Math.min(b[2], cb[2]) - Math.max(b[0], cb[0])) * Math.max(0, Math.min(b[3], cb[3]) - Math.max(b[1], cb[1])) / Math.max(1, (b[2] - b[0]) * (b[3] - b[1]));
      const cut = g.glyphs.filter(b => vis(b) < 0.5).length;   // half a glyph hidden = unreadable
      if (cut) out.clipped.push({ id: idOf(blk), txt: (blk.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40), cut, of: g.glyphs.length }); }
    // split glyphs into lines by vertical centre
    const lines = [];
    for (const b of g.glyphs.sort((a, c) => (a[1] + a[3]) / 2 - (c[1] + c[3]) / 2 || a[0] - c[0])) {
      const cy = (b[1] + b[3]) / 2; const h = b[3] - b[1];
      const L = lines.find(l => Math.abs(l.cy - cy) < h * 0.45);
      if (L) { L.g.push(b); } else lines.push({ cy, g: [b] });
    }
    const txt = blk.innerText ? blk.innerText.replace(/\s+/g, ' ').trim().slice(0, 40) : '';
    lines.forEach((L, li) => {
      const x0 = Math.min(...L.g.map(b => b[0])), x1 = Math.max(...L.g.map(b => b[2])), y0 = Math.min(...L.g.map(b => b[1])), y1 = Math.max(...L.g.map(b => b[3]));
      out.texts.push({ id: idOf(blk), host: g.host, txt, line: li, nlines: lines.length, n: L.g.length, box: [x0, y0, x1, y1], h: g.em || (y1 - y0), cap: g.cap, serif: g.serif, op: g.op });
    });
  }
  // ---- strokes: every visible svg shape, sampled along its outline (a diagonal line is not its bounding box)
  for (const sh of root.querySelectorAll('svg path, svg line, svg ellipse, svg circle, svg polyline, svg rect')) {
    if (ignored(sh)) continue;
    const op = effOpacity(sh); if (op < 0.3) continue;
    const cs = getComputedStyle(sh); if (cs.stroke === 'none' && (cs.fill === 'none' || !cs.fill)) continue;
    const r = sh.getBoundingClientRect(); if (r.width < 2 && r.height < 2) continue;
    const bb = box(r); if (bb[2] - bb[0] > 1000 && bb[3] - bb[1] > 1700) continue;   // full-frame helpers
    let pts = [];
    try {
      const len = sh.getTotalLength(); const m = sh.getScreenCTM();
      // a stroke drawn with dash-offset is only partly visible
      const dl = parseFloat(cs.strokeDasharray) || 0, doff = parseFloat(cs.strokeDashoffset) || 0;
      let shown = 1; if (dl && sh.getAttribute('pathLength') === '1') shown = Math.max(0, Math.min(1, 1 - doff));
      if (shown <= 0.02) continue;
      const N = Math.min(60, Math.max(6, Math.round(len / 12)));
      for (let i = 0; i <= N; i++) { const p = sh.getPointAtLength(len * shown * i / N); const q = new DOMPoint(p.x, p.y).matrixTransform(m); pts.push(P(q.x, q.y)); }
    } catch (e) { pts = [[bb[0], bb[1]], [bb[2], bb[1]], [bb[2], bb[3]], [bb[0], bb[3]]]; }
    const grp = sh.closest('g[id], svg[id], [id]');
    const open = pts.length > 2 && Math.hypot(pts[0][0] - pts[pts.length - 1][0], pts[0][1] - pts[pts.length - 1][1]) > 20;
    out.strokes.push({ id: grp ? grp.id : '', host: hostOf(sh), pts, box: bb, open });
  }
  // ---- pictures: images, videos (not the full-frame presenter / ground), the avatar circle
  for (const im of root.querySelectorAll('img, video, canvas, .av, .pip-ring')) {
    if (ignored(im)) continue;
    const op = effOpacity(im); if (op < 0.3) continue;
    const b0 = box(im.getBoundingClientRect()), cr = clipRect(im, true);
    const bb = [Math.max(b0[0], cr[0]), Math.max(b0[1], cr[1]), Math.min(b0[2], cr[2]), Math.min(b0[3], cr[3])];
    if (bb[2] <= bb[0] || bb[3] <= bb[1]) continue;
    const presenter = /talk|__hf_color_grading/.test(im.id) || !!im.closest('.av, #talk, .talk');
    if (presenter && bb[2] - bb[0] >= 700) continue;   // full-frame presenter: captions and headlines sit on it by design
    if (bb[2] - bb[0] >= 1000 && bb[3] - bb[1] >= 1700) continue;   // ground
    if (bb[2] - bb[0] < 8 || bb[3] - bb[1] < 8) continue;
    out.pics.push({ id: idOf(im), box: bb });
  }
  // ---- lists: rows that start with a short marker (01 / ① / 1 / = / + / ✓)
  const MARK = /^(\d{1,2}|[①-⑳]|[=+＋✓→•·]|[a-d])$/;
  const parents = new Set();
  for (const el of root.querySelectorAll('*')) {
    if (el.children.length < 2) continue;
    const first = el.firstElementChild;
    if (!first || first.children.length) continue;
    const t = (first.textContent || '').trim();
    if (MARK.test(t) || (t === '' && first.tagName === 'SPAN' && first.className.includes('ck'))) parents.add(el.parentElement);
  }
  for (const p of parents) {
    if (!p || ignored(p)) continue;
    const rows = [...p.children].filter(r => r.firstElementChild && MARK.test((r.firstElementChild.textContent || '').trim()) && effOpacity(r) > 0.95
      && effOpacity(r.firstElementChild) > 0.95 && (!r.firstElementChild.nextElementSibling || effOpacity(r.firstElementChild.nextElementSibling) > 0.95));
    if (rows.length < 2) continue;
    out.lists.push({ id: idOf(p), rows: rows.map(r => { const mk = r.firstElementChild; const tx = mk.nextElementSibling || mk;
      return { mark: box(mk.getBoundingClientRect()), text: box(tx.getBoundingClientRect()), row: box(r.getBoundingClientRect()) }; }) });
  }
  // ---- component checks (kept specific so that fewer false alarms never hide a real fault)
  out.kw = []; out.avatar = []; out.halfDrawn = [];
  for (const k of root.querySelectorAll('.kw')) {   // gold emphasis: the gold copy must cover the whole word once settled
    const g = k.querySelector('.kw-g'), m = k.querySelector('.kw-m'), b = k.querySelector('.kw-b');
    if (!g || !m || effOpacity(g) < 0.9 || ignored(k)) continue;
    const mb = box(m.getBoundingClientRect()), gb = box((b || g).getBoundingClientRect());
    if (gb[2] - gb[0] < 4) continue;
    out.kw.push({ txt: (g.textContent || '').trim(), cover: (mb[2] - mb[0]) / (gb[2] - gb[0]) });
  }
  for (const im of root.querySelectorAll('video, canvas, img')) {   // the presenter as a circle: never cut by the frame edge
    if (!/talk|__hf_color_grading/.test(im.id) && !im.closest('.av, #talk, .talk')) continue;
    if (effOpacity(im) < 0.5) continue;
    const b0 = box(im.getBoundingClientRect()), cr = clipRect(im, true);
    const bb = [Math.max(b0[0], cr[0]), Math.max(b0[1], cr[1]), Math.min(b0[2], cr[2]), Math.min(b0[3], cr[3])];
    if (bb[2] - bb[0] > 10 && bb[2] - bb[0] < 700) out.avatar.push({ box: bb });
  }
  for (const sh of root.querySelectorAll('svg path')) {   // chalk: a stroke left half-drawn (designed "stall" strokes fade out)
    if (ignored(sh) || sh.getAttribute('pathLength') !== '1') continue;
    const op = effOpacity(sh); if (op < 0.5) continue;
    const cs = getComputedStyle(sh); const doff = parseFloat(cs.strokeDashoffset) || 0;
    if (doff > 0.08 && doff < 0.9) { const grp = sh.closest('[id]'); out.halfDrawn.push(grp ? grp.id : '?'); }
  }
  return out;
}


// the runtime swaps scene markup in after a seek (parked scenes), a few frames later: measure only once the DOM is still
const SETTLE = async (pg, t) => pg.evaluate(async tt => {
  const P = window.__player; await (P.renderSeek ? P.renderSeek(tt) : P.seek(tt));
  if (window.__hfWaitForSeekCompletion) await window.__hfWaitForSeekCompletion();
  const raf = () => new Promise(r => requestAnimationFrame(() => r()));
  const sig = () => { const r = document.querySelector('[data-composition-id="main"]') || document.body; return r.getElementsByTagName('*').length + ':' + document.querySelectorAll('svg path').length + ':' + document.querySelectorAll('.kw').length; };
  let last = sig(), still = 0;
  for (let i = 0; i < 40 && still < 3; i++) { await raf(); const now = sig(); still = now === last ? still + 1 : 0; last = now; }
  if (P.renderSeek) await P.renderSeek(tt);   // re-apply the time to the swapped-in markup
  await raf();
}, t);

// ---------------------------------------------------------------- geometry
const gapBox = (a, b) => { const dx = Math.max(0, Math.max(a[0], b[0]) - Math.min(a[2], b[2])); const dy = Math.max(0, Math.max(a[1], b[1]) - Math.min(a[3], b[3])); return Math.hypot(dx, dy); };
const ptBox = (p, b) => { const dx = Math.max(b[0] - p[0], 0, p[0] - b[2]); const dy = Math.max(b[1] - p[1], 0, p[1] - b[3]); return Math.hypot(dx, dy); };
const segBox = (p, q, b) => { let d = Infinity; for (let i = 0; i <= 8; i++) { const t = i / 8; d = Math.min(d, ptBox([p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t], b)); } return d; };
const strokeGap = (s, b) => { let d = Infinity; for (let i = 0; i + 1 < s.pts.length; i++) d = Math.min(d, segBox(s.pts[i], s.pts[i + 1], b)); return s.pts.length === 1 ? ptBox(s.pts[0], b) : d; };

function review(t, M, prev, issues) {
  // block = must be fixed before rendering (hurts viewing); warn = look at it, fix when it is a real design fault
  const add = (sev, type, key, msg, els) => { const k = type + '|' + key; const e = issues.get(k) || { sev, type, key, msg, els: els || key, times: [] }; e.times.push(t); issues.set(k, e); };
  const designed = (rule) => { const d = issues.designed || (issues.designed = {}); d[rule] = (d[rule] || 0) + 1; };
  const T = M.texts;
  const MARKER = /^(\d{1,2}|[①-⑳]|[=+＋✓→•·]|[a-d])$/;
  const capH = Math.max(0, ...T.filter(x => x.cap).map(x => x.h));
  for (const x of T) {
    const bx = x.box;
    for (const s of M.strokes) {
      if (s.host && s.host === x.host) { if (strokeGap(s, bx) < CLEAR) designed('own annotation (underline / circle / strike / row arrow / tick)'); continue; }
      const cut = s.open ? Math.max(1, Math.round(s.pts.length * 0.15)) : 0;
      const g = cut ? strokeGap({ pts: s.pts.slice(cut, s.pts.length - cut) }, bx) : strokeGap(s, bx);
      if (cut && strokeGap(s, bx) <= 2 && g > 2) designed('leader line / arrow ending at its label');
      if (g <= 2) add('block', 'occlusion', `${x.txt} ~ stroke ${s.id}`, `a drawing (${s.id}) runs over text "${x.txt}"`);
      else if (g < CLEAR) add('warn', 'clearance', `${x.txt} ~ stroke ${s.id}`, `text "${x.txt}" is ${g.toFixed(0)} px from a drawing (${s.id}) -- aim for >= ${CLEAR}`);
    }
    for (const p of M.pics) {
      const inside = p.box[0] <= bx[0] && p.box[2] >= bx[2] && p.box[1] <= bx[1] && p.box[3] >= bx[3];
      if (inside && /clip|media|bv|news|vid|nw|stg/.test(p.id)) { designed('label on its own picture window'); continue; }
      const g = gapBox(p.box, bx);
      if (/stg-art/.test(p.id) && x.serif && !x.cap && g > 2 && g < 36) add('warn', 'crowding', `${x.txt} ~ art ${p.id}`, `headline "${x.txt}" is only ${g.toFixed(0)} px from a generated subject (aim for >= 36)`);   // v2.9
      if (g <= 2 && !inside) add('block', 'occlusion', `${x.txt} ~ pic ${p.id}`, `text "${x.txt}" touches / is covered by a picture (${p.id})`);
      else if (g < CLEAR && !inside) add('warn', 'clearance', `${x.txt} ~ pic ${p.id}`, `text "${x.txt}" is ${g.toFixed(0)} px from a picture (${p.id})`);
    }
  }
  for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
    const a = T[i], b = T[j]; if (a.id === b.id) continue;
    if (a.host && a.host === b.host) continue;   // one row made of several spans
    const g = gapBox(a.box, b.box); const need = (a.cap || b.cap) ? 24 : 8;
    if (g <= 1) add('block', 'occlusion', `${a.txt} ~ ${b.txt}`, `"${a.txt}" and "${b.txt}" overlap`);
    else if (g < need) add('warn', 'crowding', `${a.txt} ~ ${b.txt}`, `"${a.txt}" and "${b.txt}" are only ${g.toFixed(0)} px apart (aim for >= ${need})`);
  }
  for (const c of M.clipped) add('block', 'clipped', `${c.txt}`, `"${c.txt}" is cut by its container (${c.cut}/${c.of} glyphs)`);
  // readability
  for (const x of T) {
    if (MARKER.test(x.txt)) continue;
    if (!x.cap && x.h >= FLOOR * 0.92 && x.h < FLOOR * 1.08 && x.op > 0.8) add('warn', 'near-floor', `near ${x.txt}`, `"${x.txt}" is ${x.h.toFixed(0)} px, close to the ${FLOOR} px floor`);
    if (!x.cap && x.h < FLOOR * 0.92 && x.op > 0.8) add('block', 'readability', `small ${x.txt}`, `"${x.txt}" renders ${x.h.toFixed(0)} px high (floor ${FLOOR})`);
    if (x.cap && x.nlines === 1 && x.n <= 2 && x.op > 0.8 && !/^[\s\p{P}]*$/u.test(x.txt)) add('block', 'readability', `capfrag ${x.txt}`, `caption shows a lone fragment "${x.txt}"`);
    if (x.nlines > 1 && x.n <= 2 && x.line === x.nlines - 1) add('block', 'readability', `orphan ${x.txt}`, `"${x.txt}" leaves ${x.n} glyph(s) alone on its last line`);
    const b = x.box;
    if (!x.cap && x.op > 0.8 && (b[0] < SAFE.x0 - 2 || b[2] > SAFE.x1 + 2 || b[1] < SAFE.y0 - 2 || b[3] > SAFE.y1 + 2)) add('block', 'readability', `unsafe ${x.txt}`, `"${x.txt}" leaves the safe area (${b.map(v => v.toFixed(0)).join(',')})`);
  }
  // hierarchy (serif headline vs the caption under it; markers no larger than their text)
  for (const x of T) if (!x.cap && x.serif && !MARKER.test(x.txt) && capH && x.h < capH * 1.12 && x.h > capH * 0.88 && x.op > 0.8)
    add('warn', 'hierarchy', `head ${x.txt}`, `headline "${x.txt}" (${x.h.toFixed(0)} px) is barely larger than the caption (${capH.toFixed(0)} px)`);
  // consistency of lists
  for (const L of M.lists) {
    const mx = L.rows.map(r => r.mark[0]), tx = L.rows.map(r => r.text[0]);
    const spread = a => Math.max(...a) - Math.min(...a);
    if (spread(mx) > 3) add('block', 'consistency', `marks ${L.id}`, `list ${L.id}: markers start at different x (${mx.map(v => v.toFixed(0)).join(' / ')})`);
    if (spread(tx) > 3) add('block', 'consistency', `text ${L.id}`, `list ${L.id}: text starts at different x (${tx.map(v => v.toFixed(0)).join(' / ')})`);
    const gaps = L.rows.slice(1).map((r, i) => r.text[1] - L.rows[i].text[3]);
    if (gaps.length > 1 && spread(gaps) > 6) add('warn', 'consistency', `gaps ${L.id}`, `list ${L.id}: uneven row spacing (${gaps.map(v => v.toFixed(0)).join(' / ')})`);
    if (gaps.length && Math.min(...gaps) < 4) add('warn', 'crowding', `tight ${L.id}`, `list ${L.id}: rows only ${Math.min(...gaps).toFixed(0)} px apart`);
    for (const r of L.rows) if ((r.mark[3] - r.mark[1]) > (r.text[3] - r.text[1]) * 1.15 && (r.text[3] - r.text[1]) > 0) add('warn', 'hierarchy', `mark ${L.id}`, `list ${L.id}: a marker is larger than its text`);
  }
  // component checks
  for (const k of M.kw || []) if (k.cover < 0.97) add('block', 'emphasis', `kw ${k.txt}`, `gold emphasis covers only ${(k.cover * 100).toFixed(0)}% of "${k.txt}"`);
  for (const a of M.avatar || []) if (a.box[0] < 0 || a.box[2] > 1080 || a.box[1] < 0 || a.box[3] > 1920) add('block', 'avatar', 'avatar cut', `the presenter circle is cut by the frame edge (${a.box.map(v => v.toFixed(0)).join(',')})`);
  for (const id of new Set(M.halfDrawn || [])) add('warn', 'drawing', `half ${id}`, `a chalk stroke in ${id} is only partly drawn`);
  const caps = T.filter(x => x.cap && x.op > 0.8);
  for (const x of caps) if (x.box[0] < SAFE.x0 - 2 || x.box[2] > SAFE.x1 + 2) add('block', 'readability', `capsafe ${x.txt}`, `caption "${x.txt}" runs outside the safe width (${x.box[0].toFixed(0)}-${x.box[2].toFixed(0)})`);
  for (let i = 0; i < caps.length; i++) for (let j = i + 1; j < caps.length; j++) if (caps[i].id !== caps[j].id && gapBox(caps[i].box, caps[j].box) <= 1) add('block', 'occlusion', `caps ${caps[i].txt}~${caps[j].txt}`, `two captions overlap: "${caps[i].txt}" / "${caps[j].txt}"`);
  // stability: a visible text line should not jump between two samples
  if (prev && t - prev.t <= 0.25) for (const x of T) {
    const p = prev.M.texts.find(y => y.id === x.id && y.line === x.line && y.txt === x.txt && y.n === x.n && y.nlines === x.nlines);   // same line, same glyphs (a reveal regroups lines; that is not a jump)
    if (p && x.op > 0.6 && p.op > 0.6) { const d = Math.hypot(x.box[0] - p.box[0], x.box[1] - p.box[1]); if (d > Math.max(40, 60 * (t - prev.t) / 0.2)) add('warn', 'stability', `jump ${x.txt}`, `"${x.txt}" jumps ${d.toFixed(0)} px in ${(t - prev.t).toFixed(2)}s while visible`); }
  }
}

(async () => {
  const WORKERS = parseInt(opt('workers', '4'), 10);
  const browser = await chromium.launch({ executablePath: process.env.PW_CHROME });
  const open = async () => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
    await page.goto(URL, { waitUntil: 'load', timeout: 180000 });
    await page.waitForFunction(() => window.__playerReady === true && window.__player, null, { timeout: 180000 });
    await page.evaluate(async () => { if (window.__player.enableRenderMode) await window.__player.enableRenderMode(); });
    await page.waitForTimeout(1000);
    return page;
  };
  const page = await open();
  if (args.includes('--selftest')) {
    // plant one known fault per check into a live frame and make sure each is reported (a check that never fires
    // proves nothing). Run after changing the audit rules.
    const at = parseFloat(opt('at', '0'));
    const VIS = `const vis = e => { if (!e) return false; for (let x = e; x && x !== document.documentElement; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity < 0.5) return false; } const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && r.bottom > 0 && r.top < 1920; };`;
    const plant = {
      occlusion: `${VIS} const t = [...document.querySelectorAll('.cg, .cw, .cap')].find(e => e.textContent.trim() && vis(e)); if (!t) throw 0;
        const r = t.getBoundingClientRect(); const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('style', 'position:fixed;left:0;top:0;width:1080px;height:1920px;z-index:99;overflow:visible');
        svg.innerHTML = '<path d="M ' + (r.left - 40) + ' ' + (r.top + r.height / 2) + ' L ' + (r.right + 40) + ' ' + (r.top + r.height / 2) + '" stroke="#fff" stroke-width="4" fill="none"/>';
        (document.querySelector('[data-composition-id="main"]') || document.body).appendChild(svg);`,
      emphasis: `${VIS} const op = e => { let o = 1; for (let x = e; x && x !== document.documentElement; x = x.parentElement) o *= +getComputedStyle(x).opacity; return o; };
        const k = [...document.querySelectorAll('.kw')].find(e => vis(e.querySelector('.kw-g')) && op(e.querySelector('.kw-g')) >= 0.9); if (!k) throw 0;
        const m = k.querySelector('.kw-m'); m.style.display = 'inline-block'; m.style.overflow = 'hidden'; m.style.verticalAlign = 'top'; m.style.width = (k.querySelector('.kw-g').getBoundingClientRect().width * 0.5) + 'px';`,
      readability: `${VIS} const t = [...document.querySelectorAll('.cg, .cw, .cap')].find(e => e.textContent.trim() && vis(e)); if (!t) throw 0; t.style.translate = '-420px 0';`,
      drawing: `${VIS} const pth = [...document.querySelectorAll('svg path[pathLength="1"]')].find(vis); if (!pth) throw 0; pth.style.strokeDashoffset = '0.5';`,
    };
    const results = {};
    for (const [name, fn] of Object.entries(plant)) {
      await SETTLE(page, at);
      const ok = await page.evaluate(`(() => { ${fn} ; return true; })()`).catch(e => { if (process.env.AUDIT_DEBUG) console.log(name, String(e).slice(0, 300)); return false; });
      const M = await page.evaluate(measure, {});
      const iss = new Map(); review(at, M, null, iss);
      results[name] = !ok ? 'nothing to plant on at this time' : [...iss.values()].some(e => e.type === name) ? 'caught' : 'MISSED';
      await page.reload({ waitUntil: 'load' }); await page.waitForFunction(() => window.__playerReady === true); await page.evaluate(async () => { await window.__player.enableRenderMode(); });
    }
    console.log('selftest at ' + at + 's: ' + Object.entries(results).map(([k, v]) => `${k} ${v}`).join(' | '));
    await browser.close(); process.exit(Object.values(results).some(v => v === 'MISSED') ? 1 : 0);
  }
  const dur = await page.evaluate(() => window.__player.getDuration() || parseFloat(document.querySelector('[data-composition-id="main"]').getAttribute('data-duration')));
  const end = TO ? parseFloat(TO) : dur;
  const issues = new Map();
  let prev = null, k = 0;
  const times = new Set();
  for (let t = FROM; t <= end + 1e-6; t += STEP) times.add(Math.round(t * 100) / 100);
  if (fs.existsSync(WIN)) { for (const [a, b] of JSON.parse(fs.readFileSync(WIN, 'utf8')).windows)
    for (let t = a; t <= b + 1e-6; t += DENSE) { if (t >= FROM && t <= end) times.add(Math.round(t * 100) / 100); } }
  else console.log(`(no ${WIN}: grid only -- run make.sh first for entrance / exit / move windows)`);
  const all = [...times].sort((a, b) => a - b);
  const per = Math.ceil(all.length / WORKERS);
  const pages = [page, ...(await Promise.all(Array.from({ length: Math.max(0, Math.min(WORKERS, Math.ceil(all.length / 50)) - 1) }, open)))];
  await Promise.all(pages.map(async (pg, w) => {
    let prevW = null;
    for (const t of all.slice(w * Math.ceil(all.length / pages.length), (w + 1) * Math.ceil(all.length / pages.length))) {
      await SETTLE(pg, t);
      const M = await pg.evaluate(measure, {});
      review(t, M, prevW, issues); prevW = { t, M }; k++;
      if (k % 250 === 0) process.stderr.write(`  ${k} / ${all.length} samples\n`);
    }
  }));
  await browser.close();
  const GAP = Math.max(0.35, STEP * 1.75);   // samples closer than this belong to one event
  const events = [];
  for (const e of issues.values()) {
    const ts = [...new Set(e.times)].sort((a, b) => a - b);
    let s0 = ts[0], prevT = ts[0], n = 1;
    const push = () => events.push({ sev: e.sev, type: e.type, msg: e.msg, els: e.els, start: s0, dur: prevT - s0, n });
    for (const tt of ts.slice(1)) { if (tt - prevT <= GAP) { prevT = tt; n++; } else { push(); s0 = prevT = tt; n = 1; } }
    push();
  }
  // a cut shorter than 0.45 s is a reveal (wipe / slide-in / erase), recognised as designed
  const designedN = issues.designed || {};
  const keep = [];
  for (const ev of events) {
    if (ev.type === 'occlusion' && /__hf_color_grading|talk/.test(ev.els) && ev.dur < 0.4) { designedN['presenter crossing text during a layout switch (under the text)'] = (designedN['presenter crossing text during a layout switch (under the text)'] || 0) + ev.n; continue; }
    if (ev.type === 'drawing' && ev.dur < 1.5) continue;   // a stroke being drawn, not one left unfinished
    if (ev.type === 'emphasis' && ev.dur < 0.6) continue;  // the gold sweeping in
    if (ev.type === 'clipped' && ev.dur < 0.45) { designedN['reveal / erase animation (brief cut)'] = (designedN['reveal / erase animation (brief cut)'] || 0) + ev.n; continue; }
    keep.push(ev);
  }
  keep.sort((a, b) => a.start - b.start);
  fs.writeFileSync(OUT, JSON.stringify({ events: keep, designed: designedN }, null, 1));
  const blocks = keep.filter(e => e.sev === 'block'), warns = keep.filter(e => e.sev === 'warn');
  console.log(`layout audit: ${k} sampled moments (grid ${STEP}s + ${DENSE}s in entrances / exits / moves) over ${FROM}-${end.toFixed(1)}s`);
  console.log(`  严重 (blocks rendering): ${blocks.length} event(s)   一般 (review each): ${warns.length}   设计性 (recognised, not reported): ${Object.values(designedN).reduce((a, b) => a + b, 0)} sample(s)`);
  const show = (L, tag) => { for (const ty of ['occlusion', 'clipped', 'consistency', 'readability', 'near-floor', 'crowding', 'clearance', 'hierarchy', 'stability']) {
      const M_ = L.filter(e => e.type === ty); if (!M_.length) continue;
      console.log(`\n${tag} ${ty}: ${M_.length}`);
      for (const e of M_.slice(0, 40)) console.log(`  @${e.start.toFixed(2)}s for ${e.dur.toFixed(2)}s (${e.n} samples)  ${e.msg}`);
    } };
  // ledger (per project): how reliable the tool is and how good the film is -- detected / fixed / unresolved.
  // An event that disappears after a change to the FILM counts as fixed; one that disappears after a change to the
  // AUDIT RULES counts as reclassified (verify by eye: a rule change must never pass for a fix).
  const LEDGER = opt('ledger', 'audit_ledger.json');
  const crypto = require('crypto');
  const ruleHash = crypto.createHash('md5').update(fs.readFileSync(__filename)).digest('hex').slice(0, 10);
  const sig = e => `${e.type}|${e.msg.replace(/\d+(\.\d+)? ?px/g, '#px').replace(/\(\d[^)]*\)/g, '')}`;
  const cur = [...new Set(blocks.map(sig))];
  let led = { runs: [] }; try { led = JSON.parse(fs.readFileSync(LEDGER, 'utf8')); } catch (e) {}
  led.runs.push({ at: new Date().toISOString(), rules: ruleHash, severe: cur });
  const seen = new Map();   // sig -> status
  for (let r = 0; r < led.runs.length; r++) {
    const R_ = led.runs[r], P_ = r ? led.runs[r - 1] : null;
    for (const x of R_.severe) seen.set(x, 'open');
    if (P_) for (const x of P_.severe) if (!R_.severe.includes(x) && seen.get(x) === 'open') seen.set(x, R_.rules === P_.rules ? 'fixed' : 'reclassified');
  }
  fs.writeFileSync(LEDGER, JSON.stringify(led, null, 1));
  const firstN = led.runs[0].severe.length, stat = [...seen.values()];
  console.log(`  ledger (${led.runs.length} run(s)): first run ${firstN} independent severe event(s) | ever seen ${stat.length} | confirmed fixed ${stat.filter(v => v === 'fixed').length} | reclassified by a rule change ${stat.filter(v => v === 'reclassified').length} (check by eye) | unresolved ${cur.length}`);
  show(blocks, '!! 严重'); show(warns, '.. 一般');
  if (Object.keys(designedN).length) { console.log('\n-- 设计性重叠 (by component rule):'); for (const [r, n] of Object.entries(designedN)) console.log(`  ${n} sample(s)  ${r}`); }
  process.exit(blocks.length ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
